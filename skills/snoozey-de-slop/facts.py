#!/usr/bin/env python3
"""
facts.py - trace every number, quote and @handle in a draft back to a source
before anyone sees it.

Polish catches wording that sounds like a machine and brand.py catches names
the brand never says. Neither catches a number that is wrong, a stat credited
to the wrong cause, or a quote nobody can trace to the person. This does.

Sources, in order:
  - the brand's proof.md (sections marked "Status for posts: out" are noted,
    and a fact that only traces there is reported OUT)
  - the brand's voice.md (everything except "Rejected wording")
  - any file listed in brand.json "fact_sources" (e.g. bio.md)
  - --source files and --said text: what the person said in this session,
    a transcript, a source document

Each fact comes back as:
  TRACED    the same value, about the same thing, is in a source
  ROUNDED   a round version of an exact sourced value ($12,000 from $11,870)
  CHANGED   the value is in a source but about something else, or a quote
            is there in different words; the source line is shown
  OUT       it only traces to a case the brand keeps out of posts
  UNTRACED  nowhere in the sources; ask the person or cut it

Exits 1 when anything is CHANGED, OUT or UNTRACED.

Usage
  python3 facts.py draft.txt
  python3 facts.py draft.txt --source said.txt --said "I sent 5 applications a day"
  python3 facts.py draft.txt --json
  python3 facts.py draft.txt --no-brand --source notes.md
"""

import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

STOP = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "that", "this", "it", "is", "are", "was", "were", "be", "been",
    "you", "your", "i", "my", "me", "we", "our", "they", "them", "he", "she",
    "his", "her", "so", "just", "not", "no", "do", "did", "does", "have",
    "has", "had", "will", "can", "at", "as", "by", "from", "out", "up", "off",
    "all", "like", "really", "very", "actually", "basically", "about", "than",
    "more", "into", "what", "how", "who", "when", "then", "there", "here",
    "i'm", "it's", "that's", "don't", "i'd", "i'll", "you're", "get", "got",
    "worth", "over", "under", "every", "each", "per", "one", "only", "also",
}
UNITS_TIME = {"second", "minute", "hour", "day", "week", "month", "year"}
SMALL = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}
SCALE = {"hundred": 100, "thousand": 1_000, "k": 1_000, "million": 1_000_000,
         "m": 1_000_000, "billion": 1_000_000_000, "b": 1_000_000_000}
WORDNUM = r"(?:%s)" % "|".join(sorted(list(SMALL) + ["hundred", "thousand", "million", "billion"],
                                       key=len, reverse=True))

NUM_RE = re.compile(
    r"(?P<cur>[$₱£€])?\s?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s?(?P<scale>k|m|b|million|thousand|billion)\b)?"
    r"(?P<pct>\s?%|\s?percent\b)?",
    re.I)
WORDS_RE = re.compile(
    r"(?P<cur>[$₱£€])?\b(?P<words>%s(?:[\s-]+(?:and\s+)?%s)*)\b(?P<pct>\s+percent\b)?" % (WORDNUM, WORDNUM),
    re.I)
QUOTE_RE = re.compile(r"[\"“]([^\"“”\n]{8,}?)[\"”]")
HANDLE_RE = re.compile(r"(?<![\w.])@([A-Za-z0-9_](?:[A-Za-z0-9_.]*[A-Za-z0-9_])?)")
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z'’]*")


# ---------- small helpers ----------

def stem(w):
    w = w.lower().replace("’", "'")
    for suf in ("'s", "ies", "es", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def content(text):
    return {stem(w) for w in TOKEN_RE.findall(text) if w.lower() not in STOP and len(w) > 2}


def words_value(phrase):
    """'twenty six thousand' -> 12000, 'four' -> 4."""
    total, cur = 0, 0
    for w in re.split(r"[\s-]+", phrase.lower()):
        if w == "and" or not w:
            continue
        if w in SMALL:
            cur += SMALL[w]
        elif w == "hundred":
            cur = (cur or 1) * 100
        elif w in SCALE:
            total += (cur or 1) * SCALE[w]
            cur = 0
    return total + cur


def sig_round(v, figs=2):
    if v == 0:
        return 0
    from math import floor, log10
    return round(v, -int(floor(log10(abs(v)))) + (figs - 1))


def is_round(v):
    s = str(int(v)) if float(v).is_integer() else str(v).replace(".", "")
    return len(s.rstrip("0").lstrip("0")) <= 2


# ---------- pulling facts out of text ----------

MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*"
DATE_AFTER = re.compile(r"\s*" + MONTHS + r"\b", re.I)
DATE_BEFORE = re.compile(MONTHS + r"\.?\s*$", re.I)


def is_date(text, start, end):
    return bool(DATE_AFTER.match(text, end) or DATE_BEFORE.search(text[max(0, start - 10):start])
                or re.match(r"[-/]\d", text[end:end + 2]) or re.search(r"\d[-/]$", text[max(0, start - 2):start]))


def numbers_in(text):
    """[(start, end, raw, value, kind)] for every number worth checking. Dates are skipped."""
    out, taken = [], []
    for m in NUM_RE.finditer(text):
        if is_date(text, m.start("num"), m.end()):
            taken.append((m.start(), m.end()))
            continue
        raw = m.group(0).strip()
        v = float(m.group("num").replace(",", ""))
        if m.group("scale"):
            v *= SCALE[m.group("scale").lower()]
        kind = "money" if m.group("cur") else ("percent" if m.group("pct") else "count")
        out.append((m.start(), m.end(), raw, v, kind))
        taken.append((m.start(), m.end()))
    for m in WORDS_RE.finditer(text):
        if any(s <= m.start() < e for s, e in taken):
            continue
        v = words_value(m.group("words"))
        kind = "money" if m.group("cur") else ("percent" if m.group("pct") else "count")
        out.append((m.start(), m.end(), m.group(0).strip(), float(v), kind))
    return sorted(out)


def worth_checking(text, start, end, v, kind):
    """Skips list markers, years, 'one' and bare 1s that carry no claim."""
    before = text[max(0, start - 12):start].lower()
    after = text[end:end + 2]
    if kind == "count" and 1900 <= v <= 2100 and float(v).is_integer():
        return False
    if kind == "count" and v <= 1:
        return False
    if re.search(r"(number|step|point|part|#)\s*$", before):
        return False
    # "But one, ... Two, ... And three," and "1." at a line start: counted lists
    if kind == "count" and v <= 10 and re.match(r"\s*[,.:)]", after):
        line_start = text.rfind("\n", 0, start) + 1
        lead = text[line_start:start].strip().lower()
        if lead in ("", "but", "and", "so", "then") or re.search(r"[.!?]\s*(but|and)?\s*$", before):
            return False
    return True


def unit_after(text, end):
    m = TOKEN_RE.search(text, end)
    if not m or m.start() - end > 3:
        return None
    return stem(m.group(0))


def sentence_around(text, start, end):
    a = max(text.rfind(".", 0, start), text.rfind("!", 0, start), text.rfind("?", 0, start),
            text.rfind("\n", 0, start))
    bs = [i for i in (text.find(".", end), text.find("!", end), text.find("?", end),
                      text.find("\n", end)) if i != -1]
    return text[a + 1: (min(bs) if bs else len(text))].strip()


def window(text, start, end, n=10):
    left = TOKEN_RE.findall(text[max(0, start - 200):start])[-n:]
    right = TOKEN_RE.findall(text[end:end + 200])[:n]
    return " ".join(left + right)


# ---------- sources ----------

class Source:
    def __init__(self, name, text, out_spans=()):
        self.name, self.text = name, text
        self.out_spans = list(out_spans)   # [(start, end, section title)]
        self.nums = [n for n in numbers_in(text)]

    def line_of(self, pos):
        return self.text.count("\n", 0, pos) + 1

    def out_section(self, pos):
        for s, e, title in self.out_spans:
            if s <= pos < e:
                return title
        return None

    def snippet(self, start, end):
        s = sentence_around(self.text, start, end)
        return (s[:110] + "...") if len(s) > 113 else s


def proof_out_spans(text):
    spans = []
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r"^## (.+)$", text, re.M)]
    for i, (pos, title) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        if re.search(r"Status for posts:\*{0,2}\s*out\b", text[pos:end], re.I):
            spans.append((pos, end, title))
    return spans


def strip_section(text, title):
    return re.sub(r"^## %s\s*$.*?(?=^## |\Z)" % re.escape(title), "", text, flags=re.M | re.S)


def brand_sources():
    tool = os.path.join(HERE, "..", "snoozey-brand-setup", "brand.py")
    if not os.path.exists(tool):
        return []
    try:
        spec = importlib.util.spec_from_file_location("brandtool", tool)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        slug = mod.active_slug()
        if not slug:
            return []
        bdir = os.path.join(mod.BRANDS, slug)
    except (Exception, SystemExit):
        return []
    out = []
    p = os.path.join(bdir, "proof.md")
    if os.path.exists(p):
        t = open(p, encoding="utf-8").read()
        t = re.sub(r"\{\{[^}]*\}\}", "", t)
        out.append(Source("proof.md", t, proof_out_spans(t)))
    p = os.path.join(bdir, "voice.md")
    if os.path.exists(p):
        out.append(Source("voice.md", strip_section(open(p, encoding="utf-8").read(), "Rejected wording")))
    try:
        cfg = json.load(open(os.path.join(bdir, "brand.json"), encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    for extra in cfg.get("fact_sources", []) or []:
        path = os.path.expanduser(extra)
        if os.path.exists(path):
            out.append(Source(os.path.basename(path), open(path, encoding="utf-8").read()))
    return out


# ---------- checking ----------

def same_value(a, b):
    return abs(a - b) <= max(1e-9, abs(b) * 1e-9)


def check_number(text, start, end, raw, v, kind, sources):
    unit = unit_after(text, end)
    ctx = content(window(text, start, end)) - {unit} if unit else content(window(text, start, end))
    exact, rounded = [], []
    for src in sources:
        for s, e, sraw, sv, skind in src.nums:
            if kind == "money" and skind == "count" and sv < 100:
                continue
            if kind == "percent" and skind != "percent":
                continue
            if same_value(v, sv):
                exact.append((src, s, e, sraw, sv))
            elif is_round(v) and not is_round(sv) and sig_round(sv) == v:
                rounded.append((src, s, e, sraw, sv))

    def about_same(hit):
        src, s, e, sraw, sv = hit
        sunit = unit_after(src.text, e)
        if (unit in UNITS_TIME or sunit in UNITS_TIME) and unit != sunit:
            return False
        if unit and sunit and unit == sunit:
            return True
        return bool(ctx & content(window(src.text, s, e)))

    for status, hits in (("TRACED", exact), ("ROUNDED", rounded)):
        good = [h for h in hits if about_same(h)]
        if not good:
            continue
        posted = [h for h in good if not h[0].out_section(h[1])]
        h = (posted or good)[0]
        src, s, e, sraw, sv = h
        where = f"{src.name}:{src.line_of(s)}"
        if not posted:
            return {"status": "OUT", "fact": raw, "where": where,
                    "note": f'only in "{src.out_section(s)}", which is out of posts',
                    "source": src.snippet(s, e)}
        note = f"from {sraw}" if status == "ROUNDED" else ""
        return {"status": status, "fact": raw, "where": where, "note": note,
                "source": src.snippet(s, e)}
    hits = exact or rounded
    if hits:
        # show the source line closest in meaning: likely the fact it was meant to be
        def closeness(h):
            overlap = len(ctx & content(window(h[0].text, h[1], h[2])))
            time_match = unit in UNITS_TIME and unit_after(h[0].text, h[2]) in UNITS_TIME
            return (overlap + (2 if time_match else 0), time_match)
        best = max(hits, key=closeness)
        if closeness(best)[0] == 0 or (unit in UNITS_TIME and not closeness(best)[1]):
            return {"status": "UNTRACED", "fact": f"{raw} {unit or ''}".strip(), "where": "",
                    "note": "in no source", "source": ""}
        src, s, e, sraw, sv = best
        sunit = TOKEN_RE.search(src.text, e)
        said = f"{sraw} {sunit.group(0)}" if sunit and sunit.start() - e <= 3 else sraw
        return {"status": "CHANGED", "fact": f"{raw} {unit or ''}".strip(),
                "where": f"{src.name}:{src.line_of(s)}",
                "note": f'the source says "{said}": a different unit or cause',
                "source": src.snippet(s, e)}
    return {"status": "UNTRACED", "fact": f"{raw} {unit or ''}".strip() if kind == "count" else raw,
            "where": "", "note": "in no source", "source": ""}


def check_quote(q, sources):
    qwords = [stem(w) for w in TOKEN_RE.findall(q) if w.lower() not in STOP and len(w) > 2]
    if len(qwords) < 2:
        return None
    best = (0.0, None, 0)
    for src in sources:
        toks = [(m.start(), stem(m.group(0))) for m in TOKEN_RE.finditer(src.text)]
        span = max(len(qwords) * 3, 12)
        for i in range(0, max(1, len(toks) - span + 1), max(1, span // 3)):
            bag = {t for _, t in toks[i:i + span]}
            cov = sum(1 for w in qwords if w in bag) / len(qwords)
            if cov > best[0]:
                best = (cov, src, toks[i][0] if toks else 0)
        if src.text.lower().find(q.lower()) != -1:
            pos = src.text.lower().find(q.lower())
            best = (1.0, src, pos)
            break
    cov, src, pos = best
    fact = f'"{q}"'
    if cov >= 0.8:
        where = f"{src.name}:{src.line_of(pos)}"
        if src.out_section(pos):
            return {"status": "OUT", "fact": fact, "where": where,
                    "note": f'only in "{src.out_section(pos)}", which is out of posts', "source": ""}
        return {"status": "TRACED", "fact": fact, "where": where, "note": "", "source": ""}
    if cov >= 0.5:
        return {"status": "CHANGED", "fact": fact, "where": f"{src.name}:{src.line_of(pos)}",
                "note": f"{cov:.0%} of its words match; check the exact wording",
                "source": src.snippet(pos, pos + 1)}
    return {"status": "UNTRACED", "fact": fact, "where": "", "note": "no one in the sources said this",
            "source": ""}


def check_handle(h, sources):
    for src in sources:
        m = re.search(r"(?<![\w.])@" + re.escape(h) + r"(?![\w])", src.text, re.I)
        if m:
            return {"status": "TRACED", "fact": "@" + h, "where": f"{src.name}:{src.line_of(m.start())}",
                    "note": "", "source": ""}
    return {"status": "UNTRACED", "fact": "@" + h, "where": "", "note": "handle in no source; check the spelling",
            "source": ""}


RANGE_JOIN = re.compile(r"^\s*(?:to|→|->|-|–)\s*$")


def check_range(text, a, b, sources):
    """'8 to 30': both ends have to appear together in one source line."""
    raw = text[a[0]:b[1]].strip()
    for src in sources:
        nums = src.nums
        for i in range(len(nums) - 1):
            x, y = nums[i], nums[i + 1]
            if same_value(x[3], a[3]) and same_value(y[3], b[3]) and RANGE_JOIN.match(src.text[x[1]:y[0]]):
                where = f"{src.name}:{src.line_of(x[0])}"
                title = src.out_section(x[0])
                if title:
                    return {"status": "OUT", "fact": raw, "where": where,
                            "note": f'only in "{title}", which is out of posts',
                            "source": src.snippet(x[0], y[1])}
                return {"status": "TRACED", "fact": raw, "where": where, "note": "", "source": ""}
    return None


def check(text, sources):
    results, seen = [], set()
    nums = numbers_in(text)
    skip = set()
    for i in range(len(nums) - 1):
        a, b = nums[i], nums[i + 1]
        if RANGE_JOIN.match(text[a[1]:b[0]]):
            r = check_range(text, a, b, sources)
            if r:
                results.append(r)
                skip.update({i, i + 1})
                seen.add(("n", a[3], a[4], unit_after(text, b[1])))
    for i, (start, end, raw, v, kind) in enumerate(nums):
        if i in skip or not worth_checking(text, start, end, v, kind):
            continue
        key = ("n", v, kind, unit_after(text, end))
        if key in seen:
            continue
        seen.add(key)
        results.append(check_number(text, start, end, raw, v, kind, sources))
    for m in QUOTE_RE.finditer(text):
        q = m.group(1).strip(" ,.")
        if len(q.split()) < 3 or q.lower() in seen:
            continue
        seen.add(q.lower())
        r = check_quote(q, sources)
        if r:
            results.append(r)
    for m in HANDLE_RE.finditer(text):
        if m.group(1).lower() in seen:
            continue
        seen.add(m.group(1).lower())
        results.append(check_handle(m.group(1), sources))
    return results


ORDER = {"OUT": 0, "CHANGED": 1, "UNTRACED": 2, "ROUNDED": 3, "TRACED": 4}


def render(results, names, path):
    bad = [r for r in results if r["status"] in ("OUT", "CHANGED", "UNTRACED")]
    print(f"\nFACT CHECK  {path}  ·  {len(results)} fact(s) against {', '.join(names) or 'no sources'}")
    print("=" * 72)
    for r in sorted(results, key=lambda r: ORDER[r["status"]]):
        line = f"  {r['status']:<9} {r['fact'][:40]:<40}"
        if r["where"]:
            line += f"  {r['where']}"
        print(line)
        if r["note"]:
            print(f"            {r['note']}")
        if r["source"] and r["status"] != "TRACED":
            print(f"            source: {r['source']}")
    print("-" * 72)
    if bad:
        print(f"  {len(bad)} to fix before anyone sees this: use the source's words, ask the person, or cut it.")
    else:
        print("  PASS  every fact traces to a source")
    print()


def main():
    ap = argparse.ArgumentParser(description="Trace every number, quote and handle in a draft.")
    ap.add_argument("draft", help="the draft file, or - for stdin")
    ap.add_argument("--source", action="append", default=[], help="another source file (repeatable)")
    ap.add_argument("--said", action="append", default=[], help="what the person said this session (repeatable)")
    ap.add_argument("--no-brand", action="store_true", help="skip the brand's proof.md and voice.md")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    text = sys.stdin.read() if args.draft == "-" else open(args.draft, encoding="utf-8").read()
    sources = [] if args.no_brand else brand_sources()
    for p in args.source:
        sources.append(Source(os.path.basename(p), open(p, encoding="utf-8").read()))
    for i, s in enumerate(args.said, 1):
        sources.append(Source(f"said#{i}", s))
    results = check(text, sources)
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        render(results, [s.name for s in sources], args.draft)
    sys.exit(1 if any(r["status"] in ("OUT", "CHANGED", "UNTRACED") for r in results) else 0)


if __name__ == "__main__":
    main()

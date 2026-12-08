---
name: snoozey-de-slop
description: >-
  Take the machine out of a draft before anyone sees it: em dashes, stock AI
  words, invisible characters, staged sentence shapes, then score what is left
  on five local checks and run the brand's never-name check. Use whenever text
  needs to sound like a person, when the user says "polish this", "humanize",
  "does this sound like AI", "remove the em dashes", "de-slop", and before any
  caption, script, slide, comment, reply or DM is shown to the user. Also traces
  every number, quote and @handle to a source ("fact check this", "is this
  number right").
---

# Polish

> Works on its own with `snoozey-brand-setup`, which is bundled in this repo.

A caption that reads like a brand gets scrolled past. A script nobody could
say naturally gets a stumble on the first take. Both usually come from the
same handful of tells, and this removes them.

Two tools in this folder, both local, nothing uploaded:

```bash
python3 ~/.claude/skills/snoozey-de-slop/humanize.py draft.txt -o clean.txt --report   # fix what is safe to fix
python3 ~/.claude/skills/snoozey-de-slop/detect.py draft.txt clean.txt                  # score before and after
```

Then the brand check, every time. It also warns on any phrase from the
brand's `voice.md` "Rejected wording" table:

```bash
python3 ~/.claude/skills/snoozey-brand-setup/brand.py check clean.txt
```

Then the fact check. It traces every number, quote and @handle back to the
brand's `proof.md`, `voice.md` and `fact_sources`, plus anything the person
said this session:

```bash
python3 ~/.claude/skills/snoozey-de-slop/facts.py clean.txt --said "<their words from this chat>"
```

See "Facts" below for what each result means.

Both tools read `slop.json`: stock words with plain replacements, invisible
character classes, typographic swaps and structural tells, with a block of
Instagram-only phrasing at the end. Edit it. If the brand always says a word
the lexicon strips, take the word out.

## Fixed automatically

- **Invisible characters:** zero-width spaces and joiners, soft hyphens,
  byte-order marks, tag characters, non-breaking spaces. A keyboard does not
  type these, and they survive every copy and paste. The ones real text needs
  stay: the joiner inside an emoji sequence (a family, the rainbow flag, a
  skin-toned profession), the England, Scotland and Wales flags, and the
  joiners and direction marks Arabic-script and Indic words are spelled with.
- **Typography:** em dash to comma, en dash and the two Unicode hyphens to a
  plain hyphen, curly quotes to straight, ellipsis to three dots. Then the leftover punctuation is tidied.
- **Stock words:** delve, leverage, seamless, crucial, "in today's fast-paced
  world", plus "stop scrolling", "in today's video", "follow for more", "tag
  someone who needs this", each swapped for a plain word or removed.

## Flagged for you to rewrite

Changing a sentence's shape needs judgement, so these come back as flags:

- "It's not just X, it's Y" and "not only X but also Y"
- triads, three items for rhythm rather than meaning
- one-word rhetorical questions ("The result?")
- the video preamble ("in this video I'm going to...")
- emoji bullet lists, shouted runs of capitals, hashtag walls
- reflex bait ("follow for more", "double tap if")

Rewrite each flagged line by hand, keep the meaning, run `detect.py` again.

## The five checks

| check | measures | reads as machine when |
| --- | --- | --- |
| BURSTINESS | variation in sentence length | every sentence is the same length |
| SPECIFICITY | numbers, names, concrete markers | it is all abstract nouns |
| SLOP DENSITY | stock vocabulary per 100 words | the lexicon lights up |
| FINGERPRINT | invisible characters, dashes, curly quotes | it is typographically perfect |
| VOICE | contractions, person, staged shapes | no contractions, staged reveals |

PASS needs 70+ overall with no check under 55. The weakest check counts for
40% of the verdict, because one tell is enough.

## Say it honestly

These are five local heuristics. They are not GPTZero, Originality or any
other detector, they call no service, and they promise no verdict from one.
Fixing what they measure tends to move those numbers too. Never tell anyone
their text is "undetectable".

## Facts

A draft that sounds human but gets a number wrong is worse than one that
sounds stiff. `facts.py` pulls out every number (money, percentages, counts,
time spans, ranges like "8 to 30"), every quote of three words or more and
every @handle, and looks for each in the sources.

| result | means | do |
| --- | --- | --- |
| TRACED | same value, about the same thing | nothing |
| ROUNDED | a round version of an exact source value ($12,000 said, $11,870 in proof) | fine to say; show the exact one on screen |
| CHANGED | the value is in a source about something else ("three months" where the source says "three weeks"), or a quote in other words | use the source's version |
| OUT | only traces to a case marked "Status for posts: out" | cut it |
| UNTRACED | in no source | ask the person, or cut it |

Never show a draft with CHANGED, OUT or UNTRACED left in it. Fix those
first, or ask the person in one line per fact ("Is 47% yours? I can't find
it."). When they confirm a new number, add it to `proof.md` or `voice.md`
before using it, so the next check traces it.

What it can't do: it checks that a fact is in a source, not that the source
is right, and it can't tell a cause from a correlation in the same sentence.
Read each CHANGED line yourself.

## Order

1. `python3 ~/.claude/skills/snoozey-de-slop/humanize.py draft.txt -o clean.txt --report`
2. Rewrite the flagged lines.
3. `python3 ~/.claude/skills/snoozey-de-slop/detect.py draft.txt clean.txt`. Not PASS: fix the weakest check, go again.
   Two rounds is normal; five means the draft needs rewriting, not polishing.
4. `brand.py check clean.txt`. A never-name FAIL is never shown to the user as
   finished.
5. `facts.py clean.txt`. Fix or ask about every CHANGED, OUT and UNTRACED.
   The hand-back says in one line what was checked ("8 facts traced: 7 to
   proof.md and voice.md, 1 rounded").
6. Show the cleaned text with the score. Never the score alone.

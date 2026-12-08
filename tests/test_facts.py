#!/usr/bin/env python3
"""
Checks for snoozey-de-slop/facts.py (the fact check).

    python3 tests/test_facts.py

No brand, no network, no transcriber needed: sources and transcripts are
built in memory.
"""

import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "skills")


def load(folder, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SKILLS, folder, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


facts = load("snoozey-de-slop", "facts")
failures = []


def check(name, ok):
    print(("ok    " if ok else "FAIL  ") + name)
    if not ok:
        failures.append(name)


# ---------- facts.py ----------

PROOF = """# Proof

## Website rebuild for a dentist

- **The number:** enquiries went from 4 to 19 a month.

## From new lead to booked meeting

- **Status for posts:** out. Not discussed in posts.
- **The number:** meetings booked went from 8 to 30 a month.
- **More:** more than 1,600 hours saved.
"""
VOICE = """## Their words

| 2026-01-15 | Reel | "I closed $12,000 worth of deals in just three weeks. My friend told me, ship the ugly version first. I send at least five proposals a day. Follow @examplestudio" | English |

## Stories they've OK'd

| 2026-01-15 | $11,870 in signed deals in 3 weeks | Reels | |
"""
SOURCES = [facts.Source("proof.md", PROOF, facts.proof_out_spans(PROOF)), facts.Source("voice.md", VOICE)]


def status(draft, fact_contains):
    for r in facts.check(draft, SOURCES):
        if fact_contains in r["fact"]:
            return r["status"]
    return None


check("exact money traces", status("I closed $11,870 in deals.", "$11,870") == "TRACED")
check("said-round money traces", status("I closed $12,000 worth of deals.", "$12,000") == "TRACED")
check("a round version of an exact number is ROUNDED",
      status("We signed $12k of deals in 3 weeks.", "$12k") in ("ROUNDED", "TRACED"))
check("same number, wrong time unit is CHANGED",
      status("I closed $12,000 worth of deals in three months.", "three") == "CHANGED")
check("spelled count with the right unit traces",
      status("I send five applications a day.", "five") == "TRACED")
check("range traces as a pair", status("Enquiries went from 4 to 19 a month.", "4 to 19") == "TRACED")
check("range only in an out-of-posts case is OUT",
      status("We took them from 8 to 30 meetings.", "8 to 30") == "OUT")
check("number only in an out case is OUT", status("We saved 1,600 hours.", "1,600") == "OUT")
check("unknown percentage is UNTRACED", status("47% of agencies fail.", "47%") == "UNTRACED")
check("quote someone said traces", status('He told me "ship the ugly version first" that day.', "ship") == "TRACED")
check("invented quote is UNTRACED",
      status('He said "quit your job tomorrow and go all in".', "quit") == "UNTRACED")
check("known handle traces", status("Follow @examplestudio for more.", "@examplestudio") == "TRACED")
check("unknown handle is UNTRACED", status("Shout out @someoneelse.", "@someoneelse") == "UNTRACED")
check("dates are not facts", facts.check("Posted on 15 Jan and 2026-01-15.", SOURCES) == [])
check("counted lists are not facts",
      facts.check("Number one, just start.\nTwo, send proposals.\nAnd three, post.", SOURCES) == [])
check("years are not facts", facts.check("Back in 2024 I started.", SOURCES) == [])


print()
if failures:
    print(f"{len(failures)} failed")
    sys.exit(1)
print("all passed")

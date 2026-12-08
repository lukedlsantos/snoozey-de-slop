# snoozey-de-slop

**Take the machine out of a draft before anyone sees it, then check that every number, quote and @handle traces to a source.**

A skill for [Claude Code](https://claude.com/claude-code), by [snoozey](https://snoozeyai.com).

## Who it is for

Anyone who publishes text that Claude helped write.

## What it does

- `humanize.py` removes invisible characters, em dashes, curly quotes and stock AI words, and reports the staged sentence shapes it will not rewrite for you.
- `detect.py` scores a draft on five local checks (burstiness, specificity, slop density, fingerprint, voice) and compares two drafts.
- `facts.py` traces every number, quote and @handle to your `proof.md`, your `voice.md` and what you said this session.
- Runs your never-name check, so a private client name never ships.
- Is honest about its limits: five local heuristics are not GPTZero, and nothing here is "undetectable".

## What you get

- `snoozey-de-slop`: the skill, `humanize.py`, `detect.py`, `facts.py` and the editable word list `slop.json`.
- `snoozey-brand-setup`: the setup skill, which `facts.py` reads.
- Tests in `tests/`.

`snoozey-brand-setup` is bundled so this skill works on its own. It is the same copy in every snoozey Instagram repo, so installing several is safe.

## Install

```bash
git clone https://github.com/lukedlsantos/snoozey-de-slop.git
cp -R snoozey-de-slop/skills/* ~/.claude/skills/
```

Or copy the folders inside `skills/` into `~/.claude/skills/` by hand. Start a new Claude Code session, then say "set up my brand". `snoozey-brand-setup` asks three short batches of questions and writes a brand folder under `~/.claude/snoozey-brands/`. Every snoozey Instagram skill reads that same folder, so you set it up once.

## Requirements

- Python 3, standard library only.

## Optional keys

None. No key is needed and nothing here calls a paid service.

## What it will not do

It never posts, schedules, follows, likes or messages anyone. Every skill ends in text or files you use yourself. A number that is not in your brand folder does not get used.

## More snoozey skills

**Websites**: [snoozey-design](https://github.com/lukedlsantos/snoozey-design), [snoozey-website-samples](https://github.com/lukedlsantos/snoozey-website-samples), [snoozey-quiet-minimal](https://github.com/lukedlsantos/snoozey-quiet-minimal), [snoozey-showcase-video](https://github.com/lukedlsantos/snoozey-showcase-video), [snoozey-seo](https://github.com/lukedlsantos/snoozey-seo), [snoozey-docs](https://github.com/lukedlsantos/snoozey-docs)

**Instagram content**: [snoozey-reels](https://github.com/lukedlsantos/snoozey-reels), [snoozey-carousel](https://github.com/lukedlsantos/snoozey-carousel), [snoozey-captions](https://github.com/lukedlsantos/snoozey-captions), [snoozey-stories](https://github.com/lukedlsantos/snoozey-stories), [snoozey-engage](https://github.com/lukedlsantos/snoozey-engage), [snoozey-repurpose](https://github.com/lukedlsantos/snoozey-repurpose), [snoozey-content-plan](https://github.com/lukedlsantos/snoozey-content-plan), [snoozey-profile-audit](https://github.com/lukedlsantos/snoozey-profile-audit), [snoozey-scout](https://github.com/lukedlsantos/snoozey-scout), [snoozey-proof](https://github.com/lukedlsantos/snoozey-proof), [snoozey-review](https://github.com/lukedlsantos/snoozey-review)

**Sales and video**: [snoozey-gtm](https://github.com/lukedlsantos/snoozey-gtm), [snoozey-capcut-editor](https://github.com/lukedlsantos/snoozey-capcut-editor)

**Also**: [snoozey-reel-copy](https://github.com/lukedlsantos/snoozey-reel-copy), [reanimate-snoozey](https://github.com/lukedlsantos/reanimate-snoozey), [snoozey-humanizer](https://github.com/lukedlsantos/snoozey-humanizer)

## Credits and licence

Built on Jake Schincariol's MIT-licensed `instagram-agent-skill`. See `NOTICE.md`.

MIT. See `LICENSE`.

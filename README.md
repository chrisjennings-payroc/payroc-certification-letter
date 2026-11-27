# Payroc Integration Certification Letter

A Claude Code skill that drafts the certification letter sent to a partner. It interviews you, then fills a single-file HTML template. Open the result in a browser, finish any amber fields, sign, then **Print / Save as PDF** (or **Save .html** for an editable copy).

## Install

The skill lives in `skills/certification-letter/`. Link it into your personal skills folder:

```bash
ln -s "$PWD/skills/certification-letter" ~/.claude/skills/certification-letter
```

Then ask Claude to "write a certification letter for <partner>", or invoke `/certification-letter`.

## Layout

```
skills/certification-letter/
  SKILL.md                  # the interview and workflow Claude follows
  template.html             # the branded letter
  catalogue.json            # endpoint catalogue, generated from the OpenAPI spec
  answers.example.json      # schema for the interview answers
  scripts/fill_letter.py    # validates answers and fills the template
  scripts/sync_catalogue.py # regenerates the catalogue
```

Fill a letter without Claude:

```bash
python3 skills/certification-letter/scripts/fill_letter.py answers.json -o letter.html
```

## Endpoint catalogue

The "Certified API methods" list is generated from Payroc's OpenAPI spec (https://docs.payroc.com/openapi.json), not edited by hand.

```bash
python3 skills/certification-letter/scripts/sync_catalogue.py          # refresh catalogue.json and the copy embedded in the template
python3 skills/certification-letter/scripts/sync_catalogue.py --check  # list new/removed/renamed operations; exit 1 if stale
```

- `catalogue.json` is the generated catalogue, keyed by `METHOD /path`.
- Grouping is controlled by `TAG_MAP` in the script. A spec tag it doesn't know is reported as **UNMAPPED**; add it to `TAG_MAP`.
- The Base URL picker only appears in the Transactions group.

## Automated check

`.github/workflows/catalogue-drift.yml` runs `--check` every Monday (and on demand from the Actions tab). On drift it opens, or updates, a single issue labelled `catalogue-drift`, and closes it when the catalogue matches the spec again.

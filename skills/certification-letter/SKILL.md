---
name: certification-letter
description: >-
  Drafts a Payroc Integration Certification Letter for a partner. Use this skill whenever the user
  wants to write, start, fill in or issue a certification letter, a certification sign-off, or a
  "cert letter" for an ISV, referral partner or PayFac that has finished UAT and Production testing.
  Runs a short interview (partner, contact, certified API areas and methods, features, payment
  methods, hardware, approved flows, signer) and fills the bundled branded HTML template, whose
  endpoint catalogue is generated from Payroc's OpenAPI spec. The result is an editable HTML letter
  the engineer finishes, signs and prints to PDF in the browser. Also use it to refresh the endpoint
  catalogue when the OpenAPI spec changes. Do NOT use it to scope an integration (that is the
  Solution Design) or to call Payroc APIs.
metadata:
  version: "0.1.0"
  category: sales-engineering
  status: draft
---

# Certification Letter

Produces a filled copy of `template.html` (next to this file) from an interview. The template is a
single self-contained HTML page: amber fields to edit, an × on every API method, feature, payment
method and best practice that was *not* certified, a type-or-draw signature box, **Save .html** and
**Print / Save as PDF**. None of that is rebuilt per letter; the skill only pre-fills it.

`<skill-dir>` below is the folder this SKILL.md was loaded from.

## Step 0: check the endpoint catalogue

```bash
python3 <skill-dir>/scripts/sync_catalogue.py --check
```

Exit 0 means the catalogue matches `https://docs.payroc.com/openapi.json`. Exit 1 lists new,
removed or renamed operations, or an UNMAPPED tag. Tell the user, and offer to run the script
without `--check` (it rewrites `catalogue.json` and the copy embedded in `template.html`). An
UNMAPPED tag needs a new entry in `TAG_MAP` in `scripts/sync_catalogue.py` first. If the network is
unavailable, carry on with the committed catalogue and say so.

## Step 1: interview

Ask in small groups, not one long form. Skip anything the user already gave you. **Never invent
IDs, dates, scenario counts or contacts**; anything not provided stays an amber placeholder.

1. **Partner**: DBA name, technical contact (name and title), certification date (default: today),
   Reference (project or ticket ID).
2. **Integration**: approach (any of `REST API`, `SDK`, `Hosted Fields`, `Hosted Pages`,
   `Payroc Cloud`), Solution Design name/version, certification script name, completion date and
   number of scenarios passed.
3. **Certified API methods**: which areas were certified. Show the area names from
   `catalogue.json` (the `sub[].name` values, grouped by Boarding, Funding, Transactions,
   Reporting). Whole areas go in `certified_areas`; use `certified` (keys such as
   `POST /payments`) only when part of an area was certified. If any Transactions method runs on
   Worldnet, note which in `base_urls` (`Worldnet` or `Both`; default is Payroc).
4. **Value-added features and payment methods**: which of the template's rows were certified, with
   a comment where the partner has one. Rows not listed are removed. Feature names are the `VAF`
   list in `template.html`, payment methods the `PM` list.
5. **Hardware**: device model, SDK/firmware version, comment; or none (the whole block is removed).
6. **Approved flows**: Pricing Intent ID(s), ISV funding account and funding recipient account(s),
   any unique payment flow approved by Risk. Give each as a `{flow, config}` row.
7. **Best practices**: all are kept by default. Offer to drop the "If integrated" ones that do not
   apply (webhooks, bank-transfer returns, card-present, disputes, wallets, funding).
8. **Signer**: name and title of the Payroc person signing. The signature itself is never filled in;
   the signer types or draws it in the browser.

## Step 2: write the answers file

Write JSON using `answers.example.json` (same folder) as the schema. Every key is optional. Put it
in the user's working directory or scratchpad, not in the skill folder.

## Step 3: generate the letter

```bash
python3 <skill-dir>/scripts/fill_letter.py answers.json -o "Payroc-Integration-Certification-Letter-<Partner>.html"
```

The script exits 1 and prints `ERROR` lines for unknown operation keys, areas, base URLs, approach
values or recommendation titles; fix the answers and rerun. `WARN` lines are not fatal (for example
a feature name that is not in the template, which is added as a custom row, or no `certified`
list, which leaves every method listed).

## Step 4: hand off

Open the file for the user (`open <file>`), then summarise in a few lines:
- how many API methods and areas remain, which features and payment methods were kept
- what is still an amber placeholder and needs a human (usually IDs, hardware comments, anything
  they did not know)
- that the signature is theirs to add, then **Print / Save as PDF** to issue

Remind them the letter is a template plus a small block of answers; use **Save .html** in the
browser for an editable copy of their final edits.

## Files

| File | Purpose |
| --- | --- |
| `template.html` | The branded letter. Contains the catalogue between `/*CATALOGUE:START*/` and `/*CATALOGUE:END*/`; do not edit that by hand. |
| `catalogue.json` | Generated endpoint catalogue, keyed by `METHOD /path`. |
| `scripts/sync_catalogue.py` | Regenerates the catalogue from the OpenAPI spec (`--check` reports drift). Grouping is `TAG_MAP`. |
| `scripts/fill_letter.py` | Validates answers and injects them into the template. |
| `answers.example.json` | Answers schema, by example. |

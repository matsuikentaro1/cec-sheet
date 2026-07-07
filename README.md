# CEC Sheet Builder

Build a Claim–Evidence–Citation (CEC) sheet — an HTML table that maps each claim in a paper to the supporting articles' key findings and citations.

Designed to prevent hallucinated references: bibliographic data (authors, journal, volume/issue/pages, year, DOI, abstract) is fetched live from the PubMed E-utilities API and never manually entered.

## What is a CEC sheet?

A CEC sheet organizes the literature behind a manuscript's Introduction or Discussion into a structured table:

| Column | What goes in it |
|--------|----------------|
| **Claim** | The assertion you're making in your manuscript |
| **Evidence** | The key finding from each supporting paper (summarized from the abstract) |
| **Citation** | Full bibliographic reference (auto-fetched from PubMed) |
| **Support level** | `direct` / `partial` / `concept` |

Each row includes a clickable PMID/DOI link and a collapsible abstract for on-the-spot verification.

## Features

- Bibliographic data fetched live from PubMed efetch (XML API) — zero fabrication
- Collapsible abstract on every row for immediate source verification
- Support level badges: direct support / partial support / background/concept
- Clean, responsive HTML output — no external dependencies
- Pure Python, standard library only (urllib, xml.etree)

## Requirements

- Python 3.8+
- Internet connection (for PubMed API)

No external packages needed.

## Usage

### As a Claude Code skill (recommended)

Copy the directory to `~/.claude/skills/cec-sheet/`. Claude Code will read `SKILL.md` and handle the workflow — gathering PMIDs, writing evidence summaries, editing the script, and running it.

```bash
git clone https://github.com/matsuikentaro1/cec-sheet.git
cp -r cec-sheet ~/.claude/skills/cec-sheet
```

Then say "CECシート" or "主張と文献の対応表" in Claude Code.

### Standalone

1. Copy `make_cec_sheet.py` to your manuscript folder.

2. Edit the configuration section at the top:

```python
TITLE = "Your Paper Title"
TOPIC = "Short topic description"
OUTPUT_FILENAME = "CEC_sheet.html"

THEMES = [
    {
        "title": "1. Background on X and Y",
        "claim": "X is associated with Y in the general population",
        "refs": [
            {"pmid": "12345678", "support": "direct",
             "evidence": "Cross-sectional study of N=10,000 showing X-Y association (OR=1.5, 95%CI 1.2-1.8)"},
            {"pmid": "23456789", "support": "partial",
             "evidence": "Found similar association but only in subgroup Z"},
        ],
    },
]
```

3. Run:

```bash
python make_cec_sheet.py
```

4. Open the generated HTML in a browser.

## Support levels

| Level | Badge | When to use |
|-------|-------|-------------|
| `direct` | Direct support | The paper's main results directly back the claim |
| `partial` | Partial support | Related but limited (different population, subgroup only, etc.) |
| `concept` | Background/concept | Definitions, background knowledge, conceptual framework |

## Related tools

- [codex-refs](https://github.com/matsuikentaro1/codex-refs) — Search and build a verified reference CSV from PubMed (feeds into CEC sheet)
- [endnote-insert](https://github.com/matsuikentaro1/endnote-insert) — Convert citation markers in .docx to EndNote field codes

## License

MIT

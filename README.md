> **Import goods and sell online? Want your AI agent to do the landed-cost, reorder and invoice-checking maths properly instead of guessing? This is for you.**
> importer-skills is a pack of five Agent Skills (SKILL.md folders) with small, tested, dependency-free scripts. Drop them into Claude Code or any agent that supports the Agent Skills format.

<div align="center">

# importer-skills

**Agent Skills for small importers and online sellers: landed cost, supplier quote comparison, reorder point, invoice check, month-end checklist.**

[![CI](https://github.com/purkat0301-sys/importer-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/importer-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](#quick-start)

<img src="docs/demo.png" alt="invoice-check skill script finding a total mismatch, a duplicate and a price above the PO" width="900">

<sub>Real output of the <code>invoice-check</code> skill's script on a synthetic invoice (JSON from <a href="https://github.com/purkat0301-sys/pdf-tables-mcp">pdf-tables-mcp</a>).</sub>

</div>

---

## Why

Ask a general chat model "what does this product cost me landed?" and you often get a confident answer built on a duty or VAT rate from memory.
These skills tell the agent what to ask for, which formula to use, and to run a tested script for the numbers. They contain **no tax rates**: every rate comes from the user or an official source, and every skill carries a "not tax advice" disclaimer.

## Features

| Skill | What the agent can do | Script |
|---|---|---|
| 📦 [`landed-cost`](skills/landed-cost/SKILL.md) | landed cost, unit cost, profit, margin, break-even and target price per SKU | `landed_cost.py` (exact decimals) |
| ⚖️ [`supplier-quote-compare`](skills/supplier-quote-compare/SKILL.md) | rank supplier quotes for the quantity you need: MOQ and pack-size overbuy, price breaks, landed cost per unit, cash outlay, lead time, expiry | `compare_quotes.py` |
| 🔔 [`reorder-point`](skills/reorder-point/SKILL.md) | safety stock, reorder point, days of cover, order quantity with MOQ and pack size | `reorder.py` |
| 🧾 [`invoice-check`](skills/invoice-check/SKILL.md) | line maths, subtotal, VAT, total, duplicates, PO price and quantity check | `check_invoice.py` |
| 🗓️ [`month-end-checklist`](skills/month-end-checklist/SKILL.md) | a dated close checklist with owners and evidence, deadlines left to the accountant | template + reference |

- 🧪 Scripts are standard-library Python, covered by tests, and give the **same numbers** as the full CLIs [landed-cost](https://github.com/purkat0301-sys/landed-cost) and [reorder-point](https://github.com/purkat0301-sys/reorder-point) (checked in the test suite)
- ✅ Every skill passes [agent-skill-lint](https://github.com/purkat0301-sys/agent-skill-lint) `--strict` in CI
- 🚫 A test fails the build if a tax or duty rate appears anywhere in the skills

## Quick start

```bash
git clone https://github.com/purkat0301-sys/importer-skills
cp -r importer-skills/skills/* ~/.claude/skills/      # Claude Code; other agents: their skills folder
python importer-skills/skills/landed-cost/scripts/landed_cost.py --price 25 --cost 9 --freight 300 --qty 200 --duty 10% --import-vat 12% --fee 15%
```

The rates in that last command are made-up example inputs. Then just ask your agent, for example *"Here is my shipment, what is the landed cost per SKU and what should I charge for 30% margin?"*

<img src="docs/tree.png" alt="files in the pack (0.1.0, before supplier-quote-compare was added) and agent-skill-lint passing" width="900">

## How it works

```mermaid
flowchart LR
    U[User question] --> A[Agent]
    A -->|description matches| S[SKILL.md<br/>inputs, steps, rules]
    S -->|asks for missing rates| U
    S --> P[scripts/*.py<br/>tested maths]
    P --> A
    A --> R[Answer with numbers,<br/>sources of rates, disclaimer]
```

The agent only loads a skill's full instructions when its `description` matches the request, so the pack costs almost nothing when it is not needed.

<p>
<img src="docs/landed.png" alt="landed_cost.py on two SKUs" width="440">
<img src="docs/reorder.png" alt="reorder.py on six SKUs" width="440">
</p>

## Compared with the inspiration

Inspired by the format of [anthropics/skills](https://github.com/anthropics/skills) (the public Agent Skills repository) and by [openaccountant/skills](https://github.com/openaccountant/skills) (open-source financial skills for agents). All content here is new and aimed at importers and online sellers.

| | importer-skills | openaccountant/skills | anthropics/skills |
|---|---|---|---|
| Focus | import costs, stock, supplier invoices | personal and small-business finance (44 skills per its description) | general: documents, design, development |
| Landed cost with duty and import VAT | ✅ | ❌ not in its `business/` folder (it has `break-even-calc`, `pricing-optimizer`) | ❌ |
| Reorder point / safety stock | ✅ | ❌ not in its `business/` folder | ❌ |
| Supplier invoice check vs PO and register | ✅ | see project (`invoice-aging` covers receivables) | ❌ |
| Month-end close checklist | ✅ | ✅ `month-end-close` | ❌ |
| Payment-platform imports (Stripe, PayPal, Wise...) | ❌ | ✅ | ❌ |
| Scripts tested in CI, lint gate, no-hard-coded-rates test | ✅ | see project | see project |

## FAQ

**Which agents can use this?** Any agent that reads the Agent Skills `SKILL.md` format (for example Claude Code). The scripts also run on their own.

**Why no VAT or duty rates?** They depend on country, product code and date, and change. A wrong built-in rate would be worse than none. The skills make the agent ask.

**Is this tax or accounting advice?** No. It is maths and a checklist. Confirm rates, deadlines and treatment with official sources or a professional.

## Limitations

- Five skills so far; English only.
- `supplier-quote-compare` compares price, landed cost, MOQ, lead time and validity only; quality, supplier reliability and payment terms are left to the user.
- Invoice checks need structured lines (CSV or extractor JSON); they do not read PDFs themselves (use pdf-tables-mcp).
- Reorder maths assumes past demand is representative (no seasonality).

## Roadmap

See [ROADMAP.md](ROADMAP.md): cash-flow forecast, marketplace payout reconciliation, price-change skill.

## Related tools

[landed-cost](https://github.com/purkat0301-sys/landed-cost) · [reorder-point](https://github.com/purkat0301-sys/reorder-point) ·
[pdf-tables-mcp](https://github.com/purkat0301-sys/pdf-tables-mcp) · [recon-kit](https://github.com/purkat0301-sys/recon-kit) ·
[agent-skill-lint](https://github.com/purkat0301-sys/agent-skill-lint)

Prefer a spreadsheet? Paid workbooks by the same author for the same tasks: [Landed Cost & Profit Calculator for Importers](https://purkat.gumroad.com/l/hcboye) (pairs with the `landed-cost` skill) · [Small Shop Inventory & Reorder Tracker](https://purkat.gumroad.com/l/gdtqrm) (pairs with the `reorder-point` skill). The skills themselves are free and complete without them.

## Contributing

New skills and fixes are welcome. Each skill needs: a disclaimer, no hard-coded tax rates, tests for any script, and `agent-skill-lint skills --strict` passing. Run `pytest`.

## License

[MIT](LICENSE)

---
name: month-end-checklist
description: Walk a small importer or online seller through month-end close - bank and payout reconciliation, invoices, import documents, stock count, VAT preparation and reports - and produce a dated checklist with owners and evidence. Use when the user mentions month-end, closing the books, preparing for their accountant, or asks what to check at the end of the month.
license: MIT
metadata:
  version: "0.1.0"
  disclaimer: not tax or accounting advice; no rates or deadlines included
---

# Month-end checklist

> **Not tax, customs or accounting advice.** Filing deadlines, VAT rules and rates differ by country and change over time. This skill ships with no rates or deadlines: always take them from official sources (your tax and customs authorities) or a licensed accountant, and say so to the user.

## Steps
1. Ask for: the month being closed, the countries they sell in and import into, their sales channels (marketplaces, own shop), their bank and payment accounts, and whether an accountant files their returns.
2. Copy `assets/checklist_template.md` and keep only the sections that apply (see `references/checklist.md` for what each item means and what counts as evidence).
3. Fill in the month, the accounts and channels by name, and leave every filing deadline as "confirm with your accountant / tax authority" unless the user gives the date.
4. Go through the list with the user one section at a time; mark an item done only when the user confirms it or you have seen the evidence (a reconciled report, a file).
5. Finish with the open items and who owns each.

## Rules
- Never state a filing deadline, VAT rate or threshold from memory.
- Never mark an item done that the user has not confirmed.
- Useful helpers when the data is in files: `invoice-check` (this pack), `landed-cost` (this pack), the open-source `recon-kit` for bank-to-invoice matching and `csv-rescue` for broken bank CSV exports.

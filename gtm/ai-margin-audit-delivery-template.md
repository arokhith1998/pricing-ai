---
title: "AI pricing and margin audit: delivery template for the written readout (draft)"
created: 2026-12-01
updated: 2026-12-01
tags: [gtm, audit-first, ai-margin, delivery-template, readout, pk-97, draft]
status: draft
source: gtm/ai-margin-audit-runbook.md (Day 11, Day 12, Day 13, Day 14, method log section); gtm/ai-margin-audit-offer.md; gtm/ai-margin-audit-data-request.md; pricing/cost_basis.py (LABELS); pricing/schema.py; pricing/billing.py; docs/agents/DECISIONS.md ADR-006, ADR-007, ADR-008; docs/reviews/2026-11-10-audit-first/FOUNDER-DECISIONS.md F1, F12, F16; docs/reviews/2026-11-10-audit-first/TASKS-proposed.md; docs/agents/project_state.json PK-99 to PK-105, PK-115; docs/design/2026-11-10-margin-health-analysis.md (sentence ids S01 to S83, section 3.1); founder rulings R1 to R5 on the PR 102 review (2026-12-01)
---

# AI pricing and margin audit: delivery template

Draft for founder review. Nothing here has been sent. The founder sends the readout PDF and the
method appendix; no one else does. This file holds **placeholders only**. No customer data exists,
none is invented, and a filled copy of this template lives only in the customer folder
`C:\pricekeel-customer-data\<customer-slug>\`, never in the repo or the vault.

Companion files: [[ai-margin-audit-workbook-spec]] (every figure slot below is produced by a named
formula there) · [[ai-margin-audit-runbook]] · [[ai-margin-audit-offer]] · [[ai-margin-audit-data-request]].

## How to use this template

1. Copy the body (from "Readout" down to the end of the method appendix section) into the customer
   folder. Delete every block that begins "Author note".
2. Fill each `{{slot}}` from the workbook. If the workbook cannot produce a slot, write the stated
   reason in its place. Never leave a slot blank and never fill it with a guess.
3. Do not add a section, a figure, or a claim that is not here. Extra cuts are the follow-on, not
   the readout.

## Slot rules (apply to every section)

- **Placeholder form.** `{{slot_name}}` is a figure or text the workbook supplies. Nothing in this
  file is a result. This file shows no example numbers. If you add an illustrative number while
  drafting, label it "illustrative, not a result" and remove it before the copy leaves your machine.
- **Label rule (ADR-006, F1, F16).** Every figure that relates revenue to cost, and every share,
  percentage, rank or threshold derived from such a figure, is written
  `{{figure}}, contribution margin, customer-supplied cost basis`. That text is copied verbatim from
  `LABELS["declared_cost"]` in `pricing/cost_basis.py`. It is the only margin wording used anywhere
  in the readout. No other margin label is used, there is no net or gross figure, and the wording
  never describes a revenue-only figure.
- **Cost-only figures** (cost per unit, share of cost) carry the same verbatim label, because the
  cost behind them is the customer-supplied basis.
- **Revenue-only figures** (pilot split, bill variance, discount share, revenue shares) are tagged
  `{{figure}}, revenue-only, no cost basis applies`. **Unit counts** (usage per month) are tagged
  `{{figure}}, usage-only, no cost basis applies`.
- **Allocated and unallocated cost are separate lines everywhere.** Allocated cost is cost the customer
  confirmed a rule for, and every allocated row is labelled "allocated". Unallocated cost (cost
  that could not be attributed to a customer) is its own line, outside every account total and every
  percentage, and is never spread across customers.
- **Whole calendar months only.** A billing period is scored only if it is a whole number of calendar
  months. Nothing is prorated and no period is rounded to a month.
- **Finding mark.** Every finding ends with exactly one of: `[computed from data]`,
  `[computed under an assumption: {{assumption_id}}]`, `[judgement]`.
- **Wording.** We recommend, you decide. No outcome promise, no recovery figure, no forecast, no
  "increase", no "autonomous". No fee, price, or follow-on offer appears anywhere in the readout. No
  em dashes: use commas, colons, periods.

---

# Readout

**Prepared for:** {{customer_slug}} · **Validated intake date (Day 0):** {{day0_date}} ·
**Readout date:** {{readout_date}} · **Window:** {{window_start}} to {{window_end}} ·
**Currency:** {{book_currency}}

## Refusal branch (use instead of sections 1 to 13 when the declaration is absent)

> Author note: when the workbook's `readout_state` is `cost_basis_not_declared` (no written upload
> declaration that the cost file is the customer's own cost of serving), do not issue sections 1 to 13.
> ADR-006 and ADR-007: refuse rather than compute and caveat. No customer table, no accounts list, no
> shares, no break-even, no tail, and no figure that relates revenue to cost appears anywhere.

This readout cannot be issued yet. {{refusal_reason}}: we do not have your written declaration that the
cost file is your own cost of serving, so we treat the file as a cost proxy and state no revenue-less-cost
result for any customer. What we can state is limited to the revenue-only reviews (sections 8 to 11),
each tagged revenue-only. What we need from you: the written declaration, made once
per cost file. Nothing is estimated in its place. We recommend; you decide.

## 1. Headline

> Author note: Day 11 says headline first. One sentence on the customer's numbers. Triple-check it from
> the raw files on Day 12: the slide must equal the spreadsheet.

{{headline_sentence}}

Slots that may appear in the sentence:

- Accounts that cost more to serve than they paid: {{negative_count}} of {{scored_accounts}} scored
  accounts, using cost as supplied, contribution margin, customer-supplied cost basis.
  `[computed from data]`
- Combined shortfall on those accounts: {{negative_shortfall}},
  contribution margin, customer-supplied cost basis. `[computed from data]`
- If the readout state is `upper_bound`, the sentence says so: "These are upper bounds, because
  {{unallocated_share}}, contribution margin, customer-supplied cost basis, of cost could not be
  attributed to a customer."

## 2. Disclosure block

> Author note: Day 11 puts this before any finding. Counts only, no names or codes in this block.
> Sentence ids in the design doc (S01 to S83) are for the author only.

**What we read (per file).**

| File | Rows read | Duplicates collapsed | Rows excluded, with reason | Date range |
|---|---|---|---|---|
| Invoices with line items | {{a1_rows}} | {{a1_dupes}} | {{a1_excluded_by_reason}} | {{a1_range}} |
| Subscriptions | {{a2_rows}} | {{a2_dupes}} | {{a2_excluded_by_reason}} | {{a2_range}} |
| Credit notes and refunds | {{a3_rows}} | {{a3_dupes}} | {{a3_excluded_by_reason}} | {{a3_range}} |
| Model-provider cost export | {{b_rows}} | {{b_dupes}} | {{b_excluded_by_reason}} | {{b_range}} |
| Cloud, storage, hosting lines | {{c_rows}} | {{c_dupes}} | {{c_excluded_by_reason}} | {{c_range}} |
| Customer list | {{d_rows}} | {{d_dupes}} | {{d_excluded_by_reason}} | {{d_range}} |

**Basis (S01).** Basis: contribution margin, customer-supplied cost basis. Cost is the lines in the
files you supplied ({{cost_categories_present}}) under your written declaration that the cost file
is your own cost of serving. It is not full cost of goods sold, and we did not verify it against
your ledger. Method: billing revenue less declared cost.

**Join through your key map.** Cost keys in your key map: {{keymap_entries}}. Matched to a billing
account: {{keys_matched}}. Unmatched: {{keys_unmatched}}. Mapped to an account with no billing rows:
{{keys_no_billing}}. Duplicated (one key to two accounts, refused): {{keys_duplicated}}. We did not
infer or guess any match. Cost joins to your billing account (the code you assigned in the billing
exports). Customer codes in the tables below come from the account-to-customer-code table you
supplied, a separate step that plays no part in the join.

**Where every cost dollar went (S04).** Four lines that add to total valid cost. The reconciliation
gap is {{recon_gap}}, contribution margin, customer-supplied cost basis. It must be within half a cent
per allocated pool-month (exactly zero when no allocation rule was confirmed) before this readout is
issued.

| Line | Cost | Share of total valid cost | Lines |
|---|---|---|---|
| Placed in a customer billing period, attributed directly through your key map | {{direct_cost}}, contribution margin, customer-supplied cost basis | {{direct_share}}, contribution margin, customer-supplied cost basis | {{direct_rows}} |
| Placed in a customer billing period, allocated by a rule you confirmed ({{allocation_rules_named}}) | {{allocated_cost}}, contribution margin, customer-supplied cost basis | {{allocated_share}}, contribution margin, customer-supplied cost basis | {{allocated_rows}} |
| **Unallocated: could not be attributed to any customer** | {{unallocated_cost}}, contribution margin, customer-supplied cost basis | {{unallocated_share}}, contribution margin, customer-supplied cost basis | {{unallocated_rows}} |
| Left out with a reason (see the exclusions table) | {{excluded_cost}}, contribution margin, customer-supplied cost basis | {{excluded_share}}, contribution margin, customer-supplied cost basis | {{excluded_rows}} |
| Total valid cost read | {{total_valid_cost}}, contribution margin, customer-supplied cost basis | 100 percent | {{total_rows}} |

- **Attribution coverage:** {{attribution_coverage}}, contribution margin, customer-supplied cost basis
  (cost placed directly plus allocated, divided by total valid cost). `[computed from data]`
- Unallocated cost is shown above as its own line. It is not included in any customer figure in this
  readout and is not spread across customers.
- {{upper_bound_sentence}} (S06: appears only if the unallocated share is above 20 percent. Text: "Cost
  that could not be attributed is {{unallocated_share}},
  contribution margin, customer-supplied cost basis, of cost dollars, above the 20 percent line. Every
  account figure is an upper bound on its result: attributing the missing cost can only lower it.")
- {{allocated_caution_sentence}} (S05: appears only if the allocated share is 30 percent or more. Text:
  "{{allocated_share}}, contribution margin, customer-supplied cost basis, of the cost behind these
  figures was allocated by your rule, so it shows the rule, not measured use by customer.")
- Shared cost with no rule you confirmed stays unallocated. We applied no rule you did not confirm
  and never allocated in proportion to revenue unless you confirmed that rule by name.
- Allocated cost goes only to billing periods of exactly one month. Pool cost that would have gone to an
  account billed for a longer period is in the unallocated line, reason `pool_cost_period_not_monthly`:
  {{pool_long_period_cost}}, contribution margin, customer-supplied cost basis, in {{pool_long_period_rows}}
  account-periods.
- The unallocated line by reason: {{unalloc_by_reason}} (reasons: account has no billing rows, pool driver
  missing, key not in your map, shared cost with no confirmed rule, pool cost period not monthly), each
  amount labelled contribution margin, customer-supplied cost basis.

**Left out of the analysis, with counts and dollars (S80, S81).**

| Reason | Count and noun | Dollars left out |
|---|---|---|
| Cost lines: {{cost_exclusion_reason_text}} (for example spans two billing periods, falls in a month with no billing period, currency differs from the book currency, negative amount, duplicate, conflict) | {{cost_exclusion_count}} {{cost_exclusion_noun}} | {{cost_exclusion_dollars}}, contribution margin, customer-supplied cost basis |
| Billing periods: {{billing_exclusion_reason_text}} (for example not a whole number of calendar months, outside the dates of the cost file, refund or negative amount, currency differs from the book currency) | {{billing_exclusion_count}} {{billing_exclusion_noun}} | {{billing_exclusion_dollars}}, revenue-only, no cost basis applies |

- Vendor credits (negative cost lines) left out, by account: {{credits_by_account}},
  contribution margin, customer-supplied cost basis. Leaving a credit out can only make an account look worse than it is.
- Billed accounts with no cost rows in the file: {{accounts_no_cost}} (revenue
  {{accounts_no_cost_revenue}}, revenue-only, no cost basis applies). They are not scored, and an
  absent cost is not read as zero.
- Refunds and credit notes: {{refund_periods}} periods with a negative invoiced amount were left out, and
  credit notes for those accounts total {{refund_credit_notes}}, revenue-only, no cost basis applies.
- Credit notes and refunds in the window: {{a3_flagged_accounts}} accounts have refunds or unapplied
  credit notes dated inside the window, totalling {{a3_total}}, revenue-only, no cost basis applies.
  Credit notes already applied to an invoice ({{a3_applied_total}}, revenue-only, no cost basis applies)
  are already out of revenue, so they are not subtracted again. The revenue used for every result is as
  invoiced (already after applied credits). For each flagged account the tables show "revenue less
  refunds and unapplied credit notes" beside the result, so you can see the effect.
- Items excluded for definition reasons: {{excluded_items}} (for example one-time and setup fees, tax,
  provider and payment processing fees, which are not cost of goods).

**Reconciliation to your own totals.**

| Check | Result | Tolerance stated |
|---|---|---|
| Invoiced revenue by month against the totals you stated | {{recon_revenue_result}}, revenue-only, no cost basis applies | {{recon_tolerance}}, revenue-only, no cost basis applies |
| Provider cost by month against your provider bill (valid cost only; duplicate copies are not added back) | {{recon_cost_result}}, contribution margin, customer-supplied cost basis | {{recon_tolerance}}, contribution margin, customer-supplied cost basis |
| Cloud and storage cost against your cloud bill, if you stated one | {{recon_cloud_result}}, contribution margin, customer-supplied cost basis | {{recon_tolerance}}, contribution margin, customer-supplied cost basis |

Cost lines left out for hygiene reasons (for example vendor credits) are shown beside each cost check
({{hygiene_excluded_beside_check}}, contribution margin, customer-supplied cost basis), so any gap to your
bill can be traced.

**Read this first.** These findings are historical and correlational, built on the cost basis you
supplied. They are not a forecast, not a recovery promise, and not a prediction of how your customers
react to a new price. We recommend; you decide.

## 3. Customer health table

Basis: contribution margin, customer-supplied cost basis. One row per scored account, over the
window, shown under the customer code from your account table. Direct and allocated cost are separate
columns. Unallocated cost is not in this table.

| Customer code | Plan | Months active | Revenue | Revenue less refunds and unapplied credit notes | Direct cost | Allocated cost | Attributed cost (direct plus allocated) | Contribution margin, customer-supplied cost basis | Percent of revenue, contribution margin, customer-supplied cost basis | Allocated share of attributed cost, contribution margin, customer-supplied cost basis | Attribution confidence | Health band | Uncertain? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| {{customer_code}} | {{plan}} | {{months_active}} | {{revenue}}, revenue-only, no cost basis applies | {{revenue_less_a3}}, revenue-only, no cost basis applies ({{a3_flag}}) | {{direct_cost_row}}, contribution margin, customer-supplied cost basis | {{allocated_cost_row}}, contribution margin, customer-supplied cost basis | {{attributed_cost_row}}, contribution margin, customer-supplied cost basis | {{cm_row}}, contribution margin, customer-supplied cost basis | {{cm_pct_row}}, contribution margin, customer-supplied cost basis | {{allocated_share_row}}, contribution margin, customer-supplied cost basis | {{direct_or_allocated}} | {{health_band}} | {{uncertain_flag}} |

Below the table, always printed as a separate, final line and never summed into the rows above:

| Line | Cost |
|---|---|
| Unallocated cost (not attributable to any customer) | {{unallocated_cost}}, contribution margin, customer-supplied cost basis |

Book totals over scored accounts: revenue {{book_revenue}} (revenue-only, no cost basis applies);
attributed cost {{book_attributed_cost}}, contribution margin, customer-supplied cost basis; pooled
result {{book_cm}}, contribution margin, customer-supplied cost basis; pooled percent of revenue
{{book_cm_pct}}, contribution margin, customer-supplied cost basis (stated only with 15 or more scored
accounts; otherwise the totals only, with the reason).

- Health band thresholds: negative means attributed cost exceeds revenue; thin means a result at or below
  {{band_thin_max}}, contribution margin, customer-supplied cost basis, of revenue; healthy is above it.
  The thin threshold is a judgement call, set with you, and listed in the method appendix. `[judgement]`
- "Uncertain" marks an account whose result changes sign between direct-only cost and direct plus
  allocated cost, or under the alternative rule you confirmed. We mark it uncertain and do not assert
  it. `[computed under an assumption: {{assumption_id}}]`
- Attribution confidence is `direct` when all of the account's attributed cost came through your key
  map, and `allocated` when any of it came from a rule.
- Table finding: {{health_findings}} `[computed from data]`

## 4. Plan-level cost floor

Basis: contribution margin, customer-supplied cost basis. Break-even is worked out for each customer
from that customer's own fixed fee, price per unit and cost per unit. It is the usage level at which
that customer's revenue stops covering its cost, an arithmetic result on the declared cost basis, not a
recommended price.

**Per customer:**

| Customer code | Plan | Fixed fee per month | Price per {{unit_name}} | Cost per {{unit_name}} | Break-even usage per month | Usage per month | Headroom | Shape |
|---|---|---|---|---|---|---|---|---|
| {{customer_code}} | {{plan}} | {{fixed_fm}}, revenue-only, no cost basis applies | {{price_pu}}, revenue-only, no cost basis applies | {{cost_pu}}, contribution margin, customer-supplied cost basis | {{break_even_usage}}, contribution margin, customer-supplied cost basis | {{usage_pm}}, usage-only, no cost basis applies | {{headroom}}, contribution margin, customer-supplied cost basis | {{shape}} |

Shape is one of: `break_even` (headroom below 1 means already past break-even), `price_above_cost` (every
extra unit adds to the result), `negative_at_any_usage` (fixed fee is zero and the price per unit is below
cost per unit, so no usage covers cost), `insufficient_data` (fewer than three aligned periods carrying
usage, metered revenue and cost).

**Per plan:**

| Plan | Customers scored | Same fixed fee for every customer on the plan? | Plan break-even usage per month | Range of customer break-even | Customers already past break-even |
|---|---|---|---|---|---|
| {{plan}} | {{n_scored}} | {{fixed_same}} | {{plan_break_even}}, contribution margin, customer-supplied cost basis | {{customer_range}}, contribution margin, customer-supplied cost basis | {{n_past_break_even}} |

- "Customers scored" counts customers with a break-even shape of `break_even`, `price_above_cost` or
  `negative_at_any_usage`. Customers with `insufficient_data` are in no plan figure, and a plan with none
  reads `insufficient_data`.
- A plan figure appears only when every customer on the plan has the same fixed fee. Otherwise the cell
  reads "per-customer range only" and no pooled figure is produced for that plan.
- Cost per {{unit_name}} across the book: median {{cpu_p50}},
  contribution margin, customer-supplied cost basis; 90th percentile {{cpu_p90}}, contribution margin, customer-supplied cost basis. Stated only with
  15 accounts (median) or 20 (90th percentile); otherwise the per-customer figures only.
- Break-even assumes cost is proportional to usage at each customer's own cost per unit. Cost that does
  not scale with usage is treated as if it did. `[computed under an assumption: {{assumption_id}}]`
- Allocated cost carries no per-customer information beyond its driver. The allocated share of cost in
  this section is {{allocated_share_plan_table}}, contribution margin, customer-supplied cost basis.
  Unallocated cost is excluded and shown in the disclosure block.
- **If the attribution method was D (not attributable)**, sections 3, 5 and 6 could not be produced, and
  this section is the company-level view only: provider cost in the window divided by billed units is
  {{md_cost_per_unit}}, contribution margin, customer-supplied cost basis, per {{unit_name}}. Each plan's
  break-even is then {{md_plan_break_even}}, contribution margin, customer-supplied cost basis, computed
  with that company average for every customer. That assumes every customer costs the average per unit,
  which hides exactly the heavy-user spread the per-customer view would show.
  `[computed under an assumption: {{assumption_id}}]` {{method_d_statement}}

## 5. Heavy-user tail analysis

Basis: contribution margin, customer-supplied cost basis. Accounts ranked by attributed cost per
month. Direct and allocated cost are used as attributed. Unallocated cost is outside this analysis.

| Cost decile | Accounts | Share of attributed cost | Cumulative share | Share of revenue |
|---|---|---|---|---|
| {{decile}} | {{decile_customers}} | {{decile_cost_share}}, contribution margin, customer-supplied cost basis | {{decile_cumulative}}, contribution margin, customer-supplied cost basis | {{decile_revenue_share}}, revenue-only, no cost basis applies |

- Top-customer concentration: the top {{top_n}} accounts are {{top_share}},
  contribution margin, customer-supplied cost basis, of attributed cost. `[computed from data]`
- In the costliest tenth by cost but in the middle half by revenue: {{tail_revenue_middle_codes}}.
  `[computed from data]`
- Usage per plan ({{unit_name}} per month): median {{usage_p50}}, usage-only, no cost basis applies; 90th
  percentile {{usage_p90}}, usage-only, no cost basis applies; 99th percentile {{usage_p99}}, usage-only,
  no cost basis applies; 99th as a multiple of the median {{usage_p99_multiple}}, usage-only, no cost
  basis applies. Each percentile is stated only with enough accounts (15, 20 and 100); otherwise "not
  enough accounts". `[computed from data]`
- Spikes versus sustained use: {{spike_vs_sustained}} `[judgement]`

## 6. Accounts that cost more to serve than they pay

Basis: contribution margin, customer-supplied cost basis. Accounts whose attributed cost exceeded
revenue over the window, and those negative over the last three calendar months of the window.

| Customer code | Plan | Discount | Usage pattern | Attributed cost | Revenue | Revenue less refunds and unapplied credit notes | Contribution margin, customer-supplied cost basis | Negative in every aligned period? | Negative in the last three months? | Attribution confidence | Driver of the gap | Stays negative under the alternative allocation? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| {{customer_code}} | {{plan}} | {{discount_share}}, revenue-only, no cost basis applies | {{usage_pattern}} | {{attributed_cost_row}}, contribution margin, customer-supplied cost basis | {{revenue}}, revenue-only, no cost basis applies | {{revenue_less_a3}}, revenue-only, no cost basis applies ({{a3_flag}}) | {{cm_row}}, contribution margin, customer-supplied cost basis | {{persistent}} | {{negative_recent}} | {{direct_or_allocated}} | {{driver}} | {{stays_negative}} |

- Shares of accounts, revenue and cost for these accounts: {{neg_share_accounts}},
  contribution margin, customer-supplied cost basis; {{neg_share_revenue}}, revenue-only, no cost basis applies;
  {{neg_share_cost}}, contribution margin, customer-supplied cost basis. Stated only with 15 or more
  scored accounts; the count and list are stated at any size. `[computed from data]`
- Driver is one of: price too low, usage too high, discount, cost allocation. The choice is
  `[judgement]`, with the numbers beside it `[computed from data]`.
- **Sensitivity (allocation alternative):** under {{alternative_driver_name}}, {{n_flip}} of the
  {{n_negative}} accounts change sign. Those are marked uncertain, not asserted. The movement is
  {{sensitivity_pct}}, contribution margin, customer-supplied cost basis, as a share of the total result.
  If you did not confirm an alternative rule, this line reads "not_provided: no alternative rule was
  confirmed", the alternative column is left empty, and the uncertain flag covers direct-only cost
  against direct plus allocated cost only. `[computed under an assumption: {{assumption_id}}]`
- **Direction of what is missing.** Cost in the unallocated line ({{unallocated_cost}},
  contribution margin, customer-supplied cost basis), if it could be attributed to these accounts, can only lower
  their results. So a negative finding survives complete attribution, and a healthy finding may not.
  Vendor credits we left out ({{credits_by_account}}, contribution margin, customer-supplied cost basis)
  work the other way, and are listed by account in
  the disclosure block. The unallocated line is not added to any account.

## 7. Recommended packaging structure and two alternatives

One primary structure and two alternatives, for you to decide on. Each is applied to each customer's own
history. The re-pricing table is static: it assumes customers behave as they did. It is not a forecast,
not an estimate of how customers would react, and it shows revenue only.

| Structure | Building blocks | Value metric | Why this metric tracks cost and value |
|---|---|---|---|
| Primary: {{primary_name}} | {{primary_blocks}} | {{primary_metric}} | {{primary_reason}} |
| Alternative 1: {{alt1_name}} | {{alt1_blocks}} | {{alt1_metric}} | {{alt1_reason}} |
| Alternative 2: {{alt2_name}} | {{alt2_blocks}} | {{alt2_metric}} | {{alt2_reason}} |

**Static re-pricing table** (one block per structure; per-customer revenue change only, with no totals
row and no cost columns):

| Customer code | Revenue today | Revenue under structure | Change in revenue |
|---|---|---|---|
| {{customer_code}} | {{rev_today}}, revenue-only, no cost basis applies | {{rev_new}}, revenue-only, no cost basis applies | {{rev_change}}, revenue-only, no cost basis applies |

- This is a recommendation, not a prediction. The audit is a rear-view mirror on your data. What it
  cannot tell you is how your customers react to a new price. `[judgement]` for the choice of structure;
  the table itself is `[computed under an assumption: {{assumption_id}}]`.

## 8. Predictability review

Basis: revenue-only, no cost basis applies.

| Customer code | Months | Coefficient of variation of the monthly invoice | Largest month-over-month swing | Surprise bill under pure usage pricing? | Would a commit, cap, or band reduce it? |
|---|---|---|---|---|---|
| {{customer_code}} | {{months}} | {{cv}}, revenue-only, no cost basis applies | {{max_swing}}, revenue-only, no cost basis applies | {{surprise_flag}} | {{commit_cap_band}} |

- Seat erosion (per-seat plans only): {{seat_vs_usage_statement}} `[computed from data]`
- The "surprise bill" column replays historical usage under pure usage pricing. `[computed under an
  assumption: {{assumption_id}}]`

## 9. Discount and packaging review

Basis: revenue-only, no cost basis applies.

| Customer code | Plan | List price | Invoiced price | Discount and credit | Concession as share of list | Early-logo discount still in force? |
|---|---|---|---|---|---|---|
| {{customer_code}} | {{plan}} | {{list}}, revenue-only, no cost basis applies | {{invoiced}}, revenue-only, no cost basis applies | {{discount_credit}}, revenue-only, no cost basis applies | {{concession_share}}, revenue-only, no cost basis applies | {{early_logo_flag}} |

- Plan fit: customers whose usage sits far above or below what their plan implies: {{plan_fit_codes}}.
  `[computed from data]`
- Where list price is not confirmed, the slot says "list not confirmed" and no concession is computed.

## 10. Pilot-to-ARR view

Basis: revenue-only, no cost basis applies. Hand-classified view. Customer-months are pilot,
recurring, or unclassified; unclear cases are never guessed.

| Measure | Value |
|---|---|
| Pilot revenue share | {{pilot_share}}, revenue-only, no cost basis applies |
| Ended pilots | {{pilots_ended}} |
| Converted pilots | {{pilots_converted}} |
| Conversion rate | {{pilot_conversion_rate}}, revenue-only, no cost basis applies |
| Price change at conversion | {{conversion_price_change}}, revenue-only, no cost basis applies |
| Time to conversion | {{time_to_conversion}} |
| Unclassified customer-months | {{unclassified_count}} |
| Annualised recurring fees, pilots separated | {{arr_restated}}, revenue-only, no cost basis applies |
| Annualised recurring fees, pilots included, for comparison | {{arr_reported}}, revenue-only, no cost basis applies |

- Only recurring fee lines are annualised, each converted to a monthly equivalent by the months in its
  period. Usage and one-time lines are listed separately and never multiplied by twelve.
- Every classification judgement call is listed in the method appendix. `[judgement]`
- Delivery effort overlay: {{effort_overlay_or_statement}} (if no effort data: "the human-middleware
  question cannot be answered from the data").

## 11. Variance, trust, and bundling notes

Evidence-backed where your records allow, labelled as judgement where they do not.

- **Commercial record of inconsistency** (credits, refunds, churn reasons, re-runs, any eval summary you
  shared): {{variance_trust_summary}}, revenue-only, no cost basis applies. Mark: {{finding_mark}}.
- **Bundling exposure** (each feature rated stand-alone add-on risk or workflow-owned):
  {{bundling_ratings}}. Based on the intake call, the feature list, and your own competitor notes.
  `[judgement]`
- Records that were too thin to support a finding: {{thin_records_statement}}.

## 12. What we would not change

The plans and customers that work, so the readout is not read as an accusation (runbook Day 12).

- Plans and accounts to leave as they are, with the evidence: {{keep_as_is_list}}, with the figure
  behind each carrying its label from the earlier sections. `[computed from data]` or `[judgement]`,
  marked per item.
- Why: {{keep_as_is_reason}}

## 13. Method appendix

> Author note: generated from the method log `gtm/ai-margin-audit-method-log.md`, not written freehand
> (runbook Day 11). The log in the repo holds no customer data. This appendix is built from the
> entries and then filled with this customer's values in the customer folder only.

One entry per formula, assumption, threshold, and judgement call, using the method-log fields
exactly as the runbook names them.

| Method-log field | Appendix column |
|---|---|
| ID | {{ml_id}} |
| Date and audit slug | {{ml_date_slug}} |
| Step | {{ml_step}} |
| Rule in words | {{ml_rule}} |
| Formula | {{ml_formula}} (named ranges, from [[ai-margin-audit-workbook-spec]]) |
| Inputs | {{ml_inputs}} |
| Judgement call | {{ml_judgement}} |
| Alternative considered | {{ml_alternative}} |
| Sensitivity | {{ml_sensitivity_pct}} (percentage, as a share) |
| Basis label | {{ml_basis_label}} (`declared_cost` or `revenue-only`) |

Not printed in the customer appendix: Time taken, Candidate software function, and Failure or
surprise. Those three method-log fields are internal, for engineering, and stay in the repo log.

The appendix opens with:

1. The upload declaration as received ("this file is our own cost of serving"): date {{decl_date}},
   from {{decl_role}}.
2. The key map as received (entry count only: {{keymap_entries}}).
3. Allocation rules you confirmed, one line each: pool {{pool_id}}, rule {{rule_id}}, confirmed by
   {{confirmed_role}} on {{confirmed_date}}. If none: "No allocation rule was confirmed. All shared
   cost is in the unallocated line."
4. Thresholds used: thin band {{band_thin_max}}, contribution margin, customer-supplied cost basis, of
   revenue; upper-bound line 20 percent; allocated-share caution 30 percent; minimum accounts for a
   percentage 15; for a 90th percentile 20.
5. The index of findings, each marked `[computed from data]`, `[computed under an assumption: id]`,
   or `[judgement]`.

---

## What this document does not contain (internal, remove before sending)

- No fee, price, follow-on offer, or credit terms. Any follow-on is raised only in the Day 14 close
  conversation (F16, runbook Day 14), never in this document.
- No claim of recovered revenue, change in contribution margin, or any result from a pricing decision.
  The only guarantee is on delivery, and it is in the engagement letter, not here.
- No customer name, code, or amount in the repo copy of this file.
- Pre-send checks (runbook Day 12): `Check!chk_all` reads TRUE and `readout_state` is not `checks_failed`
  (the workbook states `checks_failed` whenever any check fails, also for the refusal readout, and
  `Check!chk_failed` names the failing checks; nothing is sent in that state); the headline
  equals the spreadsheet; the reconciliation gap is zero;
  every use of the word margin matches the verbatim label and every share or percentage slot carries a
  label or a revenue-only tag; no em dashes; advisor sign-off done (synthetic or fully de-identified
  figures only if a third party reviews, and only if the NDA allows it).

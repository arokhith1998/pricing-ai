---
title: "AI pricing and margin audit: delivery template for the written readout (draft)"
created: 2026-12-01
updated: 2026-12-01
tags: [gtm, audit-first, ai-margin, delivery-template, readout, pk-97, draft]
status: draft
source: gtm/ai-margin-audit-runbook.md (Day 11, Day 12, Day 13, Day 14, method log section); gtm/ai-margin-audit-offer.md; gtm/ai-margin-audit-data-request.md; pricing/cost_basis.py (LABELS, read from the PK-97 worktree; the file is not in the main checkout); docs/agents/DECISIONS.md ADR-006, ADR-007, ADR-008; docs/reviews/2026-11-10-audit-first/FOUNDER-DECISIONS.md F1, F12, F16; docs/reviews/2026-11-10-audit-first/TASKS-proposed.md; docs/agents/project_state.json PK-99 to PK-105, PK-115; docs/design/2026-11-10-margin-health-analysis.md (sentence ids S01 to S83, section 3.1)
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
- **Label rule (ADR-006, F1, F16).** Every figure that relates revenue to cost is written
  `{{figure}}, contribution margin, customer-supplied cost basis`. That text is copied verbatim from
  `LABELS["declared_cost"]` in `pricing/cost_basis.py`. It is the only margin wording used anywhere
  in the readout. No other margin label is used, there is no net or gross figure, and the word
  never describes a revenue-only figure.
- **Cost-only figures** (cost per unit, share of cost) carry the same verbatim label, because the
  cost behind them is the customer-supplied basis. Where a slot carries the label the template
  writes it out in full.
- **Revenue-only figures** (pilot split, bill variance, discount share) are tagged
  `{{figure}}, revenue-only, no cost basis applies`. The method-log basis label for these is
  `revenue-only`.
- **Allocated and unallocated cost are separate lines everywhere.** Allocated cost is cost the customer
  confirmed a rule for, and every allocated row is labelled "allocated". Unallocated cost (cost
  that could not be attributed to a customer) is its own line, outside every customer total and every
  percentage, and is never spread across customers. No customer figure is computed on a cost total
  that includes the unallocated line.
- **Finding mark.** Every finding ends with exactly one of: `[computed from data]`,
  `[computed under an assumption: {{assumption_id}}]`, `[judgement]`.
- **Wording.** We recommend, you decide. No outcome promise, no recovery figure, no forecast, no
  "increase", no "autonomous". No em dashes: use commas, colons, periods.

---

# Readout

**Prepared for:** {{customer_slug}} · **Validated intake date (Day 0):** {{day0_date}} ·
**Readout date:** {{readout_date}} · **Window:** {{window_start}} to {{window_end}} ·
**Currency:** {{book_currency}}

## 1. Headline

> Author note: Day 11 says headline first. One sentence on the customer's numbers. Triple-check it from
> the raw files on Day 12: the slide must equal the spreadsheet.

{{headline_sentence}}

Slots that may appear in the sentence:

- Accounts that cost more to serve than they paid: {{negative_count}} of {{scored_accounts}} scored
  accounts, using cost as supplied, contribution margin, customer-supplied cost basis. `[computed from data]`
- Combined shortfall on those accounts: {{negative_shortfall}}, contribution margin,
  customer-supplied cost basis. `[computed from data]`
- If the readout state is `upper_bound`, the sentence says so: "These are upper bounds, because
  {{unallocated_share}} of cost could not be attributed to a customer." Missing cost can only
  worsen a negative finding.

## 2. Disclosure block

> Author note: Day 11 puts this before any finding. Counts only, no names or codes in this block.
> Sentence ids in brackets refer to the margin-health design doc and are for the author only.

**What we read (per file).**

| File | Rows read | Duplicates collapsed | Rows excluded, with reason | Date range |
|---|---|---|---|---|
| Invoices with line items | {{a1_rows}} | {{a1_dupes}} | {{a1_excluded_by_reason}} | {{a1_range}} |
| Subscriptions | {{a2_rows}} | {{a2_dupes}} | {{a2_excluded_by_reason}} | {{a2_range}} |
| Model-provider cost export | {{b_rows}} | {{b_dupes}} | {{b_excluded_by_reason}} | {{b_range}} |
| Cloud, storage, hosting lines | {{c_rows}} | {{c_dupes}} | {{c_excluded_by_reason}} | {{c_range}} |
| Customer list | {{d_rows}} | {{d_dupes}} | {{d_excluded_by_reason}} | {{d_range}} |

**Basis (S01).** Basis: contribution margin, customer-supplied cost basis. Cost is the lines in the
files you supplied ({{cost_categories_present}}) under your written declaration that the cost file
is your own cost of serving. It is not full cost of goods sold, and we did not verify it against
your ledger. Method: billing revenue less declared cost.

**Join through your key map.** Cost keys in your key map: {{keymap_entries}}. Matched to a billing
account: {{keys_matched}}. Unmatched: {{keys_unmatched}}. Duplicated (one key to two accounts,
refused): {{keys_duplicated}}. We did not infer or guess any match.

**Cost attribution, three separate lines (S04).**

| Line | Cost | Share of total cost | Lines |
|---|---|---|---|
| Attributed directly to a customer through your key map | {{direct_cost}}, contribution margin, customer-supplied cost basis | {{direct_share}} | {{direct_rows}} |
| Allocated by a rule you confirmed ({{allocation_rules_named}}) | {{allocated_cost}}, contribution margin, customer-supplied cost basis | {{allocated_share}} | {{allocated_rows}} |
| **Unallocated: could not be attributed to any customer** | {{unallocated_cost}}, contribution margin, customer-supplied cost basis | {{unallocated_share}} | {{unallocated_rows}} |
| Total valid cost | {{total_valid_cost}}, contribution margin, customer-supplied cost basis | 100 percent | {{total_rows}} |

- **Attribution coverage:** {{attribution_coverage}}, contribution margin, customer-supplied cost basis
  (direct plus allocated cost divided by total valid cost). `[computed from data]`
- Unallocated cost is shown above as its own line. It is not included in any customer figure in this
  readout and is not spread across customers.
- {{upper_bound_sentence}} (S06: appears only if unallocated share is above 20 percent. Text: "Cost
  that could not be attributed is {{unallocated_share}} of cost dollars, above the 20 percent line.
  Every account figure is an upper bound on its result: attributing the missing cost can only lower
  it.")
- {{allocated_caution_sentence}} (S05: appears only if allocated share is 30 percent or more. Text:
  "{{allocated_share}} of the cost behind these figures was allocated by your rule, so it shows the
  rule, not measured use by customer.")
- Shared cost with no rule you confirmed stays unallocated. We applied no rule you did not confirm
  and never allocated in proportion to revenue unless you confirmed that rule by name.

**Left out of the analysis, with counts and dollars (S80, S81).**

| Reason | Count and noun | Cost or revenue left out |
|---|---|---|
| {{exclusion_reason_text}} | {{exclusion_count}} {{exclusion_noun}} | {{exclusion_dollars}}, contribution margin, customer-supplied cost basis |

Billed accounts with no cost rows in the file: {{accounts_no_cost}} (revenue
{{accounts_no_cost_revenue}}, revenue-only, no cost basis applies). They are not scored, and an
absent cost is not read as zero.

**Items excluded for definition reasons:** {{excluded_items}} (for example one-time and setup fees,
tax, provider and payment processing fees, which are not cost of goods).

**Reconciliation.**

| Check | Result | Tolerance stated |
|---|---|---|
| Invoiced revenue by month against the totals you stated | {{recon_revenue_result}}, revenue-only, no cost basis applies | {{recon_tolerance}} |
| Provider cost by month against your provider bill | {{recon_cost_result}}, contribution margin, customer-supplied cost basis | {{recon_tolerance}} |

**Read this first.** These findings are historical and correlational, built on the cost basis you
supplied. They are not a forecast, not a recovery promise, and not a prediction of how your customers
react to a new price. We recommend; you decide.

## 3. Per-customer margin-health table

Basis: contribution margin, customer-supplied cost basis. One row per scored customer code, over
the window. Direct and allocated cost are separate columns. Unallocated cost is not in this table.

| Customer code | Plan | Months active | Revenue | Direct cost | Allocated cost | Attributed cost (direct plus allocated) | Contribution margin | Percent of revenue | Allocated share of cost | Attribution confidence | Health band | Uncertain? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| {{customer_code}} | {{plan}} | {{months_active}} | {{revenue}}, revenue-only, no cost basis applies | {{direct_cost_row}}, contribution margin, customer-supplied cost basis | {{allocated_cost_row}}, contribution margin, customer-supplied cost basis | {{attributed_cost_row}}, contribution margin, customer-supplied cost basis | {{cm_row}}, contribution margin, customer-supplied cost basis | {{cm_pct_row}}, contribution margin, customer-supplied cost basis | {{allocated_share_row}} | {{direct_or_allocated}} | {{health_band}} | {{uncertain_flag}} |

Below the table, always printed as a separate, final line and never summed into the rows above:

| Line | Cost |
|---|---|
| Unallocated cost (not attributable to any customer) | {{unallocated_cost}}, contribution margin, customer-supplied cost basis |

Book totals over scored customers: revenue {{book_revenue}} (revenue-only, no cost basis applies);
attributed cost {{book_attributed_cost}}, contribution margin, customer-supplied cost basis; pooled
result {{book_cm}}, contribution margin, customer-supplied cost basis; pooled percent of revenue
{{book_cm_pct}}, contribution margin, customer-supplied cost basis (stated only with 15 or more scored
accounts; otherwise the totals only, with the reason).

- Health band thresholds: {{band_thresholds}}. They are a judgement call, set with you, and listed in
  the method appendix. `[judgement]`
- "Uncertain" marks a customer whose result changes sign between direct-only cost and direct plus
  allocated cost. We mark it uncertain and do not assert it. `[computed under an assumption: {{assumption_id}}]`
- Attribution confidence is `direct` when all of the customer's attributed cost came through your
  key map, and `allocated` when any of it came from a rule.
- Table finding: {{margin_health_findings}} `[computed from data]`

## 4. Plan-level cost floor

Basis: contribution margin, customer-supplied cost basis. For each plan, the usage level at which the
plan price stops covering cost. This is an arithmetic result on the declared cost basis, not a
recommended price.

| Plan | Customers scored | Cost per {{unit_name}} at the median | Cost per {{unit_name}} at the 90th percentile | Break-even usage per month | Customers already past break-even |
|---|---|---|---|---|---|
| {{plan}} | {{n_scored}} | {{cpu_p50}}, contribution margin, customer-supplied cost basis | {{cpu_p90}}, contribution margin, customer-supplied cost basis | {{break_even_usage}}, contribution margin, customer-supplied cost basis | {{n_past_break_even}} |

- Break-even assumes cost is proportional to usage at each customer's own cost per unit. Cost that does
  not scale with usage is treated as if it did. `[computed under an assumption: {{assumption_id}}]`
- Allocated cost carries no per-customer information beyond its driver. The allocated share of cost
  in this table is {{allocated_share_plan_table}}. Unallocated cost is excluded and shown in the
  disclosure block.
- If the cost attribution method was D (not attributable): this table is the plan-level and company
  level view only, and section 3 and sections 5 and 6 could not be produced. Say so here:
  {{method_d_statement}}.

## 5. Heavy-user tail analysis

Basis: contribution margin, customer-supplied cost basis. Customers ranked by attributed cost per
month. Direct and allocated cost are used as attributed. Unallocated cost is outside this analysis.

| Cost decile | Customers | Share of attributed cost | Cumulative share | Share of revenue |
|---|---|---|---|---|
| {{decile}} | {{decile_customers}} | {{decile_cost_share}}, contribution margin, customer-supplied cost basis | {{decile_cumulative}}, contribution margin, customer-supplied cost basis | {{decile_revenue_share}}, revenue-only, no cost basis applies |

- Top-customer concentration: the top {{top_n}} customers are {{top_share}} of attributed cost,
  contribution margin, customer-supplied cost basis. `[computed from data]`
- In the cost tail but the revenue middle: {{tail_not_top_revenue_codes}}. `[computed from data]`
- Usage per plan ({{unit_name}} per month): median {{usage_p50}}, 90th percentile {{usage_p90}},
  99th percentile {{usage_p99}}, 99th as a multiple of the median {{usage_p99_multiple}}.
  `[computed from data]`
- Spikes versus sustained use: {{spike_vs_sustained}} `[judgement]`

## 6. Accounts that cost more to serve than they pay

Basis: contribution margin, customer-supplied cost basis. Customers whose attributed cost exceeded
revenue over the window, and those negative in the most recent three months. (The runbook and offer
call this the negative-margin account list. This template names it by what it shows, so the word
margin is used only inside the verbatim label.)

| Customer code | Plan | Discount | Usage pattern | Attributed cost | Revenue | Contribution margin | Persistent (every aligned period)? | Attribution confidence | Driver of the gap | Stays negative under the alternative allocation? |
|---|---|---|---|---|---|---|---|---|---|---|
| {{customer_code}} | {{plan}} | {{discount_share}}, revenue-only, no cost basis applies | {{usage_pattern}} | {{attributed_cost_row}}, contribution margin, customer-supplied cost basis | {{revenue}}, revenue-only, no cost basis applies | {{cm_row}}, contribution margin, customer-supplied cost basis | {{persistent}} | {{direct_or_allocated}} | {{driver}} | {{stays_negative}} |

- Driver is one of: price too low, usage too high, discount, cost allocation. The choice is
  `[judgement]`, with the numbers beside it `[computed from data]`.
- **Sensitivity (allocation alternative):** under {{alternative_driver_name}}, {{n_flip}} of the
  {{n_negative}} accounts change sign. Those are marked uncertain, not asserted. The percentage
  movement is {{sensitivity_pct}}. `[computed under an assumption: {{assumption_id}}]`
- Because missing cost can only lower an account's result, a negative finding survives complete
  attribution. A healthy finding may not. Unallocated cost this applies to: {{unallocated_cost}},
  contribution margin, customer-supplied cost basis, shown as its own line and not added to any account.

## 7. Recommended packaging structure and two alternatives

Basis: contribution margin, customer-supplied cost basis. One primary structure and two alternatives,
for you to decide on. Each is applied to each customer's own history. The re-pricing table is static:
it assumes customers behave as they did. It is not a forecast and not an estimate of how customers
would react.

| Structure | Building blocks | Value metric | Why this metric tracks cost and value |
|---|---|---|---|
| Primary: {{primary_name}} | {{primary_blocks}} | {{primary_metric}} | {{primary_reason}} |
| Alternative 1: {{alt1_name}} | {{alt1_blocks}} | {{alt1_metric}} | {{alt1_reason}} |
| Alternative 2: {{alt2_name}} | {{alt2_blocks}} | {{alt2_metric}} | {{alt2_reason}} |

**Static re-pricing table** (one block per structure):

| Customer code | Revenue today | Revenue under structure | Change in revenue | Attributed cost (unchanged) | Contribution margin today | Contribution margin under structure | Change |
|---|---|---|---|---|---|---|---|
| {{customer_code}} | {{rev_today}}, revenue-only, no cost basis applies | {{rev_new}}, revenue-only, no cost basis applies | {{rev_change}}, revenue-only, no cost basis applies | {{cost_row}}, contribution margin, customer-supplied cost basis | {{cm_today}}, contribution margin, customer-supplied cost basis | {{cm_new}}, contribution margin, customer-supplied cost basis | {{cm_change}}, contribution margin, customer-supplied cost basis |

- Unallocated cost ({{unallocated_cost}}, contribution margin, customer-supplied cost basis) is the same
  under every structure and is shown on its own line below each table. It is not spread across customers.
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
| Conversion rate | {{pilot_conversion_rate}} |
| Price change at conversion | {{conversion_price_change}}, revenue-only, no cost basis applies |
| Time to conversion | {{time_to_conversion}} |
| Unclassified customer-months | {{unclassified_count}} |
| Annualised recurring revenue, pilots separated | {{arr_restated}}, revenue-only, no cost basis applies |
| Reported recurring revenue, annualised, for comparison | {{arr_reported}}, revenue-only, no cost basis applies |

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

## 12. Method appendix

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
4. Thresholds used: health bands {{band_thresholds}}; upper-bound line 20 percent; allocated-share
   caution 30 percent; minimum accounts for a percentage 15; for a 90th percentile 20.
5. The index of findings, each marked `[computed from data]`, `[computed under an assumption: id]`,
   or `[judgement]`.

---

## What this document does not contain (internal, remove before sending)

- No fee, price, follow-on offer, or credit terms. The $2,500 a month follow-on exists only in the
  Day 14 close conversation (F16). It never appears in the readout.
- No claim of recovered revenue, change in contribution margin, or any result from a pricing decision.
  The only guarantee is on delivery, and it is in the engagement letter, not here.
- No customer name, code, or amount in the repo copy of this file.
- Pre-send checks (runbook Day 12): the headline equals the spreadsheet; every use of the word margin
  matches the verbatim label; no em dashes; advisor sign-off done (synthetic or fully de-identified
  figures only if a third party reviews, and only if the NDA allows it).

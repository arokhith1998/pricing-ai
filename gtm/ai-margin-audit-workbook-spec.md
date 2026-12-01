---
title: "AI pricing and margin audit: workbook spec for the hand-delivered 14-day audit (draft)"
created: 2026-12-01
updated: 2026-12-01
tags: [gtm, audit-first, ai-margin, workbook-spec, method-log, pk-97, draft]
status: draft
source: gtm/ai-margin-audit-runbook.md (whole file; method log fields at "What to capture for the product"); gtm/ai-margin-audit-offer.md; gtm/ai-margin-audit-data-request.md; pricing/cost_basis.py (LABELS, label_for, refuse_margin_for_proxy; read from the PK-97 worktree, not in the main checkout); pricing/schema.py (COST_PERIOD_FIELDS, CostCategory, CostAttribution, COST_KEY_MAP_COLUMNS; read from the PK-99 worktree, not in the main checkout); pricing/billing.py (CONTRACT_PERIOD field names and _whole_months, read from the PK-99 worktree); docs/agents/DECISIONS.md ADR-006, ADR-007, ADR-008; docs/reviews/2026-11-10-audit-first/FOUNDER-DECISIONS.md F1, F4, F11, F12, F16 and the PK-99 lead decisions; docs/reviews/2026-11-10-audit-first/TASKS-proposed.md; docs/agents/project_state.json PK-99 to PK-105, PK-115; docs/design/2026-11-10-margin-health-analysis.md
---

# AI pricing and margin audit: workbook spec

Draft. The workbook is built by hand in a spreadsheet for each audit, one workbook per customer, in
`C:\pricekeel-customer-data\<customer-slug>\`. This spec contains no customer data and no example
results. Companion: [[ai-margin-audit-delivery-template]] (each figure slot there is produced by a
formula here). Every formula below is also the spec for a later function in
`pricing/margin_health.py`, which does not exist yet.

**Status of function names.** Names marked "design doc" come from
`docs/design/2026-11-10-margin-health-analysis.md` metric ids. Names marked "proposed here" appear in
no source and are for the PK-102 owner to accept or change. Every name is **planned**; none is
implemented. The board gives the module as `pricing/margin_health.py` (PK-102); the design doc places
the same code in `pricing/margin.py`. This spec follows the board (see open questions).

## 1. Rules the workbook enforces

1. **Basis and label (ADR-006, ADR-007, F1, F16).** A cost export is `declared_cost` only through the
   upload declaration. Every revenue-less-cost figure is labelled with the verbatim text from
   `LABELS["declared_cost"]` in `pricing/cost_basis.py`: "contribution margin, customer-supplied cost
   basis". No other margin label. No margin on revenue-only figures. If the declaration is absent the
   workbook computes no revenue-less-cost figure at all (it refuses, as `refuse_margin_for_proxy`
   does in code), rather than computing and caveating.
2. **Allocated and unallocated are separate (F12, ADR-007).** Three cost classes, never merged:
   `direct`, `allocated`, `not_attributable` (the unallocated line). Unallocated cost is excluded from
   every customer total and every customer percentage, is shown as its own line in every table, and is
   never spread. No allocation rule exists unless the customer confirmed one for that pool. Never
   allocate in proportion to invoiced revenue by default.
3. **No LLM touches customer rows** (runbook ground rule 2). Formulas here use generic names only.
4. **Blank is not zero.** A blank cost or revenue cell is counted and reported, never read as 0.
5. **One currency per row; no conversion.** A period whose billing currency differs from its cost
   currency is excluded and counted.
6. **No em dashes** in anything the customer reads.

## 2. Inputs

All inputs are exports the customer supplied after the F11 gate (counsel-signed amendment PK-96,
entity formed, insurance bound, engagement letter). Customers appear only as codes the customer
assigns. No names, emails, keys, prompts or outputs.

| Input | Source file (data request) | Workbook sheet | Notes |
|---|---|---|---|
| Revenue by customer code and billing period | A1 invoices with line items, A2 subscriptions | `Inputs_Revenue` | Field names follow `CONTRACT_PERIOD_FIELDS` in billing: `period_start`, `period_end`, `currency`, `list_amount`, `invoiced_amount`, `discount_amount`, `credit_amount`, `usage_units`, `usage_amount`, `committed_amount` |
| Cost lines | B (provider), C1 (cloud, storage, hosting) | `Inputs_Cost` | Field names follow `COST_PERIOD_FIELDS`: `cost_vendor`, `cost_category`, `cost_line`, `customer_key`, `customer_key_type`, `cost_start`, `cost_end`, `cost_currency`, `cost_amount` |
| **Upload declaration** | Required declarations item 1 | `Declaration` | Written statement "this file is our own cost of serving", once per cost file, with date and the role of the person who made it |
| **Customer-declared key map** | Required declarations item 2 | `KeyMap` | Cost key to billing account code, as declared. Never inferred or fuzzy matched |
| Allocation rules, if any | Confirmed at intake per cost pool | `AllocRules` | Empty by default |
| Customer list | D | `Inputs_Customers` | Plan, start, end, contract type, pilot flag, special terms |
| Thresholds | Agreed with the customer | `Params` | Policy starting points, not estimates |
| Provider bill totals and stated revenue totals | Data request B3 and Day 1 | `Inputs_Recon` | For reconciliation only |

**ADR-007 rule, stated for the workbook.** The cost export earns `cost_basis = declared_cost` only
through the explicit upload declaration, made once per upload by the customer, that the file is its
own cost of serving. A `cost_basis` cell in the file is never trusted: the basis is set from
`decl_received`. Without the declaration the cost loads as a cost proxy, and the margin-bearing
sheets show "no result: cost basis not declared". A value of `erp_verified` is never entered by hand
on an upload. Cost rows reach a billing account only through `KeyMap`. A key absent from `KeyMap` is
`not_attributable` and goes to the unallocated line. One key mapped to two accounts is rejected as an
allocation, not an attribution. Several keys may map to one account. The `attribution` column is
derived by formula, never read from the file.

## 3. Sheet map

| Sheet | Purpose | Runbook day |
|---|---|---|
| `Dictionary` | Each column, its meaning as stated by the customer | Day 1 |
| `Inputs_Revenue`, `Inputs_Cost`, `Inputs_Customers`, `Inputs_Recon` | Raw exports, values only, never edited | Day 0 to 3 |
| `Declaration`, `KeyMap`, `AllocRules`, `Params` | Declared and agreed inputs | Day 0, intake |
| `Calc_Cost` | One row per cost line with hygiene flag, assigned account, assigned period, attribution class | Day 3 |
| `Calc_CustMonth` | One row per customer code per aligned billing period | Day 2, 4 |
| `Calc_Customer` | One row per customer code over the window | Day 4 to 6 |
| `Calc_Book` | Single named cells: totals, shares, readout state | Day 1, 3, 4 |
| `Calc_Plan` | One row per plan: cost per unit, break-even | Day 6 |
| `Out_*` | Tables pasted into the readout (one per template section) | Day 11 |
| `Check` | Independent second-method totals and the headline cross-check | Day 4, 12 |

## 4. Named ranges

Convention: lower snake case, prefix by sheet family. Every range is a single column on the sheet
shown (rows 2 to N, sized to the data), or a single cell where marked `cell`. Types: `text`, `date`
(calendar date, inclusive for end dates), `money` (numeric, in the row's currency, source precision,
cents on output), `count`, `ratio` (0 to 1 unless stated), `enum`, `flag` (TRUE or FALSE).

### 4.1 Revenue inputs (`Inputs_Revenue`)

| Named range | Column | Type | Unit |
|---|---|---|---|
| `rev_customer_code` | A | text | customer code assigned by the customer (billing account code) |
| `rev_period_start` | B | date | first day of billed period |
| `rev_period_end` | C | date | last day of billed period, inclusive |
| `rev_currency` | D | text | ISO 4217 |
| `rev_list_amount` | E | money | row currency, tax excluded, blank if list not confirmed |
| `rev_invoiced_amount` | F | money | row currency, tax excluded, after discounts and credits |
| `rev_discount_amount` | G | money | row currency, positive |
| `rev_credit_amount` | H | money | row currency, positive; for display, not subtracted again |
| `rev_usage_units` | I | count | the customer's metered unit; blank for licensed-only |
| `rev_usage_amount` | J | money | row currency, part of invoiced amount that is metered |
| `rev_committed_amount` | K | money | row currency, blank if none |
| `rev_plan` | L | text | plan or price name |
| `rev_line_type` | M | enum | `recurring`, `usage`, `one_time`, `setup` |
| `rev_pilot_flag` | N | enum | `pilot`, `recurring`, `unclassified` (hand classification, Day 9) |

### 4.2 Cost inputs (`Inputs_Cost`) and declared inputs

| Named range | Sheet, column | Type | Unit |
|---|---|---|---|
| `cost_vendor` | `Inputs_Cost` A | text | display only |
| `cost_category` | B | enum | `inference`, `compute`, `storage`, `other`, blank means uncategorized |
| `cost_line` | C | text | model, line item, or product code |
| `cost_key` | D | text | opaque key as exported (api key id, project, workspace, tag); blank means shared cost |
| `cost_key_type` | E | enum | `source_record_id`, `api_key_id`, `project_id`, `workspace_id`, `customer_tag` |
| `cost_start` | F | date | first day covered |
| `cost_end` | G | date | last day covered, inclusive |
| `cost_currency` | H | text | ISO 4217, never converted |
| `cost_amount_raw` | I | text | as exported, kept as text so blanks and bad cells stay visible |
| `decl_received` | `Declaration` B2 (`cell`) | flag | TRUE only when the written declaration is on file |
| `decl_date` | `Declaration` B3 (`cell`) | date | date of declaration |
| `decl_role` | `Declaration` B4 (`cell`) | text | role of the person who declared (no name) |
| `map_key_type` | `KeyMap` A | enum | same enum as `cost_key_type` |
| `map_key` | `KeyMap` B | text | cost key as declared |
| `map_account_code` | `KeyMap` C | text | billing account code, matches `rev_customer_code` |
| `alloc_pool_id` | `AllocRules` A | text | pool name |
| `alloc_pool_category` | `AllocRules` B | enum | category filter, blank means any |
| `alloc_pool_vendor` | `AllocRules` C | text | vendor filter, blank means any |
| `alloc_pool_line` | `AllocRules` D | text | cost line filter, blank means any |
| `alloc_rule_id` | `AllocRules` E | enum | `proportional_to_usage_units`, `proportional_to_invoiced_amount` (never a default; only if confirmed by id) |
| `alloc_confirmed` | `AllocRules` F | flag | TRUE only if the customer confirmed this rule for this pool |
| `alloc_confirmed_role` | `AllocRules` G | text | role, no name |
| `alloc_confirmed_on` | `AllocRules` H | date | date |

### 4.3 Parameters (`Params`, all `cell`)

| Named range | Default | Type | Unit | Meaning |
|---|---|---|---|---|
| `p_unalloc_cap` | 0.20 | ratio | share of valid cost | above this the readout is an upper bound (F12) |
| `p_alloc_caution` | 0.30 | ratio | share of valid cost | at or above this the allocated-share caution prints |
| `p_min_accounts` | 15 | count | accounts | minimum for any book percentage |
| `p_min_accounts_p90` | 20 | count | accounts | minimum for a 90th percentile |
| `p_breakeven_min_periods` | 3 | count | aligned periods | minimum per account for break-even |
| `p_band_neg_max` | 0 | ratio | result as share of revenue | at or below: band "negative" |
| `p_band_thin_max` | 0.30 | ratio | same | at or below (and above negative): band "thin"; above: "healthy". Judgement, set with the customer |
| `p_recon_tolerance` | set at Day 1 | ratio | share of total | stated tolerance for reconciliation |

### 4.4 Cost calculation (`Calc_Cost`, one row per `Inputs_Cost` row)

| Named range | Column | Type | Unit |
|---|---|---|---|
| `cc_amount` | A | money | row currency; numeric value of `cost_amount_raw`, blank if not a number |
| `cc_flag` | B | enum | `ok`, `cost_missing_date`, `cost_blank_amount`, `cost_unparseable_amount`, `cost_negative_amount`, `cost_duplicate_collapsed`, `cost_conflict`, `cost_straddles_periods`, `cost_outside_billing_periods` |
| `cc_valid` | C | flag | TRUE if `cc_flag` is `ok` |
| `cc_account_code` | D | text | account from `KeyMap`, or the key itself when `cost_key_type` is `source_record_id`; blank if none |
| `cc_attribution` | E | enum | `direct`, `allocated`, `not_attributable` |
| `cc_period_start` | F | date | start of the billing period that contains the whole cost range, 0 if none |
| `cc_direct_amount` | G | money | row currency; `cc_amount` where attribution is `direct`, else 0 |
| `cc_alloc_pool` | H | text | pool id the row belongs to if a confirmed rule matches, else blank |
| `cc_unalloc_amount` | I | money | row currency; `cc_amount` where attribution is `not_attributable`, else 0 |

### 4.5 Customer-month calculation (`Calc_CustMonth`, one row per customer code per billing period)

| Named range | Column | Type | Unit |
|---|---|---|---|
| `cm_customer_code` | A | text | customer code |
| `cm_period_start` | B | date | period start |
| `cm_period_end` | C | date | period end, inclusive |
| `cm_currency` | D | text | billing currency |
| `cm_whole_months` | E | count | months in the period |
| `cm_is_whole` | F | flag | period is a whole number of calendar months |
| `cm_aligned` | G | flag | period passes every alignment condition (see F-01) |
| `cm_revenue` | H | money | billing currency, recurring and usage lines only |
| `cm_one_time` | I | money | billing currency, one-time and setup lines, shown separately |
| `cm_direct_cost` | J | money | billing currency |
| `cm_alloc_cost` | K | money | billing currency |
| `cm_attributed_cost` | L | money | billing currency, direct plus allocated only |
| `cm_result` | M | money | billing currency, revenue less attributed cost |
| `cm_result_pct` | N | ratio | result as a share of revenue; text `zero_revenue` when revenue is 0 |
| `cm_alloc_share` | O | ratio | allocated cost as a share of attributed cost |
| `cm_usage_units` | P | count | metered units in the period |
| `cm_plan` | Q | text | plan |

### 4.6 Customer calculation (`Calc_Customer`, one row per customer code)

| Named range | Column | Type | Unit |
|---|---|---|---|
| `cu_code` | A | text | customer code |
| `cu_months` | B | count | aligned months active |
| `cu_revenue` | C | money | book currency, sum over aligned periods |
| `cu_direct_cost` | D | money | book currency |
| `cu_alloc_cost` | E | money | book currency |
| `cu_attributed_cost` | F | money | book currency |
| `cu_result` | G | money | book currency |
| `cu_result_pct` | H | ratio | result over revenue |
| `cu_confidence` | I | enum | `direct` (allocated cost is 0), `allocated` (allocated cost above 0) |
| `cu_band` | J | enum | `negative`, `thin`, `healthy`, `not_scored` |
| `cu_result_direct_only` | K | money | revenue less direct cost only (sensitivity) |
| `cu_uncertain` | L | flag | sign of `cu_result` differs from sign of `cu_result_direct_only`, or from the alternative-driver result |
| `cu_cost_rank` | M | count | rank by attributed cost per month, 1 is highest |
| `cu_revenue_rank` | N | count | rank by revenue per month, 1 is highest |
| `cu_decile` | O | count | cost decile 1 to 10 (1 is the costliest tenth) |
| `cu_neg` | P | flag | attributed cost exceeds revenue over the window |
| `cu_neg_periods` | Q | count | aligned periods with attributed cost above revenue |
| `cu_persistent` | R | flag | at least 3 aligned periods and all negative |
| `cu_neg_recent3` | S | flag | negative over the most recent 3 aligned months |
| `cu_units_per_month` | T | count | metered units per month |
| `cu_cost_per_unit` | U | money | book currency per metered unit |
| `cu_result_alt` | V | money | result under the alternative allocation driver |

### 4.7 Book cells (`Calc_Book`, all `cell`)

| Named range | Type | Unit |
|---|---|---|
| `book_currency` | text | ISO 4217, billing currency with the most aligned periods |
| `book_valid_cost` | money | book currency, sum of valid cost lines in the book currency |
| `book_direct_cost` | money | book currency |
| `book_alloc_cost` | money | book currency |
| `book_unalloc_cost` | money | book currency, the unallocated line |
| `book_unalloc_share` | ratio | unallocated over valid cost |
| `book_alloc_share` | ratio | allocated over valid cost |
| `book_attr_coverage` | ratio | (direct plus allocated) over valid cost |
| `book_revenue` | money | book currency, over scored customers |
| `book_attributed_cost` | money | book currency, over scored customers |
| `book_result` | money | book currency |
| `book_result_pct` | ratio | pooled, sum of results over sum of revenue |
| `book_scored` | count | scored customers |
| `readout_state` | enum | `cost_basis_not_declared`, `upper_bound`, `ready` |
| `cost_cov_start` | date | earliest `cost_start` over valid rows |
| `cost_cov_end` | date | latest `cost_end` over valid rows |

### 4.8 Plan calculation (`Calc_Plan`, one row per plan)

| Named range | Type | Unit |
|---|---|---|
| `pl_name` | text | plan |
| `pl_cpu_p50` | money | book currency per metered unit, nearest-rank median of `cu_cost_per_unit` |
| `pl_cpu_p90` | money | same, nearest-rank 90th percentile |
| `pl_fixed_per_month` | money | book currency per month, fixed revenue |
| `pl_price_per_unit` | money | book currency per unit |
| `pl_breakeven_usage` | count | units per month |
| `pl_past_breakeven` | count | customers with headroom below 1 |

## 5. Formulas

Each entry gives the formula over named ranges, the runbook step, the method-log fields it is logged
under, and the planned function. Formulas are element-wise over the named columns (filled down or
dynamic array). "Logged under" lists the method-log fields from the runbook table: ID is assigned at
the audit (ML-001 onward); Step, Rule in words, Formula, Inputs, Judgement call, Alternative
considered, Sensitivity, Basis label, Time taken, Candidate software function, Failure or surprise.
Every entry is logged under at least Step, Rule in words, Formula, Inputs, Basis label and Candidate
software function. Entries with a judgement call are also logged under Judgement call and Alternative
considered. The Basis label for every revenue-less-cost entry is `declared_cost`.

Planned function names assume the signature style of `pricing/billing.py`: pure, no I/O, Decimal to
the cent, return `{method, status, reasons, values}`.

### F-01 Aligned period (Day 2, Day 3)

```
cm_whole_months = DATEDIF(cm_period_start, cm_period_end + 1, "m")
cm_is_whole     = (EDATE(cm_period_start, cm_whole_months) - 1 = cm_period_end)
cm_aligned      = cm_is_whole
                  * (cm_period_start >= cost_cov_start) * (cm_period_end <= cost_cov_end)
                  * (cm_currency = book_currency)
                  * (COUNTIFS(cc_account_code, cm_customer_code, cc_period_start, cm_period_start,
                              cc_attribution, "<>not_attributable", cc_valid, TRUE) > 0)
```

- Logged under: Step (Day 2 and Day 3, alignment), Formula, Inputs, Judgement call (whole-month rule,
  containment-only cost assignment), Alternative considered (pro-rating by days, rejected: it moves
  the exact answer), Basis label `declared_cost`.
- Planned function: `align_periods` (proposed here, planned, PK-102; the design doc section 3.1
  defines the conditions and reason codes, and reuses `billing._whole_months`).
- Periods failing a condition are counted by reason (`period_not_whole_months`,
  `period_outside_cost_coverage`, `period_currency_mismatch`, `period_no_cost_rows`) and shown in the
  disclosure block. They are never rounded in.

### F-02 Cost hygiene (Day 3)

```
cc_amount = IF(ISNUMBER(VALUE(cost_amount_raw)), VALUE(cost_amount_raw), "")
cc_flag   = IF(OR(cost_start = "", cost_end = "", cost_end < cost_start), "cost_missing_date",
            IF(cost_amount_raw = "", "cost_blank_amount",
            IF(cc_amount = "", "cost_unparseable_amount",
            IF(cc_amount < 0, "cost_negative_amount",
            IF(COUNTIFS(cost_vendor, cost_vendor, cost_category, cost_category, cost_line, cost_line,
                        cost_key, cost_key, cost_start, cost_start, cost_end, cost_end,
                        cost_currency, cost_currency, cc_amount, cc_amount) > 1, "cost_duplicate_collapsed",
            IF(COUNTIFS(cost_vendor, cost_vendor, cost_category, cost_category, cost_line, cost_line,
                        cost_key, cost_key, cost_start, cost_start, cost_end, cost_end,
                        cost_currency, cost_currency) > 1, "cost_conflict", "ok"))))))
cc_valid  = (cc_flag = "ok")
```

- Duplicate rows keep the first occurrence as `ok` and flag the rest (hand step: sort, then flag
  repeats). A conflict excludes both rows.
- Logged under: Step (Day 3, clean cost), Formula, Inputs, Judgement call (negative cost such as a
  vendor credit is left out until the customer confirms credits are in scope), Alternative considered
  (netting credits, rejected for v1), Basis label `declared_cost`, Failure or surprise.
- Planned function: `clean_cost_rows` (proposed here, planned, PK-102; PK-101 owns the loader side).

### F-03 Attribution through the declared key map (Day 1, Day 3)

```
cc_account_code = IF(NOT(decl_received), "",
                  IF(cost_key = "", "",
                  IF(cost_key_type = "source_record_id", cost_key,
                     IFERROR(INDEX(map_account_code,
                            MATCH(1, (map_key_type = cost_key_type) * (map_key = cost_key), 0)), ""))))
key_dupe_check  = COUNTIFS(map_key_type, map_key_type, map_key, map_key) > 1   (any TRUE: refuse the map)
cc_attribution  = IF(cc_account_code <> "", "direct",
                  IF(cc_alloc_pool <> "", "allocated", "not_attributable"))
cc_direct_amount = IF(AND(cc_valid, cc_attribution = "direct"), cc_amount, 0)
cc_unalloc_amount = IF(AND(cc_valid, cc_attribution = "not_attributable"), cc_amount, 0)
```

- A key that maps to two accounts is refused (that is an allocation). A blank key is shared cost and
  is `not_attributable` unless a confirmed pool rule covers it. A key whose account has no billing
  rows is `not_attributable`. Nothing is dropped and nothing is spread.
- If `decl_received` is FALSE the whole cost sheet is a cost proxy: no revenue-less-cost output is
  produced anywhere (ADR-007).
- Logged under: Step (Day 1 join test and Day 3 attribution), Formula, Inputs, Judgement call (what
  counts as a covered key, set by the customer's own map, not by us), Alternative considered (fuzzy
  matching by name, rejected: ADR-007), Basis label `declared_cost`, Candidate software function.
- Planned function: `attribute_cost` (proposed here, planned, PK-102). PK-101 (`pricing/ingest.py`,
  `cost_export`) loads the file, the declaration and the map.

### F-04 Allocation by a confirmed rule (Day 3)

Applies only to rows with `cc_attribution` = `allocated`, which requires a matching `AllocRules` row
with `alloc_confirmed` TRUE. Otherwise the row stays `not_attributable`.

```
pool_total(pool, period)   = SUMIFS(cc_amount, cc_alloc_pool, pool, cc_period_start, period,
                                    cc_valid, TRUE)
driver(account, period)    = IF(alloc_rule_id = "proportional_to_usage_units", cm_usage_units,
                                cm_revenue)
share(account)             = ROUND(pool_total * driver(account) / SUM(driver over pool accounts), 2)
cm_alloc_cost              = SUMIFS(share, ...)  over pools, per customer code and period
```

- Remaining cents (the pool total minus the sum of rounded shares) are given one at a time to the
  largest fractional remainders, ties broken by customer code ascending, so allocated cents sum to
  the pool exactly. This is a hand step and is logged.
- A pool whose driver sums to zero or is missing for the period stays `not_attributable` for that
  period (reason `allocation_driver_missing`). An account with a blank driver gets no share and is
  counted.
- Every allocated row is labelled "allocated". The allocation is an assumption and is logged as such.
- `proportional_to_invoiced_amount` is never a default and gives every account the same result on that
  pool by construction. It is permitted only when the customer confirms it by id, and the readout says
  so.
- Logged under: Step (Day 3, method C), Formula, Inputs (driver column), Judgement call (the rule for
  each pool, confirmed by the customer, F12), Alternative considered (another driver or no rule),
  Sensitivity (see F-10), Basis label `declared_cost`, Candidate software function.
- Planned function: `allocate_pool` (proposed here, planned, PK-102; design doc section 2.4).

### F-05 Attributed cost per customer-month (Day 4)

```
cm_direct_cost     = SUMIFS(cc_direct_amount, cc_account_code, cm_customer_code,
                            cc_period_start, cm_period_start)
cm_alloc_cost      = (from F-04)
cm_attributed_cost = cm_direct_cost + cm_alloc_cost
```

Unallocated cost never enters `cm_attributed_cost`. It is summed once, at book level, in F-07.

- Logged under: Step (Day 4), Formula, Inputs, Basis label `declared_cost`, Candidate software function.
- Planned function: `account_result` (design doc, M1; planned, PK-102), the cost side.

### F-06 Revenue and contribution per customer-month (Day 2, Day 4)

```
cm_revenue  = SUMIFS(rev_invoiced_amount, rev_customer_code, cm_customer_code,
                     rev_period_start, cm_period_start,
                     rev_line_type, "<>one_time", rev_line_type, "<>setup")
cm_one_time = SUMIFS(rev_invoiced_amount, rev_customer_code, cm_customer_code,
                     rev_period_start, cm_period_start, rev_line_type, "one_time")
              + SUMIFS(rev_invoiced_amount, ..., rev_line_type, "setup")
cm_result     = IF(decl_received * cm_aligned, cm_revenue - cm_attributed_cost, "no result")
cm_result_pct = IF(cm_revenue > 0, ROUND(cm_result / cm_revenue, 4), "zero_revenue")
cm_alloc_share = IF(cm_attributed_cost = 0, "", cm_alloc_cost / cm_attributed_cost)
```

`rev_invoiced_amount` is already after discounts and credits, so `rev_credit_amount` is displayed but
not subtracted again. A zero-revenue period with cost above zero is kept: the dollar result is minus
the cost and the percentage reads `zero_revenue`, never infinite and never 0.

- Logged under: Step (Day 2 clean revenue, Day 4 analysis 1), Formula, Inputs, Judgement call
  (one-time and setup lines kept out of recurring revenue; proration and annual prepayment treatment),
  Alternative considered (using invoiced amount as is), Basis label `declared_cost` for `cm_result`
  and `cm_result_pct`, `revenue-only` for `cm_revenue` and `cm_one_time`, Candidate software function.
- Planned function: `account_result` (design doc, M1; planned, PK-102). Output labelled with
  `cost_basis.label_for("declared_cost", figure)`; the function calls `refuse_margin_for_proxy` first.

### F-07 Book disclosure: the three cost lines, coverage, readout state (Day 1, Day 3)

```
book_valid_cost    = SUMIFS(cc_amount, cc_valid, TRUE, cost_currency, book_currency)
book_direct_cost   = SUMIFS(cc_amount, cc_valid, TRUE, cc_attribution, "direct",
                            cost_currency, book_currency)
book_alloc_cost    = SUMIFS(cc_amount, cc_valid, TRUE, cc_attribution, "allocated",
                            cost_currency, book_currency)
book_unalloc_cost  = SUMIFS(cc_unalloc_amount, cost_currency, book_currency)
book_unalloc_share = IF(book_valid_cost = 0, "", book_unalloc_cost / book_valid_cost)
book_alloc_share   = IF(book_valid_cost = 0, "", book_alloc_cost / book_valid_cost)
book_attr_coverage = IF(book_valid_cost = 0, "", (book_direct_cost + book_alloc_cost) / book_valid_cost)
check              = book_direct_cost + book_alloc_cost + book_unalloc_cost = book_valid_cost   (must be TRUE)
readout_state      = IF(NOT(decl_received), "cost_basis_not_declared",
                     IF(book_unalloc_share > p_unalloc_cap, "upper_bound", "ready"))
```

Above the cap the readout is marked an upper bound; it is not blocked (F12). Negative findings are
stated in full, because missing cost can only worsen them. The three lines print separately in the
readout disclosure block.

- Logged under: Step (Day 1 coverage, Day 3 attribution coverage), Formula, Inputs, Judgement call
  (the 20 percent cap is a policy starting point, F12), Basis label `declared_cost`, Candidate
  software function.
- Planned function: `cost_attribution_summary` (proposed here, planned, PK-102; design doc sentences
  S04 to S07). The design doc sets `UNATTRIBUTED_SHARE_CAP` 0.20 and `ALLOCATED_SHARE_CAUTION` 0.30.

### F-08 Customer rollup and health band (Day 4)

```
cu_revenue         = SUMIFS(cm_revenue, cm_customer_code, cu_code, cm_aligned, TRUE)
cu_attributed_cost = SUMIFS(cm_attributed_cost, cm_customer_code, cu_code, cm_aligned, TRUE)
cu_direct_cost     = SUMIFS(cm_direct_cost, cm_customer_code, cu_code, cm_aligned, TRUE)
cu_alloc_cost      = SUMIFS(cm_alloc_cost, cm_customer_code, cu_code, cm_aligned, TRUE)
cu_result          = cu_revenue - cu_attributed_cost
cu_result_pct      = IF(cu_revenue > 0, ROUND(cu_result / cu_revenue, 4), "zero_revenue")
cu_confidence      = IF(cu_alloc_cost > 0, "allocated", "direct")
cu_band            = IF(cu_months = 0, "not_scored",
                     IF(cu_result_pct = "zero_revenue", "negative",
                     IF(cu_result_pct <= p_band_neg_max, "negative",
                     IF(cu_result_pct <= p_band_thin_max, "thin", "healthy"))))
book_result_pct    = IF(book_scored >= p_min_accounts,
                        SUM(cu_result) / SUM(cu_revenue), "totals only")
```

Book percentage is pooled (sum of results over sum of revenue), not a mean of ratios. Unallocated cost
is excluded from every term above.

- Logged under: Step (Day 4, margin-health table), Formula, Inputs, Judgement call (band thresholds,
  set with the customer), Alternative considered (other thresholds), Sensitivity, Basis label
  `declared_cost`, Candidate software function.
- Planned function: `account_result` (design doc, M1; planned, PK-102) for result and percent;
  `health_band` (proposed here, planned, PK-102) for the band. The runbook's band thresholds are a
  logged judgement call, not an engine constant.

### F-09 Independent second method for every total (Day 4, Day 12)

```
Check:  SUMPRODUCT(cm_revenue * cm_aligned)       = SUMIFS(rev_invoiced_amount, ...)  restricted to aligned periods
        SUMPRODUCT(cm_attributed_cost * cm_aligned) = book_direct_cost + book_alloc_cost  restricted to aligned periods
        headline figure = recomputed from Inputs_* by a PivotTable, not from Calc_* (Day 12, two ways)
        revenue by month against Inputs_Recon stated totals within p_recon_tolerance
        provider cost by month against Inputs_Recon provider bill within p_recon_tolerance
```

- Logged under: Step (Day 4 double-check, Day 12 triple-check), Rule in words, Formula, Inputs, Basis
  label `declared_cost` for the cost checks and `revenue-only` for the revenue checks, Failure or surprise.
- Planned function: `reconcile_totals` (proposed here, planned, PK-102; also the target of the
  PK-103 known-answer test). The independent oracle itself stays in the workbook and tests.

### F-10 Sensitivity: direct-only versus with allocation, and the alternative driver (Day 6)

```
cu_result_direct_only = cu_revenue - cu_direct_cost
cu_result_alt         = cu_revenue - cu_direct_cost - SUMIFS(alt_alloc_cost, alt_code, cu_code)
cu_uncertain          = (SIGN(cu_result) <> SIGN(cu_result_direct_only))
                        + (SIGN(cu_result) <> SIGN(cu_result_alt)) > 0
sens_pct              = ABS(SUM(cu_result_alt) - SUM(cu_result)) / ABS(SUM(cu_result))
```

`alt_alloc_cost` is the same pool allocated under the alternative driver the customer confirmed (F-04
run a second time on a second, clearly named confirmation). With no confirmed alternative the
sensitivity covers direct-only versus with-allocation only and says so. Accounts that flip sign are
marked uncertain, not asserted. Sensitivity is logged as a percentage, never as values.

- Logged under: Step (Day 6, sensitivity), Formula, Inputs, Judgement call (which alternative driver),
  Alternative considered, Sensitivity (the percentage), Basis label `declared_cost`, Candidate software
  function.
- Planned function: `mark_uncertain` (proposed here, planned, PK-102; the PK-102 acceptance text says
  "accounts whose sign flips between direct and allocated attribution are marked uncertain").

### F-11 Heavy-user tail (Day 5)

```
cu_cost_rank = RANK.EQ(cu_attributed_cost / cu_months, cu_attributed_cost / cu_months, 0)
cu_decile    = MIN(10, CEILING(10 * cu_cost_rank / book_scored, 1))
decile_cost_share(d)    = SUMIFS(cu_attributed_cost, cu_decile, d) / SUM(cu_attributed_cost)
decile_revenue_share(d) = SUMIFS(cu_revenue, cu_decile, d) / SUM(cu_revenue)
cumulative_cost_share(d)= SUM of decile_cost_share for deciles 1 to d
top_n_share             = SUMIFS(cu_attributed_cost, cu_cost_rank, "<=" & n) / SUM(cu_attributed_cost)
tail_not_top_revenue    = (cu_cost_rank <= book_scored * 0.1) * (cu_revenue_rank > book_scored * 0.5)
usage_pXX               = nearest rank: INDEX(SORT(cu_units_per_month), ROUNDUP(q/100 * COUNT(cu_units_per_month), 0))
usage_p99_multiple      = usage_p99 / usage_p50
```

Shares are over attributed cost only (direct plus allocated). The unallocated line is outside the
denominator and printed beside the table.

- Logged under: Step (Day 5), Formula, Inputs, Judgement call (decile boundaries on small books,
  tie handling), Basis label `declared_cost` for cost shares, `revenue-only` for revenue shares,
  Candidate software function.
- Planned function: `cost_tail` (proposed here, planned, PK-102; the PK-102 acceptance text requires
  "share of cost by decile ... beside revenue rank"). Usage percentiles at p50 and p90: `usage_cohorts`
  (design doc, M2; planned, PK-102). The 99th percentile and its multiple of the median are not in any
  planned function: hand step only, candidate.

### F-12 Cost per unit and plan cost floor (Day 5, Day 6)

```
cu_cost_per_unit = IF(SUMIFS(cm_usage_units, cm_customer_code, cu_code, cm_aligned, TRUE) > 0,
                      cu_attributed_cost / SUMIFS(cm_usage_units, cm_customer_code, cu_code, cm_aligned, TRUE),
                      "zero_usage_units")
pl_cpu_p50 = nearest-rank median of cu_cost_per_unit where the customer's plan is pl_name
pl_cpu_p90 = nearest-rank 90th percentile, same filter

Per customer, over aligned periods that carry units, metered amount and cost:
  p  = SUM(rev_usage_amount) / SUM(rev_usage_units)           price per unit
  c  = cu_attributed_cost / SUM(cm_usage_units)               observed cost per unit
  Fm = (SUM(cu_revenue) - SUM(rev_usage_amount)) / months     fixed revenue per month
  um = SUM(cm_usage_units) / months                           usage per month
  result at usage u, per month = Fm + (p - c) * u
  pl_breakeven_usage = IF(AND(c > p, Fm > 0), Fm / (c - p), "no break-even")   units per month
  headroom           = pl_breakeven_usage / um                  below 1 means already past break-even
```

Cost is assumed proportional to units at the customer's own cost per unit. Cost that does not scale
with usage is treated as if it did. This is an arithmetic result on the declared basis, not a
recommended price. Plans with fewer than `p_breakeven_min_periods` aligned periods per customer are
not scored.

- Logged under: Step (Day 5 and Day 6, cost floor), Formula, Inputs, Judgement call (the proportional
  cost assumption), Alternative considered (fixed plus variable cost split), Sensitivity, Basis label
  `declared_cost`, Candidate software function.
- Planned function: `cost_per_unit` (design doc, M5) and `break_even_usage` (design doc, M3); both
  planned, PK-102.

### F-13 Accounts that cost more to serve than they pay (Day 6)

```
cu_neg        = (cu_attributed_cost > cu_revenue)
cu_neg_periods = COUNTIFS(cm_customer_code, cu_code, cm_aligned, TRUE, cm_attributed_cost, ">" & cm_revenue)
cu_persistent = AND(cu_months >= 3, cu_neg_periods = cu_months)
cu_neg_recent3 = (SUM of cm_result over the 3 latest aligned periods < 0)
neg_count     = COUNTIF(cu_neg, TRUE)
neg_shortfall = SUMPRODUCT(cu_neg * (cu_attributed_cost - cu_revenue))
neg_share_of_accounts = neg_count / book_scored        (only if book_scored >= p_min_accounts)
neg_share_of_revenue  = SUMPRODUCT(cu_neg * cu_revenue) / SUM(cu_revenue)
neg_share_of_cost     = SUMPRODUCT(cu_neg * cu_attributed_cost) / SUM(cu_attributed_cost)
```

The count, the list and the shortfall are stated for any number of scored accounts, with the scored
count beside them. The three shares need `p_min_accounts` scored accounts. A zero-revenue customer
with positive cost is negative and is flagged. The unallocated line is not added to any account.

- Logged under: Step (Day 6), Formula, Inputs, Judgement call (driver of the gap per account),
  Sensitivity (from F-10), Basis label `declared_cost`, Candidate software function.
- Planned function: `negative_accounts` (design doc, M4; planned, PK-102).

### F-14 Storage share of cost (Day 3)

```
storage_share(t) = SUMIFS(cc_amount, cc_valid, TRUE, cost_category, "storage", cost_start_month, t)
                   / SUMIFS(cc_amount, cc_valid, TRUE, cost_start_month, t)
shift            = pooled(last 3 complete months) - pooled(first 3 complete months)
```

Computed on all valid cost, including the unallocated line, because it needs no attribution. It is a
cost mix. A file with no storage lines yields "Excludes storage cost: not in the file", never 0 percent.
Uncategorized cost above 10 percent of cost suppresses the figure.

- Logged under: Step (Day 3, cloud and storage lines), Formula, Inputs, Basis label `declared_cost`,
  Candidate software function.
- Planned function: `storage_share` (design doc, M7; planned, PK-102).

### F-15 Discounts, predictability, pilot split, re-pricing (Days 8 to 10)

These are revenue-only unless stated. None of them is in the PK-102 acceptance text or any other board
task. They are hand-only today. They are logged so the first audits decide whether to build them.

```
concession_share      = IF(rev_list_amount > 0, (rev_list_amount - rev_invoiced_amount) / rev_list_amount, "list not confirmed")
bill_cv(customer)     = STDEV.S(monthly invoiced amounts) / AVERAGE(monthly invoiced amounts)
max_mom_swing         = MAX(ABS(month_t / month_t-1 - 1))
pilot_share           = SUMIFS(rev_invoiced_amount, rev_pilot_flag, "pilot") / SUM(rev_invoiced_amount)
conversion_rate       = converted_pilots / ended_pilots
arr_restated          = 12 * (SUMIFS(rev_invoiced_amount, rev_pilot_flag, "recurring", latest month)) 
reprice_revenue(s)    = structure s applied to cm_usage_units and plan: platform fee + MAX(0, units - allowance) * overage rate, subject to commit, cap or band
reprice_result(s)     = reprice_revenue(s) - cu_attributed_cost       (declared_cost; the unallocated line is unchanged and separate)
```

- Logged under: Step (Day 8, Day 9, Day 10), Formula, Inputs, Judgement call (pilot classification,
  structure design, value metric), Alternative considered, Basis label `revenue-only` except
  `reprice_result`, which is `declared_cost`, Candidate software function.
- Planned function: none on the board. The re-pricing table is a static replay of history, never a
  forecast. Candidate names, proposed here and not planned on any task: `price_concession`,
  `bill_predictability`, `pilot_conversion`, `static_reprice`. Do not mark these "planned, PK-102".

### F-16 Before and after at re-measure (60 to 90 days after the readout)

```
cm_moved(customer) = "moved from " & cu_result_baseline & " to " & cu_result_remeasure
```

Same key map, same method, same thresholds, same constant input unit prices (or the customer confirms
a constant-price comparison). Reported only as "moved from X to Y" on the customer's own numbers. It is
a measurement, not a claim of cause. It is refused if the cost basis differs between the two runs, if
fewer than three whole months exist in either window, or if input unit prices changed without
confirmation.

- Logged under: Step (re-measure), Formula, Inputs, Judgement call, Basis label `declared_cost`,
  Candidate software function, Failure or surprise.
- Planned function: PK-115, in `pricing/margin_compare.py`; the board gives no function name (planned,
  PK-115, name not yet specified).

## 6. Coverage table: readout section to formula

| Template section | Formulas |
|---|---|
| 1 Headline | F-13, F-07, F-09 (triple check) |
| 2 Disclosure block | F-01, F-02, F-03, F-07, F-09 |
| 3 Per-customer margin-health table | F-05, F-06, F-08, F-10 |
| 4 Plan-level cost floor | F-12 |
| 5 Heavy-user tail | F-11 |
| 6 Accounts that cost more to serve than they pay | F-13, F-10 |
| 7 Recommended packaging structure and alternatives | F-15 (re-pricing) |
| 8 Predictability review | F-15 |
| 9 Discount and packaging review | F-15 |
| 10 Pilot-to-ARR view | F-15 |
| 11 Variance, trust, and bundling notes | judgement; no formula |
| 12 Method appendix | generated from the method log; F-01 to F-16 entries |

## 7. Pre-send checks (Day 12)

- Headline equals the spreadsheet, computed two ways from `Inputs_*`.
- `book_direct_cost + book_alloc_cost + book_unalloc_cost = book_valid_cost`.
- Unallocated cost appears as its own line in every table that shows cost, and in no customer total.
- Every revenue-less-cost figure carries the verbatim label; no other margin wording exists in any cell,
  heading, or note.
- No cell contains a customer name, email, key, or free text from the customer's systems beyond the codes.
- No em dashes in any text the customer reads.

## Open questions for the founder

1. **Runbook Day 11 does not name a section list.** It says: headline first, then the disclosure block
   before any finding, then "Deliverables list from the offer: items 1 to 9 plus the appendix". The
   template therefore has twelve sections: headline, disclosure block, the offer's items 1 to 9 in the
   offer's order, and the method appendix. If you read Day 11 differently, tell me which sections to
   add or merge. The offer's items 10 to 12 (the readout meeting, the PDF, the deletion certification)
   are delivery acts and have no section.
2. **"What we would not change" and the caveats.** Runbook Day 12 and Day 13 want both in the readout so
   it does not read as an accusation. Day 11 names neither as a section. I put the caveats in the
   disclosure block ("Read this first") and left "what we would not change" out. Do you want it as a
   section or as a line in the readout meeting only?
3. **Attribution vocabulary.** The runbook says per-customer confidence is "direct, rolled up,
   allocated" and lists methods A to D (A direct, B app-side rollup, C allocated, D not attributable).
   ADR-007 and the PK-99 lead decision (2026-11-10) say the vocabulary is `direct`, `allocated`,
   `not_attributable`, and that "rolled_up" is superseded. I followed the ADR. A method B file joined
   through the key map is `direct` here. Confirm that, and that the runbook should be updated.
4. **Cost category enum.** The PK-99 task text says "inference, hosting, storage, other". The lead
   decision says `inference`, `compute`, `storage`, `other` ("hosting" folds into compute). I used the
   lead decision.
5. **Join target.** ADR-007 and the code join a cost key to a billing account (`source_record_id`, one
   subscription). The runbook and data request join to a customer code. Where one customer has more
   than one subscription, an account is not a customer. The workbook joins to `rev_customer_code` and
   assumes one code per customer across files. Do you want the key map to carry the customer code, as
   the data request says, or the subscription id, as ADR-007 says?
6. **Whole-month alignment versus the runbook's revenue recognition.** Runbook Day 2 recognises annual
   prepayments and prorated starts by month. The design doc (section 3.1) excludes any period that is
   not a whole number of calendar months and does not prorate. The workbook follows the design doc, so
   a hand-recognised month the engine would leave out is counted and disclosed, not scored. If you want
   the audit to prorate by hand, the workbook and the engine will disagree and the method log must say
   so. Which do you want?
7. **Revenue definition.** The runbook (Day 2) subtracts credit notes into a separate column.
   `invoiced_amount` in billing is already after credits. I did not subtract credits a second time, and
   I kept one-time and setup lines out of the revenue used for the result, which the engine design does
   not do (it takes `invoiced_amount` as is). Confirm both choices.
8. **Label on cost-only and revenue-only figures.** ADR-006 gives one label for `declared_cost`. A
   cost-only figure (share of cost, cost per unit) is not a revenue-less-cost result, yet I carried the
   verbatim label on it because the basis is the declared one and the design doc does the same. A
   revenue-only figure has no ADR-006 label that applies, so I tagged it "revenue-only, no cost basis
   applies", which is the runbook's method-log basis label but not text from `cost_basis.py`. Confirm
   both, or give the wording.
9. **Section 6 title.** The runbook and offer call it the "negative-margin account list". F1, F16 and
   ADR-006 allow the word margin only inside the verbatim label, so the template titles it "Accounts
   that cost more to serve than they pay". The offer's wording is left unchanged here (not in scope).
10. **Module and function names.** The board (PK-102) owns `pricing/margin_health.py`. The design doc's
    build plan (MH-4 to MH-6) puts the same functions in `pricing/margin.py`. I used the board's name.
    Only the metric ids (`account_result`, `usage_cohorts`, `break_even_usage`, `negative_accounts`,
    `cost_per_unit`, `storage_share`) appear in a source; the others in this spec are proposed here and
    PK-102's owner should accept or change them. PK-115 names a file, not a function.
11. **Negative cost lines.** The design doc leaves vendor credits (negative cost) out until a person
    confirms credits are in scope. The workbook does the same. Say if credits should net against cost.
12. **Files not on main.** `pricing/cost_basis.py`, `pricing/schema.py` (PK-99 grain) and
    `pricing/billing.py` were not in the main checkout when I looked. I read them from the PK-97 and
    PK-99 worktrees. If main differs from those copies, the verbatim label and the field names here
    need rechecking before the template is used.
13. **Time budget.** The runbook estimates 25 to 35 hours per audit; the offer's internal notes (F4,
    CFO review) say 50 to 72. Not resolved here, since it does not change the workbook.

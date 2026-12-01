---
title: "AI pricing and margin audit: workbook spec for the hand-delivered 14-day audit (draft)"
created: 2026-12-01
updated: 2026-12-01
tags: [gtm, audit-first, ai-margin, workbook-spec, method-log, pk-97, draft]
status: draft
source: gtm/ai-margin-audit-runbook.md (whole file; method log fields at "What to capture for the product"); gtm/ai-margin-audit-offer.md; gtm/ai-margin-audit-data-request.md; pricing/cost_basis.py (LABELS, label_for, refuse_margin_for_proxy); pricing/schema.py (COST_PERIOD_FIELDS, CONTRACT_PERIOD_FIELDS, CostCategory, CostAttribution, COST_KEY_MAP_COLUMNS); pricing/billing.py (_whole_months, _clamp, _clean_periods, _invalid_money, WIN_RATE_REASON); docs/agents/DECISIONS.md ADR-006, ADR-007, ADR-008; docs/reviews/2026-11-10-audit-first/FOUNDER-DECISIONS.md F1, F4, F11, F12, F16 and the PK-99 lead decisions; docs/reviews/2026-11-10-audit-first/TASKS-proposed.md; docs/agents/project_state.json PK-99 to PK-105, PK-115; docs/design/2026-11-10-margin-health-analysis.md (sections 2.3, 2.4, 3.1, 4.3 to 4.9, 5.2); founder rulings R1 to R5 on the PR 102 review (2026-12-01)
---

# AI pricing and margin audit: workbook spec

Draft. The workbook is built by hand in a spreadsheet for each audit, one workbook per customer, in
`C:\pricekeel-customer-data\<customer-slug>\`. This spec contains no customer data and no example
results. Companion: [[ai-margin-audit-delivery-template]] (each figure slot there is produced by a
formula here). Every formula below is also the spec for a later function in
`pricing/margin_health.py`, which does not exist yet.

**Status of function names.** "design doc" means the name is a metric id in
`docs/design/2026-11-10-margin-health-analysis.md`. "proposed here" means the name appears in no source
and the PK-102 owner should accept or change it. Every name is **planned**; none is implemented. The
board gives the module as `pricing/margin_health.py` (PK-102); the design doc places the same code in
`pricing/margin.py`. This spec follows the board.

## 1. Rules the workbook enforces

1. **Basis and label (ADR-006, ADR-007, F1, F16).** A cost export is `declared_cost` only through the
   upload declaration. Every revenue-less-cost figure carries the verbatim text of
   `LABELS["declared_cost"]` in `pricing/cost_basis.py`: "contribution margin, customer-supplied cost
   basis". No other margin label. No margin on revenue-only figures. If the declaration is absent the
   workbook computes no revenue-less-cost figure (it refuses, as `refuse_margin_for_proxy` does in code)
   rather than computing and caveating.
2. **Allocated and unallocated are separate.** Three cost classes, never merged: `direct`, `allocated`,
   `not_attributable` (the unallocated line). Unallocated cost is excluded from every account total and
   every account percentage, is its own line in every table, and is never spread. No allocation rule
   exists unless the customer confirmed one for that pool. Never allocate in proportion to invoiced
   revenue by default.
3. **Every valid cost dollar lands in exactly one place:** a scored account-period (direct or allocated),
   the unallocated line, or a counted exclusion with a reason. F-08 reconciles this and can fail.
4. **Blank is not zero.** A blank cost or revenue cell is counted and reported, never read as 0.
5. **One currency per row; no conversion.** Everything is summed in the book currency. Rows in another
   currency are listed by currency and excluded from every sum.
6. **Whole calendar months only (R5).** The workbook follows `pricing/billing.py` and the design doc
   section 3.1: a billing period is scored only if it is a whole number of calendar months by
   `billing._whole_months` (F-01). No proration, no rounding a period to a month, no day-based scaling.
7. **No LLM touches customer rows** (runbook ground rule 2).
8. **No em dashes** in anything the customer reads.

## 2. Inputs

All inputs are exports the customer supplied after the F11 gate (counsel-signed amendment PK-96, entity
formed, insurance bound, engagement letter). Customers appear only as codes the customer assigns. No
names, emails, keys, prompts or outputs.

**Join target (R4, ADR-007).** The billing grain (`CONTRACT_PERIOD_FIELDS` in `pricing/schema.py`)
carries `source_record_id`, one billing account (one subscription), and no end-customer identifier. In
this audit the customer assigns the code that stands in for `source_record_id` in the billing exports.
Cost joins to that account only through the customer-declared key map (cost key to
`source_record_id`). If a customer code is wanted for presentation (for example one customer with
several accounts), it comes from a separate explicit table, `Inputs_AccountMap` (F-00). All
calculation is by account.

| Input | Source file (data request) | Workbook sheet | Notes |
|---|---|---|---|
| Revenue lines | A1 invoices with line items, A2 subscriptions | `Inputs_Revenue` | One row per invoice line. Field names follow `CONTRACT_PERIOD_FIELDS`: `source_record_id`, `period_start`, `period_end`, `currency`, `list_amount`, `invoiced_amount`, `discount_amount`, `credit_amount`, `usage_units`, `usage_amount`, `committed_amount` |
| Credit notes and refunds | A3 | `Inputs_Credits` | Display and reconciliation only. A period with a negative invoiced amount is excluded as `invalid_money_value` (F-06) |
| Cost lines | B (provider), C1 (cloud, storage, hosting) | `Inputs_Cost` | Field names follow `COST_PERIOD_FIELDS`: `cost_vendor`, `cost_category`, `cost_line`, `customer_key`, `customer_key_type`, `cost_start`, `cost_end`, `cost_currency`, `cost_amount` |
| **Upload declaration** | Required declarations item 1 | `Declaration` | Written statement "this file is our own cost of serving", once per cost file |
| **Customer-declared key map** | Required declarations item 2 | `KeyMap` | Columns `customer_key_type`, `customer_key`, `source_record_id` (`COST_KEY_MAP_COLUMNS`). Never inferred or fuzzy matched |
| Allocation rules, if any | Confirmed at intake per cost pool | `AllocRules` | Empty by default |
| Customer driver, method C | B3 item 3: the customer's own monthly count of tasks, documents, minutes or requests per account | `Inputs_Driver` | Used only by a confirmed `proportional_to_customer_driver` rule |
| Account to customer code, presentation only | Customer | `Inputs_AccountMap` | Separate explicit step, never used to join cost |
| Customer list | D | `Inputs_Customers` | Plan, start, end, contract type, special terms |
| Thresholds | Agreed with the customer | `Params` | Policy starting points, not estimates |
| Provider bill totals and stated revenue totals | Data request B3 and Day 1 | `Inputs_Recon` | Reconciliation only |

**ADR-007 rule, stated for the workbook.** The cost export earns `cost_basis = declared_cost` only
through the explicit upload declaration, made once per upload by the customer, that the file is its own
cost of serving. A `cost_basis` cell in the file is never trusted: the basis is set from
`decl_received`. Without the declaration the cost is a cost proxy, and every revenue-less-cost sheet
shows "no result: cost basis not declared". `erp_verified` is never entered on an upload. Cost rows
reach a billing account only through `KeyMap` (or a `customer_key_type` of `source_record_id` whose key
is a billing account). A key absent from `KeyMap` is `not_attributable` and goes to the unallocated
line. One key mapped to two accounts is refused as an allocation, not an attribution. Several keys may
map to one account. The `attribution` column is derived by formula, never read from the file.

## 3. Sheet map

| Sheet | Purpose | Runbook day |
|---|---|---|
| `Dictionary` | Each column and its meaning as stated by the customer | Day 1 |
| `Inputs_*`, `Declaration`, `KeyMap`, `AllocRules`, `Params` | Raw and declared inputs, values only, never edited | Day 0 to 3 |
| `Calc_Currency` | Book currency from billing rows only | Day 1 |
| `Calc_Cost` | One row per cost line: hygiene, account, attribution, period, class | Day 3 |
| `Calc_Period` | One row per account per billing period (unique account, start, end) | Day 2, 4 |
| `Calc_Alloc` | One row per confirmed pool per billing period: exact-cent allocation | Day 3 |
| `Calc_Account` | One row per account over the window | Day 4 to 6 |
| `Calc_Plan` | One row per plan, plus method D company-level cells | Day 6 |
| `Calc_Book` | Single named cells: totals, shares, reconciliation, readout state | Day 1, 3, 4 |
| `Out_*` | Tables pasted into the readout (one per template section) | Day 11 |
| `Check` | Independent second-method totals and the headline cross-check | Day 4, 12 |

Dependency order (no circular reference): `Calc_Cost` hygiene columns, then `book_currency` and cost
coverage, then `Calc_Period` pre-conditions, then `Calc_Alloc` and `Calc_Cost` attribution and class,
then `Calc_Period` alignment and cost, then `Calc_Account`, `Calc_Plan`, `Calc_Book`, `Check`.

## 4. Named ranges

Convention: lower snake case, prefix by sheet family. Every range is one column (rows 2 to N, sized to
the data) or one cell where marked `cell`. Types: `text`, `date` (calendar date, end dates inclusive),
`money` (numeric, row currency, source precision, cents on output), `count`, `ratio`, `enum`, `flag`.
Money and count cells that cannot be computed hold 0 in the numeric column and are flagged in a paired
flag column, so SUMIFS and SUMPRODUCT never meet text.

### 4.1 Revenue inputs (`Inputs_Revenue`, line level)

| Named range | Col | Type | Unit |
|---|---|---|---|
| `rev_account_id` | A | text | `source_record_id`, billing account code the customer assigns |
| `rev_period_start` | B | date | first day of billed period |
| `rev_period_end` | C | date | last day of billed period, inclusive |
| `rev_currency` | D | text | ISO 4217, upper case |
| `rev_list_amount` | E | money | row currency, tax excluded, blank if list not confirmed |
| `rev_invoiced_amount` | F | money | row currency, tax excluded, after discounts and credits |
| `rev_discount_amount` | G | money | row currency, positive |
| `rev_credit_amount` | H | money | row currency, positive; display only, not subtracted again |
| `rev_usage_units` | I | count | the customer's metered unit; blank for licensed-only |
| `rev_usage_amount` | J | money | row currency, part of invoiced amount that is metered |
| `rev_committed_amount` | K | money | row currency, blank if none |
| `rev_plan` | L | text | plan or price name |
| `rev_line_type` | M | enum | `recurring`, `usage`, `one_time`, `setup` |

Other inputs: `crn_account_id`, `crn_date`, `crn_amount` (money, positive), `crn_reason`
(`Inputs_Credits`); `am_account_id`, `am_customer_code` (`Inputs_AccountMap`); `drv_account_id`,
`drv_month` (date, first of month), `drv_amount` (count, the customer's own unit), `drv_unit` (text, cell)
(`Inputs_Driver`).

### 4.2 Cost inputs, declaration, key map, allocation rules

| Named range | Sheet, col | Type | Unit |
|---|---|---|---|
| `cost_vendor` | `Inputs_Cost` A | text | display and de-duplication |
| `cost_category` | B | enum | `inference`, `compute`, `storage`, `other`; blank is uncategorized |
| `cost_line` | C | text | model, line item or product code |
| `customer_key` | D | text | opaque key as exported; blank means shared cost |
| `customer_key_type` | E | enum | `source_record_id`, `api_key_id`, `project_id`, `workspace_id`, `customer_tag` |
| `cost_start` | F | date | first day covered |
| `cost_end` | G | date | last day covered, inclusive |
| `cost_currency` | H | text | ISO 4217, never converted |
| `cost_amount` | I | text | as exported (kept as text so blanks and bad cells stay visible) |
| `decl_received` | `Declaration` B2, `cell` | flag | TRUE only when the written declaration is on file |
| `decl_date`, `decl_role` | B3, B4, `cell` | date, text | date; role of the person (no name) |
| `map_customer_key_type` | `KeyMap` A | enum | same enum as `customer_key_type` |
| `map_customer_key` | B | text | cost key as declared |
| `map_source_record_id` | C | text | billing account, matches `rev_account_id` |
| `alloc_pool_id` | `AllocRules` A | text | pool name |
| `alloc_pool_category`, `alloc_pool_vendor`, `alloc_pool_line` | B, C, D | enum, text, text | filters; blank means any |
| `alloc_rule_id` | E | enum | `proportional_to_usage_units`, `proportional_to_customer_driver`, `proportional_to_invoiced_amount` (never a default, only if confirmed by id) |
| `alloc_confirmed` | F | flag | TRUE only if the customer confirmed this rule for this pool |
| `alloc_confirmed_role`, `alloc_confirmed_on` | G, H | text, date | role, date |
| `alloc_alt_rule_id`, `alloc_alt_confirmed` | I, J | enum, flag | alternative rule for the sensitivity run (F-11); blank if none confirmed |

### 4.3 Parameters (`Params`, all `cell`)

| Named range | Default | Type | Meaning |
|---|---|---|---|
| `p_unalloc_cap` | 0.20 | ratio | unallocated share of valid cost above which the readout is an upper bound (F12) |
| `p_alloc_caution` | 0.30 | ratio | allocated share at or above which the caution prints |
| `p_min_accounts` | 15 | count | accounts needed for any book percentage and any median |
| `p_min_accounts_p90` | 20 | count | accounts needed for a 90th percentile |
| `p_breakeven_min_periods` | 3 | count | aligned periods per account for break-even |
| `p_band_thin_max` | 0.30 | ratio | result as a share of revenue at or below which a non-negative account is "thin". Judgement, set with the customer |
| `p_recon_tolerance` | set at Day 1 | ratio | reconciliation tolerance for stated totals |

### 4.4 Currency and book cells

| Named range | Sheet | Type | Meaning |
|---|---|---|---|
| `cur_code`, `cur_count` | `Calc_Currency` | text, count | each currency in billing and its count of billing-ok periods |
| `book_currency` | `Calc_Book`, cell | text | currency with the most billing-ok periods, from billing rows only; `currency_tie` on a tie |
| `cost_cov_start`, `cost_cov_end` | cell | date | earliest `cost_start` and latest `cost_end` over hygiene-ok rows |
| `win_end`, `recent_start` | cell | date | latest `bp_end` over aligned periods; first day of the third calendar month ending at `win_end` |
| `book_valid_cost` | cell | money | hygiene-ok cost in the book currency |
| `book_placed_direct`, `book_placed_alloc` | cell | money | cost placed in account-periods, measured on `Calc_Period` and `Calc_Alloc` (not on `Calc_Cost`) |
| `book_unalloc_cost`, `book_excluded_cost` | cell | money | unallocated line; counted exclusions after hygiene |
| `book_recon_gap`, `book_recon_ok` | cell | money, flag | F-08 |
| `book_unalloc_share`, `book_alloc_share`, `book_attr_coverage` | cell | ratio | shares of valid cost |
| `book_scored` | cell | count | accounts with at least one aligned period |
| `book_revenue`, `book_attributed_cost`, `book_result`, `book_result_pct` | cell | money, ratio | over scored accounts; pooled percentage |
| `readout_state` | cell | enum | `cost_basis_not_declared`, `upper_bound`, `ready` |
| `md_provider_cost`, `md_units`, `md_cpu` | cell | money, count, money | method D company-level cells (F-13) |

### 4.5 Cost calculation (`Calc_Cost`, one row per `Inputs_Cost` row)

| Named range | Type | Meaning |
|---|---|---|
| `cost_row_id` | count | 1 to N, file order |
| `cc_parses`, `cc_amount` | flag, money | amount parses as a plain number; numeric value, 0 if not |
| `cc_cur`, `cc_month` | text, date | upper-cased currency; first day of the month of `cost_start` |
| `cc_one_month` | flag | `cost_start` and `cost_end` fall in the same calendar month |
| `cc_idkey`, `cc_rowkey` | text | identity key; identity key plus amount |
| `cc_hy_flag`, `cc_hy_ok` | enum, flag | hygiene result (F-02) |
| `cc_account` | text | billing account reached, blank if none (F-04) |
| `cc_pool` | text | confirmed pool the row belongs to, blank if none (F-05) |
| `cc_attribution` | enum | `direct`, `allocated`, `not_attributable` |
| `cc_period_start`, `cc_period_key` | date, text | start of the billing period containing the whole cost range; `account|start` key |
| `cc_flag` | enum | final flag (F-06) |
| `cc_class` | enum | `hygiene_excluded`, `excluded`, `unallocated`, `in_customer_period` |
| `map_valid` | flag | key map row usable (`KeyMap` helper) |

### 4.6 Period calculation (`Calc_Period`, one row per unique account, start, end)

| Named range | Type | Meaning |
|---|---|---|
| `bp_account`, `bp_start`, `bp_end` | text, date, date | unique period list from `Inputs_Revenue` |
| `bp_key`, `bp_month` | text, date | `account|start`; first day of the month of `bp_start` |
| `bp_currency` | text | currency of the period |
| `bp_nxt`, `bp_n`, `bp_eom_s`, `bp_eom_n`, `bp_whole` | date, count, count, count, flag | whole-month helpers (F-01); `bp_n` is months in the period |
| `bp_lines`, `bp_inv_blank` | count, flag | revenue lines in the period; any blank invoiced amount |
| `bp_invoiced`, `bp_discount`, `bp_credit`, `bp_list`, `bp_min_line` | money | sums over lines; lowest single invoiced line |
| `bp_list_present` | flag | list amount on every line |
| `bp_revenue`, `bp_one_time`, `bp_recurring_fee` | money | recurring plus usage lines; one-time plus setup; `recurring` lines only |
| `bp_units`, `bp_usage_amount` | count, money | metered units; metered amount |
| `bp_units_present`, `bp_usage_present` | flag | at least one line carries the field |
| `bp_plan` | text | plan name |
| `bp_pilot` | enum | hand classification, Day 9: `pilot`, `recurring`, `unclassified` |
| `bp_cdrv` | count | customer's own driver for the account in `bp_month` |
| `bp_overlap_n`, `bp_invalid`, `bp_billing_ok` | count, flag, flag | overlapping periods of the account; invalid money; billing-only checks pass |
| `bp_pre_flag`, `bp_pre_ok` | enum, flag | conditions 1 to 4 and 6 (cost-row count not yet used) |
| `bp_has_cost`, `bp_flag`, `bp_aligned` | flag, enum, flag | at least one attributed cost row; final reason; scored |
| `bp_direct_cost`, `bp_alloc_cost`, `bp_alloc_cost_alt`, `bp_attributed_cost` | money | direct; allocated; allocated under the alternative rule; direct plus allocated |
| `bp_result`, `bp_result_num`, `bp_result_pct`, `bp_alloc_share` | money, money, ratio, ratio | result (text when not aligned); numeric 0 if not aligned; percent; allocated share |

### 4.7 Allocation calculation (`Calc_Alloc`, one row per confirmed pool per `Calc_Period` row)

`al_pool`, `al_bp_key`, `al_account`, `al_month`, `al_currency`, `al_rule`, `al_driver` (count, rule's
driver for the account-period), `al_driver_used` (`al_driver` if the period is `bp_pre_ok` and the driver
is above 0, else 0), `al_driver_sum`, `al_pool_total` (money), `al_raw_cents`, `al_floor_cents`,
`al_rem`, `al_left_cents`, `al_rank`, `al_amount` (money). The alternative run has the same columns with
suffix `_alt`, built only when `alloc_alt_confirmed` is TRUE.

### 4.8 Account calculation (`Calc_Account`, one row per account)

| Named range | Type | Meaning |
|---|---|---|
| `ac_id`, `ac_customer_code` | text | account; presentation code from `Inputs_AccountMap` or the account if none |
| `ac_plan`, `ac_last_start` | text, date | plan of the latest aligned period; its start |
| `ac_periods`, `ac_months` | count | aligned periods; whole months in them |
| `ac_revenue`, `ac_direct_cost`, `ac_alloc_cost`, `ac_attributed_cost` | money | sums over aligned periods |
| `ac_result`, `ac_result_pct` | money, ratio | revenue less attributed cost; share of revenue |
| `ac_confidence`, `ac_band` | enum | `direct` or `allocated`; `negative`, `thin`, `healthy`, `not_scored` |
| `ac_result_direct_only`, `ac_alloc_cost_alt`, `ac_result_alt`, `ac_uncertain` | money, money, money, flag | F-11 |
| `ac_cost_pm`, `ac_rev_pm` | money | per month: attributed cost over months; revenue over months |
| `ac_cost_rank`, `ac_revenue_rank`, `ac_decile` | count | 1 is highest; cost decile 1 to 10 |
| `ac_cost_tail`, `ac_rev_middle` | flag | in the costliest tenth; revenue rank between the 25th and 75th percentile of accounts |
| `ac_neg`, `ac_neg_periods`, `ac_persistent`, `ac_recent_result`, `ac_neg_recent` | flag, count, flag, money, flag | F-14 |
| `ac_units`, `ac_units_pm`, `ac_cpu` | count, count, money | metered units over aligned periods; per month (blank if none); attributed cost per unit |
| `ac_be_periods` | count | aligned periods carrying units, metered amount and cost |
| `ac_be_units`, `ac_be_usage_amount`, `ac_be_cost`, `ac_be_months` | count, money, money, count | sums over those periods |
| `ac_p`, `ac_c`, `ac_fixed`, `ac_fm`, `ac_um` | money | price per unit; cost per unit; fixed revenue; fixed per month; usage per month |
| `ac_be_shape`, `ac_be_usage`, `ac_headroom` | enum, count, ratio | F-13 |

### 4.9 Plan calculation (`Calc_Plan`, one row per plan)

`pl_name`, `pl_n` (accounts with a scored break-even shape), `pl_fixed_min`, `pl_fixed_max`,
`pl_fixed_same` (flag), `pl_cpu_min`, `pl_cpu_max` (per-customer cost per unit range), `pl_p`, `pl_c`,
`pl_fm` (pooled over the plan, used only when `pl_fixed_same`), `pl_be_shape`, `pl_be_usage`,
`pl_past` (accounts with headroom below 1).

## 5. Formulas

Every entry gives the runbook step, the rule in words, the formula over named ranges, the method-log
fields it is logged under, and the planned function. Method-log fields are the runbook's:
ID (assigned at the audit, ML-001 onward), Date and audit slug, Step, Rule in words, Formula, Inputs,
Judgement call, Alternative considered, Sensitivity, Basis label, Time taken, Candidate software
function, Failure or surprise. Every entry is logged under at least Step, Rule in words, Formula,
Inputs, Basis label and Candidate software function; entries with a judgement are also logged under
Judgement call and Alternative considered. Basis label is `declared_cost` for every revenue-less-cost
entry and `revenue-only` for the others.

Planned functions are pure, no I/O, Decimal to the cent, returning `{method, status, reasons, values}`
like `pricing/billing.py`. Formulas are element-wise over the named columns (filled down or dynamic
array). Percentile means nearest rank over numeric cells only: `SMALL(X, ROUNDUP(q/100*COUNT(X), 0))`,
which ignores blanks and text.

### F-00 Account to customer code (presentation only, Day 2)

- **Rule in words:** the customer code shown in the readout comes from an explicit table, never from a
  join of cost to customers.
- **Formula:** `ac_customer_code = IFERROR(INDEX(am_customer_code, MATCH(ac_id, am_account_id, 0)), ac_id)`
- **Candidate software function:** `present_customer_codes` (proposed here, planned, PK-105 or PK-104
  presentation layer, not PK-102). Basis label `revenue-only`.

### F-01 Whole-month period test, identical to `billing._whole_months` (R5, B3; Day 2)

- **Rule in words:** a period counts when it is exactly N whole calendar months, end inclusive, for any
  billing day (anchor) from the start day to 31 that clamps to the start. A sub billed on the 31st runs
  Jan 31 to Feb 27, Feb 28 to Mar 30, Mar 31 to Apr 29.
- **Formula:**

```
bp_nxt   = bp_end + 1
bp_n     = (YEAR(bp_nxt) - YEAR(bp_start)) * 12 + MONTH(bp_nxt) - MONTH(bp_start)
bp_eom_s = DAY(EOMONTH(bp_start, 0))
bp_eom_n = DAY(EOMONTH(bp_nxt, 0))
bp_whole = AND(bp_n >= 1,
               IF(DAY(bp_start) < bp_eom_s,
                  MIN(DAY(bp_start), bp_eom_n) = DAY(bp_nxt),
                  IF(DAY(bp_nxt) = bp_eom_n, TRUE, DAY(bp_nxt) >= DAY(bp_start))))
```

  Derivation: `_whole_months` accepts when some anchor `a` in `start.day..31` satisfies
  `clamp(start month, a) = start.day` and `clamp(next month, a) = nxt.day`. If the start is not the last
  day of its month only `a = start.day` satisfies the first clamp. If it is the last day, every `a`
  does, so any `nxt.day` equal to the last day of the next month works (take `a = 31`), and otherwise
  `nxt.day` must be at least `start.day`.
- **Test rows (non-leap year; each must give `bp_whole` = TRUE with `bp_n` = 1):**

| Start | End | Expected |
|---|---|---|
| Jan 31 | Feb 27 | TRUE |
| Feb 28 | Mar 30 | TRUE |
| Mar 31 | Apr 29 | TRUE |
| Jan 29 | Feb 27 | TRUE |
| Jan 30 | Feb 27 | TRUE |

  Also expected: Jan 1 to Jan 31 TRUE, Jan 15 to Feb 14 TRUE, Jan 1 to Jan 30 FALSE (`bp_n` 0), Jan 1 to
  Jan 7 FALSE, Jan 1 to Feb 27 FALSE. I worked all ten by hand against `billing.py`; they are not yet run in a sheet.
- **Judgement call:** none; the rule is fixed by `billing.py` (alternative considered: pro-rating by
  days, rejected, R5).
- **Candidate software function:** reuse `billing._whole_months` read-only (design doc section 3.1);
  `align_periods` (proposed here, planned, PK-102) wraps it.

### F-02 Cost hygiene, two checks before any attribution (Day 3)

- **Rule in words:** each cost row is read as it came. Missing dates, blank, unparseable and negative
  amounts, conflicts and duplicates are flagged and excluded with a reason and their dollars. The first
  copy of a duplicate is kept; the rest are counted. Rows with the same identity but a different amount
  are a conflict and every copy is excluded. A blank key is part of the identity like any other field.
- **Formula:**

```
cc_cur      = UPPER(cost_currency)
cc_month    = DATE(YEAR(cost_start), MONTH(cost_start), 1)
cc_one_month = (DATE(YEAR(cost_end), MONTH(cost_end), 1) = cc_month)
cc_parses   = AND(cost_amount <> "", ISERROR(SEARCH(",", cost_amount)), ISERROR(SEARCH("$", cost_amount)),
                  ISNUMBER(VALUE(cost_amount)))
cc_amount   = IF(cc_parses, VALUE(cost_amount), 0)
cc_idkey    = cost_vendor & "|" & cost_category & "|" & cost_line & "|" & customer_key & "|"
              & customer_key_type & "|" & TEXT(cost_start, "yyyy-mm-dd") & "|"
              & TEXT(cost_end, "yyyy-mm-dd") & "|" & cc_cur
cc_rowkey   = cc_idkey & "|" & TEXT(cc_amount, "0.0000000000")
cc_hy_flag  = IF(OR(cost_start = "", cost_end = "", cost_end < cost_start), "cost_missing_date",
              IF(cost_amount = "", "cost_blank_amount",
              IF(NOT(cc_parses), "cost_unparseable_amount",
              IF(cc_amount < 0, "cost_negative_amount",
              IF(COUNTIFS(cc_idkey, cc_idkey) > COUNTIFS(cc_rowkey, cc_rowkey), "cost_conflict",
              IF(COUNTIFS(cc_rowkey, cc_rowkey, cost_row_id, "<" & cost_row_id) > 0,
                 "cost_duplicate_collapsed", "ok"))))))
cc_hy_ok    = (cc_hy_flag = "ok")
cost_cov_start = MINIFS(cost_start, cc_hy_ok, TRUE)
cost_cov_end   = MAXIFS(cost_end, cc_hy_ok, TRUE)
```

  Negative cost lines (vendor credits) are excluded as `cost_negative_amount` until the customer confirms
  credits are in scope. They are disclosed by account in `Out_Credits`:
  `SUMIFS(cc_amount, cc_hy_flag, "cost_negative_amount", cc_account, ac_id)` (M5). Excluded credits
  would raise an account's result if included.
- **Judgement call:** credits out of scope; alternative considered: netting credits against cost,
  rejected for v1.
- **Candidate software function:** `clean_cost_rows` (proposed here, planned, PK-102; PK-101 owns the
  loader side). Basis label `declared_cost`.

### F-03 Book currency from billing rows only (M1; Day 1)

- **Rule in words:** the book currency is the billing currency with the most billing-ok periods. It is
  fixed before alignment, so it does not depend on cost or on `bp_aligned`.
- **Formula:**

```
bp_billing_ok = AND(bp_overlap_n <= 1, NOT(bp_inv_blank), NOT(bp_invalid), bp_whole)
cur_count     = COUNTIFS(bp_currency, cur_code, bp_billing_ok, TRUE)
book_currency = IF(COUNTIF(cur_count, MAX(cur_count)) > 1, "currency_tie",
                   INDEX(cur_code, MATCH(MAX(cur_count), cur_count, 0)))
```

  A tie makes every book-level figure `not_provided`, never a pick. Every cost SUMIFS below filters
  `cc_cur = book_currency`; rows in another currency are `cost_currency_not_book` in F-06, listed by
  currency, and excluded from every sum.
- **Candidate software function:** `book_currency` (proposed here, planned, PK-102; design doc section
  3.3). Basis label `revenue-only`.

### F-04 Attribution through the declared key map (R4; Day 1, Day 3)

- **Rule in words:** a cost row reaches an account only through the declared key map, or when its key
  type is `source_record_id` and the key is a billing account. A mapped account with no billing rows is
  not attributable. Nothing is inferred.
- **Formula:**

```
map_valid = AND(map_customer_key <> "",
                COUNTIFS(map_customer_key_type, map_customer_key_type, map_customer_key, map_customer_key,
                         map_source_record_id, "<>" & map_source_record_id) = 0)
cc_account = IF(NOT(decl_received), "",
             IF(customer_key = "", "",
             IF(customer_key_type = "source_record_id",
                IF(COUNTIF(rev_account_id, customer_key) > 0, customer_key, ""),
                IFERROR(IF(COUNTIF(rev_account_id,
                       INDEX(map_source_record_id,
                             MATCH(1, (map_customer_key_type = customer_key_type)
                                      * (map_customer_key = customer_key) * map_valid, 0))) > 0,
                       INDEX(map_source_record_id,
                             MATCH(1, (map_customer_key_type = customer_key_type)
                                      * (map_customer_key = customer_key) * map_valid, 0)), ""), ""))))
cc_attribution = IF(cc_account <> "", "direct",
                 IF(AND(cc_pool <> "", cc_one_month,
                        SUMIFS(al_driver_used, al_pool, cc_pool, al_month, cc_month) > 0), "allocated",
                 "not_attributable"))
```

  Rules inside the formula: a map row with a blank key is invalid (`map_valid` FALSE); a key that maps
  to two accounts is invalid, and while any invalid row exists the map is refused and the customer
  corrects it; identical duplicate map rows are harmless; a blank cost key is shared cost; a key with no
  entry, or whose account has no billing rows, is `not_attributable`; an allocated row needs a confirmed
  pool whose driver sums above 0 for its month (F-05). If `decl_received` is FALSE nothing is attributed
  and no revenue-less-cost output is produced (ADR-007).
- **Judgement call:** none by us; coverage is set by the customer's own map. Alternative considered:
  fuzzy matching by name, rejected (ADR-007).
- **Candidate software function:** `attribute_cost` (proposed here, planned, PK-102). PK-101
  (`pricing/ingest.py`, `cost_export`) loads the file, the declaration and the map. Basis label
  `declared_cost`.

### F-05 Pool membership and exact-cent allocation (M8, B1, B2; Day 3)

- **Rule in words:** only a pool the customer confirmed gets a rule. A pool row is split across the
  account-periods whose `period_start` falls in the row's calendar month, in proportion to the rule's
  driver. A pool-month whose driver sums to 0 is not attributable. Allocated cents sum to the pool total
  exactly.
- **Formula:**

```
cc_pool = IFERROR(INDEX(alloc_pool_id, MATCH(1,
            (alloc_confirmed = TRUE)
            * ((alloc_pool_category = "") + (alloc_pool_category = cost_category) > 0)
            * ((alloc_pool_vendor = "") + (alloc_pool_vendor = cost_vendor) > 0)
            * ((alloc_pool_line = "") + (alloc_pool_line = cost_line) > 0), 0)), "")
  (applies only to rows where cc_account = "" )
al_driver      = IF(al_rule = "proportional_to_usage_units", bp_units,
                 IF(al_rule = "proportional_to_customer_driver", bp_cdrv, bp_revenue))   looked up by al_bp_key
al_driver_used = IF(AND(bp_pre_ok, al_driver > 0), al_driver, 0)
al_driver_sum  = SUMIFS(al_driver_used, al_pool, al_pool, al_month, al_month)
al_pool_total  = SUMIFS(cc_amount, cc_pool, al_pool, cc_month, al_month, cc_hy_ok, TRUE,
                        cc_one_month, TRUE, cc_cur, al_currency, cc_account, "")
al_raw_cents   = IF(al_driver_sum = 0, 0, ROUND(al_pool_total * 100, 0) * al_driver_used / al_driver_sum)
al_floor_cents = ROUNDDOWN(al_raw_cents, 0)
al_rem         = al_raw_cents - al_floor_cents
al_left_cents  = ROUND(al_pool_total * 100, 0) - SUMIFS(al_floor_cents, al_pool, al_pool, al_month, al_month)
al_rank        = COUNTIFS(al_pool, al_pool, al_month, al_month, al_rem, ">" & al_rem)
                 + COUNTIFS(al_pool, al_pool, al_month, al_month, al_rem, al_rem, al_account, "<" & al_account) + 1
al_amount      = (al_floor_cents + IF(AND(al_driver_used > 0, al_rank <= al_left_cents), 1, 0)) / 100
bp_alloc_cost  = SUMIFS(al_amount, al_bp_key, bp_key)
```

  `al_currency` is the period's billing currency. The method C driver is `bp_cdrv =
  SUMIFS(drv_amount, drv_account_id, bp_account, drv_month, bp_month)`. A blank driver gets no share and
  is counted. `proportional_to_invoiced_amount` gives every account the same result on a pool by
  construction, is never a default, and is used only when the customer confirms it by id; the readout
  says so. Every allocated row is labelled "allocated". The alternative run repeats the block with
  `alloc_alt_rule_id` into `bp_alloc_cost_alt`.
- **Judgement call:** the rule for each pool (customer-confirmed, F12); the pool-month convention
  (calendar month of `cost_start` against the month of `bp_start`) is ours and is logged.
  Alternative considered: no rule, which leaves the pool unallocated.
- **Candidate software function:** `allocate_pool` (proposed here, planned, PK-102; design doc section
  2.4). Basis label `declared_cost`.

### F-06 Period eligibility, cost placement and class (B1, B2, B3; Day 2, Day 3)

- **Rule in words:** a billing period is scored only if it passes the design doc section 3.1 conditions in
  order, with the cost-row count tested last. A cost row is placed in an account-period only when its
  whole range lies inside a period that passes the earlier conditions; otherwise it is a counted
  exclusion with a reason. Scoring accepts direct or allocated cost.
- **Formula:**

```
bp_lines     = COUNTIFS(rev_account_id, bp_account, rev_period_start, bp_start, rev_period_end, bp_end)
bp_inv_blank = COUNTIFS(rev_account_id, bp_account, rev_period_start, bp_start, rev_invoiced_amount, "") > 0
bp_invoiced  = SUMIFS(rev_invoiced_amount, rev_account_id, bp_account, rev_period_start, bp_start)
bp_min_line  = MINIFS(rev_invoiced_amount, rev_account_id, bp_account, rev_period_start, bp_start)
bp_list_present = (COUNTIFS(rev_account_id, bp_account, rev_period_start, bp_start, rev_list_amount, "<>") = bp_lines)
bp_invalid   = OR(bp_invoiced < 0, bp_min_line < 0, bp_discount < 0, bp_credit < 0,
                  AND(bp_list_present, bp_list < bp_invoiced + bp_discount + bp_credit))
bp_overlap_n = COUNTIFS(bp_account, bp_account, bp_start, "<=" & bp_end, bp_end, ">=" & bp_start)
bp_pre_flag  = IF(bp_overlap_n > 1, "period_billing_conflict",
               IF(bp_inv_blank, "revenue_blank",
               IF(bp_invalid, "invalid_money_value",
               IF(NOT(bp_whole), "period_not_whole_months",
               IF(OR(bp_start < cost_cov_start, bp_end > cost_cov_end), "period_outside_cost_coverage",
               IF(bp_currency <> book_currency, "period_currency_mismatch", "ok"))))))
bp_pre_ok    = (bp_pre_flag = "ok")

cc_period_start = MAXIFS(bp_start, bp_account, cc_account, bp_start, "<=" & cost_start, bp_end, ">=" & cost_end)
                  (0 when no period contains the whole range)
cc_period_key   = IF(cc_period_start = 0, "", cc_account & "|" & TEXT(cc_period_start, "yyyy-mm-dd"))
cc_flag = IF(cc_hy_flag <> "ok", cc_hy_flag,
          IF(cc_cur <> book_currency, "cost_currency_not_book",
          IF(cc_attribution = "not_attributable", "ok",
          IF(cc_attribution = "allocated", IF(cc_one_month, "ok", "cost_straddles_periods"),
             IF(cc_period_start = 0,
                IF(COUNTIFS(bp_account, cc_account, bp_start, "<=" & cost_end, bp_end, ">=" & cost_start) > 0,
                   "cost_straddles_periods", "cost_outside_billing_periods"),
                IF(INDEX(bp_pre_ok, MATCH(cc_period_key, bp_key, 0)), "ok", "cost_outside_billing_periods"))))))
cc_class = IF(cc_hy_flag <> "ok", "hygiene_excluded",
           IF(cc_flag <> "ok", "excluded",
           IF(cc_attribution = "not_attributable", "unallocated", "in_customer_period")))
bp_direct_cost = SUMIFS(cc_amount, cc_period_key, bp_key, cc_class, "in_customer_period", cc_attribution, "direct")
bp_has_cost    = (COUNTIFS(cc_period_key, bp_key, cc_class, "in_customer_period") > 0)
                 + (COUNTIFS(al_bp_key, bp_key, al_amount, ">0") > 0) > 0
bp_flag        = IF(bp_pre_flag <> "ok", bp_pre_flag, IF(bp_has_cost, "ok", "period_no_cost_rows"))
bp_aligned     = (bp_flag = "ok")
```

  A cost row that straddles two billing periods is excluded and counted with its dollars; it is not split
  by days and not assigned to the larger half. Pool rows that cross a calendar month are
  `cost_straddles_periods`. A mapped key whose account has no billing rows never reaches `direct` (F-04),
  so its cost is in the unallocated line. A pool whose driver sums to 0 is `not_attributable` (F-04).
  Revenue-side exclusions (`period_billing_conflict`, `revenue_blank`, `invalid_money_value`,
  `period_not_whole_months`, `period_outside_cost_coverage`, `period_currency_mismatch`,
  `period_no_cost_rows`) are counted with their revenue dollars, tagged revenue-only. Refund periods
  (negative invoiced amount, as in `billing._invalid_money`) are `invalid_money_value`, never scored as
  negative revenue; the A3 credit notes for those accounts are listed beside them.
- **Judgement call:** the exclusion order and containment-only assignment are fixed by the design doc;
  nothing is rounded in. Alternative considered: majority-of-days assignment for straddling monthly
  cost, deferred in the design doc.
- **Candidate software function:** `align_periods` (proposed here, planned, PK-102; design doc section
  3.1). Basis label `declared_cost`.

### F-07 Revenue and result per period (Day 2, Day 4)

- **Rule in words:** result is revenue less attributed cost on aligned periods only. Revenue is the
  recurring and usage lines. One-time and setup lines are shown, not used. `invoiced_amount` is already
  after credits, so credits are not subtracted again.
- **Formula:**

```
bp_revenue       = SUMIFS(rev_invoiced_amount, rev_account_id, bp_account, rev_period_start, bp_start,
                          rev_line_type, "<>one_time", rev_line_type, "<>setup")
bp_one_time      = SUMIFS(rev_invoiced_amount, rev_account_id, bp_account, rev_period_start, bp_start,
                          rev_line_type, "one_time")
                 + SUMIFS(rev_invoiced_amount, rev_account_id, bp_account, rev_period_start, bp_start,
                          rev_line_type, "setup")
bp_attributed_cost = bp_direct_cost + bp_alloc_cost
bp_result        = IF(AND(decl_received, bp_aligned), bp_revenue - bp_attributed_cost, "no result")
bp_result_num    = IF(bp_aligned, bp_revenue - bp_attributed_cost, 0)
bp_result_pct    = IF(NOT(bp_aligned), "", IF(bp_revenue > 0, ROUND(bp_result_num / bp_revenue, 4), "zero_revenue"))
bp_alloc_share   = IF(bp_attributed_cost = 0, "", bp_alloc_cost / bp_attributed_cost)
```

  A zero-revenue period with cost above 0 is kept: the result is minus the cost and the percentage reads
  `zero_revenue`, never infinite and never 0.
- **Judgement call:** one-time and setup lines kept out of the revenue used for the result; proration of
  annual prepayment is not done (R5). Alternative considered: using `invoiced_amount` as it stands.
- **Candidate software function:** `account_result` (design doc, M1; planned, PK-102); the function calls
  `refuse_margin_for_proxy` first and labels with `cost_basis.label_for("declared_cost", figure)`.
  Basis label `declared_cost` for result and percent, `revenue-only` for `bp_revenue` and `bp_one_time`.

### F-08 Reconciliation, the three cost lines, coverage, readout state (B1; Day 1, Day 3)

- **Rule in words:** total valid cost read must equal cost placed in account-periods plus the unallocated
  line plus counted exclusions. Each term is measured on a different sheet, so a lost row makes the
  check fail. Above the cap the readout is an upper bound, not blocked (F12).
- **Formula:**

```
book_valid_cost      = SUMIFS(cc_amount, cc_hy_ok, TRUE, cc_cur, book_currency)
book_placed_direct   = SUM(bp_direct_cost)                       (measured on Calc_Period)
book_placed_alloc    = SUM(al_amount)                            (measured on Calc_Alloc)
book_unalloc_cost    = SUMIFS(cc_amount, cc_class, "unallocated", cc_cur, book_currency)
book_excluded_cost   = SUMIFS(cc_amount, cc_class, "excluded", cc_hy_ok, TRUE, cc_cur, book_currency)
book_recon_gap       = book_valid_cost - (book_placed_direct + book_placed_alloc
                                          + book_unalloc_cost + book_excluded_cost)
book_recon_ok        = ABS(book_recon_gap) <= 0.005 * COUNTIFS(al_rank, 1) + 0.005
book_unalloc_share   = IF(book_valid_cost = 0, "", book_unalloc_cost / book_valid_cost)
book_alloc_share     = IF(book_valid_cost = 0, "", book_placed_alloc / book_valid_cost)
book_attr_coverage   = IF(book_valid_cost = 0, "", (book_placed_direct + book_placed_alloc) / book_valid_cost)
readout_state        = IF(NOT(decl_received), "cost_basis_not_declared",
                       IF(book_unalloc_share > p_unalloc_cap, "upper_bound", "ready"))
```

  The tolerance allows half a cent per allocated pool-month for source precision below a cent. A failed
  reconciliation blocks the readout until the gap is explained. Hygiene exclusions (`cc_hy_flag` other
  than ok) and `cost_currency_not_book` rows are listed by reason and by currency with their dollars;
  they are outside `book_valid_cost`. The disclosure block prints the three lines separately: placed
  direct, placed allocated, unallocated.
- **Judgement call:** the 20 percent cap is a policy starting point (F12). Alternative considered:
  withholding per-account figures above the cap, left to the founder by F12.
- **Candidate software function:** `cost_attribution_summary` (proposed here, planned, PK-102; design doc
  sentences S04 to S07, `UNATTRIBUTED_SHARE_CAP` 0.20, `ALLOCATED_SHARE_CAUTION` 0.30). Basis label
  `declared_cost`.

### F-09 Account rollup and health band (Day 4)

- **Rule in words:** sum aligned periods per account; band the result. Negative means attributed cost
  exceeds revenue, the same test as F-14, so band and negative flag agree at zero. Unallocated cost is
  outside every term.
- **Formula:**

```
ac_periods = COUNTIFS(bp_account, ac_id, bp_aligned, TRUE)
ac_months  = SUMIFS(bp_n, bp_account, ac_id, bp_aligned, TRUE)
ac_revenue = SUMIFS(bp_revenue, bp_account, ac_id, bp_aligned, TRUE)
ac_direct_cost = SUMIFS(bp_direct_cost, bp_account, ac_id, bp_aligned, TRUE)
ac_alloc_cost  = SUMIFS(bp_alloc_cost, bp_account, ac_id, bp_aligned, TRUE)
ac_attributed_cost = ac_direct_cost + ac_alloc_cost
ac_result      = ac_revenue - ac_attributed_cost
ac_result_pct  = IF(ac_revenue > 0, ROUND(ac_result / ac_revenue, 4), "zero_revenue")
ac_confidence  = IF(ac_alloc_cost > 0, "allocated", "direct")
ac_band        = IF(ac_periods = 0, "not_scored",
                 IF(ac_result < 0, "negative",
                 IF(ac_revenue = 0, "not_scored",
                 IF(ac_result_pct <= p_band_thin_max, "thin", "healthy"))))
ac_last_start  = MAXIFS(bp_start, bp_account, ac_id, bp_aligned, TRUE)
ac_plan        = INDEX(bp_plan, MATCH(1, (bp_account = ac_id) * (bp_start = ac_last_start), 0))
book_scored    = COUNTIF(ac_periods, ">0")
book_revenue   = SUMIFS(ac_revenue, ac_periods, ">0")
book_attributed_cost = SUMIFS(ac_attributed_cost, ac_periods, ">0")
book_result    = book_revenue - book_attributed_cost
book_result_pct = IF(book_scored >= p_min_accounts, IF(book_revenue > 0, book_result / book_revenue,
                     "zero_revenue"), "totals only")
```

  The book percentage is pooled (sum of results over sum of revenue), not a mean of ratios.
- **Judgement call:** `p_band_thin_max`, set with the customer. Alternative considered: other bands.
- **Candidate software function:** `account_result` (design doc, M1; planned, PK-102) for result and
  percent; `health_band` (proposed here, planned, PK-102) for the band. Basis label `declared_cost`.

### F-10 Independent second method (Day 4, Day 12)

- **Rule in words:** every total is recomputed from the inputs by a path that shares no calculated column
  with the first, and the headline is rebuilt on `Check` from `Inputs_*`.
- **Formula:** on `Check`, one row per account in `ck_account`:

```
ck_rev  = SUMPRODUCT((rev_account_id = ck_account) * (rev_line_type <> "one_time") * (rev_line_type <> "setup")
                     * (COUNTIFS(bp_account, rev_account_id, bp_start, rev_period_start, bp_aligned, TRUE) > 0)
                     * rev_invoiced_amount)
ck_cost = SUMPRODUCT((cc_account = ck_account) * (cc_class = "in_customer_period") * (cc_attribution = "direct")
                     * cc_amount) + SUMIFS(al_amount, al_account, ck_account)
ck_neg  = (ck_cost > ck_rev)
chk_revenue  = (SUM(ck_rev) = SUMIFS(bp_revenue, bp_aligned, TRUE))
chk_cost     = (SUM(ck_cost) = SUMIFS(bp_attributed_cost, bp_aligned, TRUE))
chk_headline = AND(SUMPRODUCT(--ck_neg) = neg_count,
                   SUMPRODUCT(ck_neg * (ck_cost - ck_rev)) = neg_shortfall)
chk_revenue_stated = (ABS(SUMIFS(bp_invoiced, bp_currency, book_currency, bp_billing_ok, TRUE)
                          - recon_revenue_stated) <= p_recon_tolerance * recon_revenue_stated)
chk_cost_stated    = (ABS(book_valid_cost + book_hy_excluded_cost - recon_provider_bill)
                      <= p_recon_tolerance * recon_provider_bill)
```

  `recon_revenue_stated` and `recon_provider_bill` are `Inputs_Recon` cells; `book_hy_excluded_cost` is
  `SUMIFS(cc_amount, cc_hy_flag, "<>ok", cc_cur, book_currency)`. Day 12 adds a PivotTable on
  `Inputs_*` that reproduces the headline sentence's figures; the slide must equal the sheet.
- **Candidate software function:** `reconcile_totals` (proposed here, planned, PK-102; also the PK-103
  known-answer test target). Basis label `declared_cost` for cost checks, `revenue-only` for revenue checks.

### F-11 Sensitivity: direct-only and the alternative rule (Day 6)

- **Rule in words:** recompute each account's result with direct cost only, and with the alternative
  allocation the customer confirmed. An account whose sign flips is uncertain, not asserted.
- **Formula:**

```
ac_result_direct_only = ac_revenue - ac_direct_cost
bp_alloc_cost_alt     = SUMIFS(al_amount_alt, al_bp_key, bp_key)
ac_alloc_cost_alt     = SUMIFS(bp_alloc_cost_alt, bp_account, ac_id, bp_aligned, TRUE)
ac_result_alt         = IF(alloc_alt_confirmed, ac_revenue - ac_direct_cost - ac_alloc_cost_alt, "")
ac_uncertain          = OR(SIGN(ac_result) <> SIGN(ac_result_direct_only),
                           AND(ac_result_alt <> "", SIGN(ac_result) <> SIGN(ac_result_alt)))
sens_pct              = IF(SUMIFS(ac_result, ac_periods, ">0") = 0, "not_provided",
                           ABS(SUMIFS(ac_result_alt, ac_periods, ">0") - SUMIFS(ac_result, ac_periods, ">0"))
                           / ABS(SUMIFS(ac_result, ac_periods, ">0")))
```

  With no confirmed alternative the sensitivity covers direct-only against with-allocation, and says so.
  Logged as a percentage, never as values.
- **Judgement call:** which alternative rule. **Alternative considered:** the other confirmed driver.
- **Candidate software function:** `mark_uncertain` (proposed here, planned, PK-102; the PK-102 acceptance
  text: accounts whose sign flips between direct and allocated attribution are marked uncertain).
  Basis label `declared_cost`.

### F-12 Heavy-user tail and usage percentiles (Day 5)

- **Rule in words:** rank accounts by attributed cost per month; report share of attributed cost by
  decile beside revenue rank; the unallocated line is outside the denominator. Percentiles ignore blanks
  and are gated by account count.
- **Formula:**

```
ac_cost_pm     = IF(ac_months > 0, ac_attributed_cost / ac_months, 0)
ac_rev_pm      = IF(ac_months > 0, ac_revenue / ac_months, 0)
ac_cost_rank   = IF(ac_periods = 0, "", COUNTIFS(ac_cost_pm, ">" & ac_cost_pm, ac_periods, ">0") + 1)
ac_revenue_rank = IF(ac_periods = 0, "", COUNTIFS(ac_rev_pm, ">" & ac_rev_pm, ac_periods, ">0") + 1)
ac_decile      = IF(ac_periods = 0, "", MIN(10, ROUNDUP(10 * ac_cost_rank / book_scored, 0)))
decile_cost_share(d)    = IF(SUMIFS(ac_attributed_cost, ac_periods, ">0") = 0, "not_provided",
                             SUMIFS(ac_attributed_cost, ac_decile, d) / SUMIFS(ac_attributed_cost, ac_periods, ">0"))
decile_revenue_share(d) = SUMIFS(ac_revenue, ac_decile, d) / SUMIFS(ac_revenue, ac_periods, ">0")
cumulative_cost_share(d) = SUMIFS(ac_attributed_cost, ac_decile, "<=" & d) / SUMIFS(ac_attributed_cost, ac_periods, ">0")
top_n_share             = SUMIFS(ac_attributed_cost, ac_cost_rank, "<=" & n) / SUMIFS(ac_attributed_cost, ac_periods, ">0")
ac_cost_tail   = AND(ac_periods > 0, ac_cost_rank <= ROUNDUP(0.1 * book_scored, 0))
ac_rev_middle  = AND(ac_periods > 0, ac_revenue_rank / book_scored >= 0.25, ac_revenue_rank / book_scored <= 0.75)
ac_units       = SUMIFS(bp_units, bp_account, ac_id, bp_aligned, TRUE)
ac_units_pm    = IF(AND(ac_months > 0, COUNTIFS(bp_account, ac_id, bp_aligned, TRUE, bp_units_present, TRUE) > 0),
                    ac_units / ac_months, "")
n_u            = COUNT(ac_units_pm)
usage_p50      = IF(n_u >= p_min_accounts, SMALL(ac_units_pm, ROUNDUP(0.5 * n_u, 0)), "insufficient_data")
usage_p90      = IF(n_u >= p_min_accounts_p90, SMALL(ac_units_pm, ROUNDUP(0.9 * n_u, 0)), "insufficient_data")
usage_p99      = IF(n_u >= 100, SMALL(ac_units_pm, ROUNDUP(0.99 * n_u, 0)), "insufficient_data")
usage_p99_multiple = IF(AND(ISNUMBER(usage_p99), ISNUMBER(usage_p50)), usage_p99 / usage_p50, "insufficient_data")
```

  The "revenue middle" is the middle half of accounts by revenue rank (25th to 75th percentile). The 99th
  percentile needs 100 accounts for a nearest-rank value that is not the maximum; with fewer it is not
  stated. Tail findings ("in the cost tail but the revenue middle") use `ac_cost_tail * ac_rev_middle`.
- **Judgement call:** decile boundaries on small books; the revenue-middle definition.
- **Candidate software function:** `cost_tail` (proposed here, planned, PK-102; the PK-102 acceptance text
  requires "the cost tail (share of cost by decile) is reported beside revenue rank"); usage at p50 and
  p90: `usage_cohorts` (design doc, M2; planned, PK-102). The 99th percentile and its multiple are in no
  planned function: hand step only, candidate. Basis label `declared_cost` for cost figures,
  `revenue-only` for revenue shares and usage-only (no cost basis) for unit counts.

### F-13 Cost per unit, per-customer break-even, plan view, method D (R1; Day 5, Day 6)

- **Rule in words (R1):** break-even is computed per customer, from that customer's own fixed fee, price
  per unit and cost per unit. A plan figure is shown only when every customer on the plan has the same
  fixed fee; otherwise the per-customer range is shown and no pooled figure is produced (design doc
  section 4.5). A customer with a zero fixed fee whose cost per unit exceeds price per unit is
  `negative_at_any_usage`, never "no break-even".
- **Formula (per account, over aligned periods carrying units, metered amount and cost):**

```
ac_cpu       = IF(ac_units > 0, ac_attributed_cost / ac_units, "zero_usage_units")
ac_be_periods = COUNTIFS(bp_account, ac_id, bp_aligned, TRUE, bp_units_present, TRUE, bp_usage_present, TRUE)
ac_be_units  = SUMIFS(bp_units, bp_account, ac_id, bp_aligned, TRUE, bp_units_present, TRUE, bp_usage_present, TRUE)
ac_be_usage_amount = SUMIFS(bp_usage_amount, (same criteria))
ac_be_cost   = SUMIFS(bp_attributed_cost, (same criteria))
ac_be_months = SUMIFS(bp_n, (same criteria))
ac_fixed     = SUMIFS(bp_revenue, (same criteria)) - ac_be_usage_amount
ac_p  = IF(ac_be_units > 0, ac_be_usage_amount / ac_be_units, "")
ac_c  = IF(ac_be_units > 0, ac_be_cost / ac_be_units, "")
ac_fm = IF(ac_be_months > 0, ac_fixed / ac_be_months, "")
ac_um = IF(ac_be_months > 0, ac_be_units / ac_be_months, "")
ac_be_shape = IF(ac_be_periods < p_breakeven_min_periods, "insufficient_data",
              IF(ac_be_units = 0, "zero_usage_units",
              IF(ac_fixed < 0, "invalid_money_value",
              IF(ac_c <= ac_p, "price_above_cost",
              IF(ac_fm = 0, "negative_at_any_usage", "break_even")))))
ac_be_usage = IF(ac_be_shape = "break_even", ac_fm / (ac_c - ac_p), "")
ac_headroom = IF(ac_be_shape = "break_even", ac_be_usage / ac_um, "")
```

  Plan view (`Calc_Plan`):

```
pl_fixed_min  = MINIFS(ac_fm, ac_plan, pl_name, ac_be_shape, "<>insufficient_data")
pl_fixed_max  = MAXIFS(ac_fm, ac_plan, pl_name, ac_be_shape, "<>insufficient_data")
pl_fixed_same = (pl_fixed_min = pl_fixed_max)
pl_cpu_min    = MINIFS(ac_c, ac_plan, pl_name);  pl_cpu_max = MAXIFS(ac_c, ac_plan, pl_name)
pl_p = SUMIFS(ac_be_usage_amount, ac_plan, pl_name) / SUMIFS(ac_be_units, ac_plan, pl_name)
pl_c = SUMIFS(ac_be_cost, ac_plan, pl_name) / SUMIFS(ac_be_units, ac_plan, pl_name)
pl_fm = pl_fixed_min
pl_be_shape = IF(NOT(pl_fixed_same), "per_customer_range_only",
              IF(pl_c <= pl_p, "price_above_cost", IF(pl_fm = 0, "negative_at_any_usage", "break_even")))
pl_be_usage = IF(pl_be_shape = "break_even", pl_fm / (pl_c - pl_p), "")
pl_past     = COUNTIFS(ac_plan, pl_name, ac_headroom, "<1")
```

  When `pl_be_shape` is `per_customer_range_only` the readout shows the per-customer break-even range
  and states that no pooled figure is produced. Percentiles of `ac_cpu` across the book use
  `usage_p`-style nearest rank over numeric cells and are stated only at `p_min_accounts` (median) and
  `p_min_accounts_p90` (90th).
- **Method D plan-level view (data request B3 item 4, only if the attribution method is D):** company
  level, no allocation across customers. Provider total divided by billed units:

```
md_provider_cost = SUMIFS(cc_amount, cc_hy_ok, TRUE, cc_cur, book_currency, cost_category, "inference")
md_units         = SUMIFS(bp_units, bp_billing_ok, TRUE, bp_currency, book_currency,
                          bp_start, ">=" & cost_cov_start, bp_end, "<=" & cost_cov_end)
md_cpu           = IF(md_units > 0, md_provider_cost / md_units, "zero_usage_units")
pl_md_shape      = IF(NOT(pl_fixed_same), "per_customer_range_only",
                   IF(md_cpu <= pl_p, "price_above_cost", IF(pl_fm = 0, "negative_at_any_usage", "break_even")))
pl_md_usage      = IF(pl_md_shape = "break_even", pl_fm / (md_cpu - pl_p), "")
```

  The method D view assumes every customer costs the company average per unit, which hides exactly the
  heavy-user spread. It never produces the per-customer table, the tail or the accounts list (data
  request, method D). It is `[computed under an assumption]` and is stated that way.
- **Judgement call:** cost proportional to units at the account's own cost per unit (cost that does not
  scale is treated as if it did). **Alternative considered:** fixed plus variable cost split.
  **Sensitivity** logged where an alternative rule changes `ac_c`.
- **Candidate software function:** `cost_per_unit` (design doc, M5) and `break_even_usage` (design doc,
  M3), both planned, PK-102; `plan_cost_floor_company_level` for the method D view (proposed here,
  planned, PK-102 or later). Basis label `declared_cost`.

### F-14 Accounts that cost more to serve than they pay (M2; Day 6)

- **Rule in words:** an account is negative when its attributed cost exceeds its revenue over its aligned
  periods. Persistent means negative in every aligned period, with at least three. Recent means periods
  ending in the last three calendar months of the window.
- **Formula:**

```
ac_neg         = AND(ac_periods > 0, ac_attributed_cost > ac_revenue)
ac_neg_periods = SUMPRODUCT((bp_account = ac_id) * (bp_aligned = TRUE) * (bp_attributed_cost > bp_revenue))
ac_persistent  = AND(ac_periods >= 3, ac_neg_periods = ac_periods)
win_end        = MAXIFS(bp_end, bp_aligned, TRUE)
recent_start   = EDATE(DATE(YEAR(win_end), MONTH(win_end), 1), -2)
ac_recent_result = SUMPRODUCT((bp_account = ac_id) * (bp_aligned = TRUE) * (bp_end >= recent_start) * bp_result_num)
ac_neg_recent  = AND(COUNTIFS(bp_account, ac_id, bp_aligned, TRUE, bp_end, ">=" & recent_start) > 0,
                     ac_recent_result < 0)
neg_count      = SUMPRODUCT(--ac_neg)
neg_shortfall  = SUMPRODUCT(ac_neg * (ac_attributed_cost - ac_revenue))
neg_share_of_accounts = IF(book_scored >= p_min_accounts, neg_count / book_scored, "not_provided")
neg_share_of_revenue  = IF(AND(book_scored >= p_min_accounts, book_revenue > 0),
                           SUMPRODUCT(ac_neg * ac_revenue) / book_revenue, "not_provided")
neg_share_of_cost     = IF(AND(book_scored >= p_min_accounts, book_attributed_cost > 0),
                           SUMPRODUCT(ac_neg * ac_attributed_cost) / book_attributed_cost, "not_provided")
```

  The count, the list and the shortfall are stated for any number of scored accounts, with the scored
  count beside them. A zero-revenue account with positive cost is negative and is flagged. The
  unallocated line is not added to any account.
  **Direction of missing cost (M5):** cost in the unallocated line, if it could be attributed to these
  accounts, can only lower their results, so a negative finding survives and a healthy finding may not.
  That claim is restricted to the unallocated line. Excluded vendor credits (negative cost lines) would
  raise results if included, and straddling or out-of-period cost is unplaced; both are disclosed, and
  credits are listed by account (F-02).
- **Judgement call:** driver of each gap, chosen per account. **Sensitivity** from F-11.
- **Candidate software function:** `negative_accounts` (design doc, M4; planned, PK-102). Basis label
  `declared_cost`.

### F-15 Storage share of cost (Day 3)

- **Rule in words:** storage lines over all valid cost lines by calendar month, on all valid cost
  including the unallocated line, since it needs no attribution. A file with no storage lines says so and
  never reads as 0 percent.
- **Formula:**

```
storage_share(t) = SUMIFS(cc_amount, cc_hy_ok, TRUE, cc_cur, book_currency, cost_category, "storage", cc_month, t, cc_one_month, TRUE)
                   / SUMIFS(cc_amount, cc_hy_ok, TRUE, cc_cur, book_currency, cc_month, t, cc_one_month, TRUE)
shift            = pooled(last 3 complete months) - pooled(first 3 complete months)
```

  Incomplete months are dropped and counted. Uncategorized cost above 10 percent suppresses the figure.
- **Candidate software function:** `storage_share` (design doc, M7; planned, PK-102). Basis label
  `declared_cost`.

### F-16 Revenue-only analyses (Days 8 to 10)

- **Rule in words:** discounts, bill variance, pilot split and the static re-pricing replay use revenue
  and billed usage only. None is in PK-102 or any board task. They are hand-only today.
- **Formula:**

```
concession_share = IF(AND(bp_list_present, bp_list > 0), (bp_list - bp_invoiced) / bp_list, "list not confirmed")
bill_cv(a)       = STDEV.S(monthly bp_revenue / bp_n for aligned periods of a)
                   / AVERAGE(monthly bp_revenue / bp_n for aligned periods of a)      (needs 3 or more periods)
max_mom_swing(a) = MAX(ABS(monthly revenue in month t / monthly revenue in month t-1 - 1) over consecutive months)
pilot_share      = SUMIFS(bp_revenue, bp_pilot, "pilot") / SUM(bp_revenue)
conversion_rate  = converted_pilots / ended_pilots                     (counts from Inputs_Customers)
arr_restated     = 12 * SUMPRODUCT((bp_pilot = "recurring") * (bp_start <= win_end) * (bp_end >= DATE(YEAR(win_end), MONTH(win_end), 1))
                       * bp_recurring_fee / bp_n)
arr_reported     = 12 * SUMPRODUCT((bp_start <= win_end) * (bp_end >= DATE(YEAR(win_end), MONTH(win_end), 1))
                       * bp_recurring_fee / bp_n)
reprice_revenue(s, a) = platform fee + MAX(0, bp_units - allowance) * overage rate, subject to commit, cap or band,
                        applied to each aligned period of account a
reprice_change(s, a)  = reprice_revenue(s, a) - SUMIFS(bp_revenue, bp_account, a, bp_aligned, TRUE)
```

  `arr_restated` and `arr_reported` annualise only `recurring` fee lines, converted to a monthly
  equivalent by dividing by the months in the period; usage and one-time lines are listed separately and
  never multiplied by 12. **Re-pricing (R2):** the output is per-customer revenue under each structure and
  the change in revenue. No cost, no result under the structure, and no total row anywhere in that table.
  The table is a static replay of history, not a forecast and not an estimate of response.
- **Judgement call:** pilot classification, structure design, value metric. **Alternative considered:**
  per structure.
- **Candidate software function:** none on the board. Candidate names, proposed here and not planned on
  any task: `price_concession`, `bill_predictability`, `pilot_conversion`, `static_reprice`. Basis label
  `revenue-only`.

### F-17 Before and after at re-measure (60 to 90 days after the readout)

- **Rule in words:** same key map, same method, same thresholds, same constant input unit prices (or the
  customer confirms a constant-price comparison); report only "moved from X to Y" on the customer's own
  numbers. Refuse if the cost basis differs, if fewer than three whole months exist in either window, or
  if input unit prices changed without confirmation. It is a measurement, not a claim of cause.
- **Formula:** `moved(a) = "moved from " & ac_result_baseline & " to " & ac_result_remeasure`, where the two
  columns are `ac_result` from the baseline and re-measure workbooks, joined on `ac_id`.
- **Candidate software function:** PK-115, in `pricing/margin_compare.py`; the board gives no function
  name (planned, PK-115, name not yet specified). Basis label `declared_cost`.

## 6. Coverage table: readout section to formula

| Template section | Formulas |
|---|---|
| 1 Headline | F-14, F-08, F-10 (headline check) |
| 2 Disclosure block | F-01, F-02, F-03, F-04, F-05, F-06, F-08, F-10 |
| 3 Per-customer health table | F-07, F-09, F-11 |
| 4 Plan-level cost floor | F-13 |
| 5 Heavy-user tail | F-12 |
| 6 Accounts that cost more to serve than they pay | F-14, F-11 |
| 7 Recommended packaging structure and alternatives | F-16 (re-pricing, revenue change only) |
| 8 Predictability review | F-16 |
| 9 Discount and packaging review | F-16 |
| 10 Pilot-to-ARR view | F-16 |
| 11 Variance, trust, and bundling notes | judgement; no formula |
| 12 What we would not change | judgement; no formula |
| 13 Method appendix | generated from the method log; entries for F-00 to F-17 |

## 7. Pre-send checks (Day 12)

- The headline equals the spreadsheet, computed two ways (`chk_headline`, and the PivotTable on `Inputs_*`).
- `book_recon_ok` is TRUE, and `chk_revenue` and `chk_cost` are TRUE.
- The five F-01 test rows pass in the sheet before the first audit.
- Unallocated cost is its own line in every table that shows cost, and in no account total.
- Every revenue-less-cost figure carries the verbatim label; no other margin wording exists in any cell,
  heading or note, and no share or percentage slot is left without its label or its revenue-only tag.
- No cell holds a customer name, email, key, or free text beyond the codes.
- No em dashes in any text the customer reads.

## Follow-ups outside these two files (not questions)

- Runbook Day 10 still says the static re-pricing table shows the contribution margin change per
  customer. Ruling R2 supersedes it: revenue change per customer only.
- Runbook Day 2 says to recognise annual prepayments and prorated starts by month. Ruling R5 supersedes
  it: whole calendar months only.
- Runbook Day 4 and the offer call the table the "margin-health table" and the list the "negative-margin
  account list". The template renames them for the customer, so the word margin appears only in the
  verbatim label. The runbook and offer wording are unchanged here.
- The runbook says per-customer confidence is "direct, rolled up, allocated". ADR-007 and the PK-99 lead
  decision supersede it with `direct`, `allocated`, `not_attributable`.

## Open questions for the founder

1. **Third allocation rule.** The design doc lists two rule ids (`proportional_to_usage_units`,
   `proportional_to_invoiced_amount`). Data request method C asks for the customer's own driver (tasks,
   documents, minutes, requests). I added `proportional_to_customer_driver`. PK-102 needs the same
   addition. Accept?
2. **Pool-month convention.** The design doc does not say how a calendar-month cost row maps to billing
   periods anchored mid-month. I assign by the month of `cost_start` against the month of `bp_start`
   (the design doc's own bucket rule for trends), and send cross-month pool rows to
   `cost_straddles_periods`. Confirm or give a different rule.
3. **Cent rounding.** I allocate by floor then largest remainder, ties by account ascending. The design
   doc says round half-up then give leftover cents to the largest remainders. They agree on the design
   doc's worked example but can differ elsewhere. Which should PK-102 pin?
4. **One-time and setup lines** are kept out of the revenue used for the result, which the engine design
   does not do (it takes `invoiced_amount` as it stands). Confirm.
5. **Labels on cost-only and revenue-only figures.** ADR-006 gives one label. Cost-only figures (cost
   share, cost per unit) carry the verbatim label because the basis is the declared one. Revenue-only
   figures have no ADR-006 label, so they are tagged "revenue-only, no cost basis applies", the runbook's
   method-log basis label, not text from `cost_basis.py`. Unit counts are tagged "usage-only, no cost basis
   applies". Confirm or give the wording.
6. **Module and function names.** Only the metric ids `account_result`, `usage_cohorts`,
   `break_even_usage`, `negative_accounts`, `cost_per_unit`, `storage_share` appear in a source. The rest
   are proposed here for the PK-102 owner. The board says `pricing/margin_health.py` and the design doc
   says `pricing/margin.py`.

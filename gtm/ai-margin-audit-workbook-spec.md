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
| `Out_*` | Tables pasted into the readout (one per template section). `Out_Credits` and `Out_MethodLog` are the readout outputs of F-18 | Day 11 |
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

Other inputs: `crn_account_id`, `crn_date`, `crn_amount` (money, positive), `crn_reason`, `crn_note_type`
(enum: `refund`, `credit_note_applied`, `credit_note_unapplied`) (`Inputs_Credits`; an applied credit note
is the one the billing export already nets into `credit_amount` and `invoiced_amount`, data request A1); `am_account_id`, `am_customer_code` (`Inputs_AccountMap`); `drv_account_id`,
`drv_month` (date, first of month), `drv_amount` (count, the customer's own unit), `drv_unit` (text, cell)
(`Inputs_Driver`); `cust_account_id`, `cust_pilot_ended`, `cust_pilot_converted` (text, flag, flag)
(`Inputs_Customers`, used by F-16); `st_name`, `st_platform_fee` (money per month), `st_allowance`
(units per month), `st_overage_rate` (money per unit), `st_commit`, `st_cap` (money per month, blank if
none) (`Inputs_Structure`, one row per packaging structure, used by F-16); `recon_revenue_stated`,
`recon_provider_bill`, `recon_cloud_bill` (money, cells, `Inputs_Recon`, as the customer states them, blank
if not stated).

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
| `p_near_headroom` | 1.25 | ratio | break-even usage over current usage below which a break-even account is near break-even. Judgement, set with the customer |
| `p_band_thin_max` | 0.30 | ratio | result as a share of revenue at or below which a non-negative account is "thin". Judgement, set with the customer |
| `p_top_n` | 5 | count | accounts in the top-customer concentration figure (F-18); capped at the scored accounts. Judgement, set with the customer |
| `p_recon_tolerance` | set at Day 1 | ratio | tolerance for the customer's stated totals (F-10). The internal cost reconciliation (F-08) is separate: half a cent per allocated pool-month, exactly zero when no pool is allocated |

### 4.4 Currency and book cells

| Named range | Sheet | Type | Meaning |
|---|---|---|---|
| `cur_code`, `cur_count` | `Calc_Currency` | text, count | each currency in billing and its count of billing-ok periods |
| `book_currency` | `Calc_Book`, cell | text | currency with the most billing-ok periods, from billing rows only; `currency_tie` on a tie |
| `cost_cov_start`, `cost_cov_end` | cell | date | earliest `cost_start` and latest `cost_end` over hygiene-ok rows |
| `win_start`, `win_end`, `recent_start` | cell | date | earliest `bp_start` and latest `bp_end` over aligned periods; first day of the third calendar month ending at `win_end` |
| `win_end_billing` | cell | date | latest `bp_end` over billing-ok periods, used by the revenue-only formulas (F-16) when the declaration is absent |
| `book_valid_cost` | cell | money | hygiene-ok cost in the book currency |
| `book_placed_direct`, `book_placed_alloc` | cell | money | cost placed in account-periods, measured on `Calc_Period` and `Calc_Alloc` (not on `Calc_Cost`) |
| `book_unalloc_cost`, `book_unalloc_pool_longperiod`, `book_excluded_cost` | cell | money | unallocated line from cost rows; pool cost diverted to the unallocated line because the account's period is longer than one month (reason `pool_cost_period_not_monthly`); counted exclusions after hygiene. The unallocated line in the readout is the first two added |
| `book_recon_gap`, `book_recon_ok` | cell | money, flag | F-08 |
| `book_unalloc_share`, `book_alloc_share`, `book_attr_coverage` | cell | ratio | shares of valid cost |
| `book_scored` | cell | count | accounts with at least one aligned period |
| `book_revenue`, `book_attributed_cost`, `book_result`, `book_result_pct` | cell | money, ratio | over scored accounts; pooled percentage |
| `readout_state` | cell | enum | `cost_basis_not_declared`, `checks_failed` (`chk_all` is FALSE), `upper_bound`, `ready`, tested in that order (F-08) |
| `md_provider_cost`, `md_units`, `md_cpu` | cell | money, count, money | method D company-level cells (F-13) |

### 4.5 Cost calculation (`Calc_Cost`, one row per `Inputs_Cost` row)

| Named range | Type | Meaning |
|---|---|---|
| `cost_row_id` | count | 1 to N, file order |
| `cc_parses`, `cc_amount` | flag, money | amount parses as a plain number; numeric value, 0 if not |
| `cc_cur`, `cc_month` | text, date | upper-cased currency; first day of the month of `cost_start` |
| `cc_one_month` | flag | `cost_start` and `cost_end` fall in the same calendar month |
| `cc_idkey`, `cc_rowkey` | text | identity key; identity key plus amount |
| `cc_pre_flag`, `cc_pre_ok` | enum, flag | first four hygiene tests only (missing date, blank, unparseable, negative) |
| `cc_hy_flag`, `cc_hy_ok` | enum, flag | hygiene result including conflict and duplicate (F-02) |
| `cc_key_mapped` | flag | key is a billing account (type `source_record_id`) or is in the valid key map, whether or not that account has billing rows (F-04) |
| `cc_account` | text | billing account reached, blank if none (F-04) |
| `cc_unalloc_reason` | enum | for unallocated rows: `account_has_no_billing_rows`, `pool_driver_missing`, `key_not_in_map`, `shared_cost_no_confirmed_rule` |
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
| `bp_currency`, `bp_cur_mixed` | text, flag | currency of the period's first line; any line in another currency |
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
| `bp_be_use` | flag | aligned and carries units and metered amount (break-even sums, F-13) |
| `bp_rev_pm`, `bp_rev_pm_sq`, `bp_prev_pm`, `bp_swing` | money, money, money, ratio | revenue per month for billing-ok periods in the book currency; its square; previous contiguous period's revenue per month; month-over-month swing (F-16) |
| `bp_pre_flag`, `bp_pre_ok` | enum, flag | conditions 1 to 4 and 6 (cost-row count not yet used) |
| `bp_has_cost`, `bp_flag`, `bp_aligned` | flag, enum, flag | at least one attributed cost row; final reason; scored |
| `bp_direct_cost`, `bp_alloc_cost`, `bp_alloc_cost_alt`, `bp_attributed_cost` | money | direct; allocated; allocated under the alternative rule; direct plus allocated |
| `bp_result`, `bp_result_num`, `bp_result_pct`, `bp_alloc_share` | money, money, ratio, ratio | result (text when not aligned); numeric 0 if not aligned; percent; allocated share |

### 4.7 Allocation calculation (`Calc_Alloc`, one row per confirmed pool per `Calc_Period` row)

`al_pool`, `al_bp_id` (numeric join to `bp_id`, replaces the text key `al_bp_key`), `al_account`, `al_month`, `al_currency`, `al_rule`, `al_driver` (count, rule's
driver for the account-period), `al_driver_used` (`al_driver` if the period is `bp_pre_ok`, carries a direct cost row (`bp_has_direct`) and the driver
is above 0, else 0), `al_driver_sum`, `al_pool_total` (money), `al_raw_cents`, `al_floor_cents`,
`al_rem`, `al_left_cents`, `al_rank`, `al_amount` (money), `al_n` (months in the period),
`al_placed_amount` (`al_amount` when `al_n` is 1, else 0), `al_long_amount` (`al_amount` when `al_n` is
above 1, else 0). The alternative run has the same columns with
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
| `ac_a3_amount`, `ac_a3_applied`, `ac_a3_flag`, `ac_revenue_less_a3` | money, money, flag, money | A3 refunds plus unapplied credit notes dated in the window (applied credit notes are already out of revenue and are only displayed as `ac_a3_applied`); any such amount; revenue less those, shown beside the result, revenue-only (F-09) |
| `ac_cv`, `ac_max_swing` | ratio | bill variation (F-16) |
| `ac_be_scored` | flag | break-even shape is one of `break_even`, `price_above_cost`, `negative_at_any_usage` |
| `ac_units`, `ac_units_pm`, `ac_cpu` | count, count, money | metered units over aligned periods; per month (blank if none); attributed cost per unit |
| `ac_be_periods` | count | aligned periods carrying units, metered amount and cost |
| `ac_be_units`, `ac_be_usage_amount`, `ac_be_cost`, `ac_be_months` | count, money, money, count | sums over those periods |
| `ac_p`, `ac_c`, `ac_fixed`, `ac_fm`, `ac_um` | money | price per unit; cost per unit; fixed revenue; fixed per month; usage per month |
| `ac_be_shape`, `ac_be_usage`, `ac_headroom` | enum, count, ratio | F-13 |
| `ac_near` | bool | F-13: a break-even account whose headroom is at least 1 and below `p_near_headroom` |

### 4.9 Plan calculation (`Calc_Plan`, one row per plan)

`pl_name`, `pl_n` (accounts with `ac_be_scored` TRUE, F-13), `pl_fixed_min`, `pl_fixed_max`,
`pl_fixed_same` (flag), `pl_cpu_min`, `pl_cpu_max` (per-customer cost per unit range), `pl_p`, `pl_c`,
`pl_fm` (pooled over the plan, used only when `pl_fixed_same`), `pl_be_shape`, `pl_be_usage`,
`pl_past` (accounts with headroom below 1).

### 4.10 Names the build added (PK-118)

Joins and helpers added so every join is numeric and exact (section 5, mechanics 3), plus the cells the
checks and the tests read. Every formula body is in section 5.

| Named range | Sheet | Meaning |
|---|---|---|
| `rv_row`, `rv_valid`, `rv_cur` | `Calc_Revenue` | line number; line has account, dates, end not before start; upper-cased currency |
| `rv_acct_ix`, `rv_acct_first`, `rv_acct_seq`, `rv_acct_sort` | `Calc_Revenue` | account surrogate; first row of the account; running count; tie-break order (mechanics 4) |
| `rv_k1`, `rv_k2`, `rv_k3` | `Calc_Revenue` | codepoint sort keys, characters 1 to 7, 8 to 14, 15 to 21; the generator adds `rv_k4`, `rv_k5`, ... when an id is longer (mechanics 4) |
| `rv_key_bad`, `chk_idkeys` | `Calc_Revenue`, `Check` | first row of an account whose id is longer than the key windows, has a code point above 127, or shares its key with another id; the check is TRUE when there is none |
| `rv_plan_ix`, `rv_plan_first`, `rv_plan_seq` | `Calc_Revenue` | plan surrogate and running count |
| `rv_period_first`, `rv_period_seq` | `Calc_Revenue` | first line of an account, start, end; running count that places it on `Calc_Period` |
| `rv_idkey`, `rv_rowkey`, `rv_line_grp`, `rv_row_grp`, `rv_conflict`, `rv_dup`, `rv_keep` | `Calc_Revenue` | line identity and duplicate or conflict test (mechanics, "Other changes") |
| `cur_idx` | `Calc_Currency` | row number |
| `bp_id`, `bp_src`, `bp_acct_ix`, `bp_same_conflict` | `Calc_Period` | period number; its first revenue line; account surrogate; conflicting lines in the period |
| `bp_cur_first`, `bp_cur_seq`, `bp_has_direct`, `bp_concession` | `Calc_Period` | currency list helpers; a direct cost row is placed in the period; concession share (F-16) |
| `bp_reprice_1` | `Calc_Period` | revenue under structure 1 (one column per `Inputs_Structure` row) |
| `cc_in_period`, `cc_idgrp`, `cc_rowgrp`, `cc_map_row`, `cc_acct_ix`, `cc_pool_ix`, `cc_period_id` | `Calc_Cost` | joins and groups, all numeric |
| `al_row`, `al_pool_ix`, `al_bp_id`, `al_acct_ix`, `al_acct_sort`, `al_rule_alt`, `al_driver_alt`, `al_driver_used_alt`, `al_driver_sum_alt`, `al_raw_cents_alt`, `al_floor_cents_alt`, `al_rem_alt`, `al_left_cents_alt`, `al_rank_alt`, `al_amount_alt`, `al_placed_amount_alt`, `al_long_amount_alt` | `Calc_Alloc` | position, numeric joins; alternative-run columns |
| `ac_idx`, `ac_ix`, `ac_last_id`, `ac_plan_ix`, `ac_vendor_credits`, `ac_cv_n`, `ac_revenue_today` | `Calc_Account` | row, surrogate, latest aligned period, plan surrogate, excluded vendor credits, helpers |
| `ac_md_months`, `ac_md_fm`, `ac_md_plan_ix`, `ac_reprice_1`, `reprice_change_1` | `Calc_Account` | method D and re-pricing columns |
| `pl_idx`, `pl_ix`, `pl_md_n`, `pl_md_fixed_min`, `pl_md_fixed_max`, `pl_md_p`, `pl_md_shape`, `pl_md_usage` | `Calc_Plan` | plan surrogate and method D plan cells |
| `st_idx_row`, `st_month`, `st_storage`, `st_total`, `st_share`, `st_complete_idx` | `Calc_Storage` | storage rows by month; `st_n`, `first3_share`, `last3_share`, `storage_shift`, `uncategorized_share` are cells |
| `pilot_account_id`, `pilot_period_start`, `pilot_class`, `pilot_classified` | `Inputs_Pilot`, cell | pilot classification table and its count |
| `ck_ix`, `ck_rev`, `ck_cost`, `ck_neg`, `ck_in_map`, `ck_amt`, `ck_mapped_total`, `ck_mapped_placed`, `ck_mapped_not_placed` | `Check` | second-method columns and cells (F-10) |
| `chk_revenue_stated`, `chk_provider_stated`, `chk_cloud_stated`, `chk_capacity` | `Check` | stated-total and capacity checks |
| `label_declared_cost`, `book_billing_rows`, `book_periods`, `book_cost_rows`, `book_cost_valid_rows`, `alloc_alt_any` | `Calc_Book` | label text, counts, alternative-rule flag |
| `n_u`, `usage_p50`, `usage_p90`, `usage_p99`, `usage_p99_multiple` | `Calc_Book` | F-12 |
| `neg_count`, `neg_shortfall`, `neg_share_of_accounts`, `neg_share_of_revenue`, `neg_share_of_cost` | `Calc_Book` | F-14 |
| `st_n`, `conversion_rate` | `Calc_Book` | F-15, F-16 |
| `cu_vendor`, `cu_unit`, `cu_factor`, `cu_dup` | `Inputs_CostUnits` | the cost-unit table: one row per vendor in the cost export, unit `dollars` or `cents` (the analyst types these two), factor 1 or 0.01, a vendor listed twice (S1, F-02) |
| `cc_unit_ix`, `cc_factor`, `cc_unit_ok` | `Calc_Cost` | the cost row's vendor row in the unit table, its factor (0 when undeclared), and whether it has one |
| `credits_other_rows` | `Calc_Book` | vendor credit rows in a currency other than the book currency, counted and not summed (F-18) |
| `audit_slug`, `audit_date` | `Declaration` | method-log slug (no customer name) and audit date, entered by hand |
| `ac_credit_n`, `ac_credit_seq`, `ac_sort`, `ac_top_rank` | `Calc_Account` | vendor-credit rows and running count; tie-break order; top-N rank (F-18) |
| `oc_idx`, `oc_ix`, `oc_account`, `oc_code`, `oc_rows`, `oc_amount`, `oc_line` | `Out_Credits` | one row per account with vendor credits (F-18) |
| `top_n`, `top_n_share`, `credits_total`, `credits_rows`, `credits_unattributed`, `credits_by_account`, `keymap_entries`, `alloc_confirmed_n` | `Calc_Book` | readout outputs (F-18) |
| `ml_id`, `ml_ref`, `ml_date_slug`, `ml_step`, `ml_rule`, `ml_formula`, `ml_inputs`, `ml_judgement`, `ml_alternative`, `ml_sensitivity_pct`, `ml_basis_label` | `Out_MethodLog` | the method log, one row per formula and threshold (F-18) |
| `pv_rev_ix`, `pv_rev_amt`, `pv_cost_ix`, `pv_cost_amt`, `pv_rev`, `pv_direct`, `pv_ok`, `chk_pivot`, `chk_units`, `chk_credits`, `chk_failed`, `ck_factor` | `Check` | raw-row pivot and the other PK-122 checks (F-10) |


## 5. Formulas

Every entry gives the runbook step, the rule in words, the formula over named ranges, the method-log
fields it is logged under, and the planned function. Method-log fields are the runbook's:
ID (assigned at the audit, ML-001 onward), Date and audit slug, Step, Rule in words, Formula, Inputs,
Judgement call, Alternative considered, Sensitivity, Basis label, Time taken, Candidate software
function, Failure or surprise. Every entry is logged under at least Step, Rule in words, Formula,
Basis label and Candidate software function, and under Inputs wherever the inputs are not obvious from the
formula's named ranges (each named range is defined in section 4 with its sheet); entries with a
judgement are also logged under Judgement call and Alternative considered. Basis label is `declared_cost` for every revenue-less-cost
entry and `revenue-only` for the others.

Planned functions are pure, no I/O, Decimal to the cent, returning `{method, status, reasons, values}`
like `pricing/billing.py`. Formulas are element-wise over the named columns (filled down or dynamic
array). Percentile means nearest rank over numeric cells only: `SMALL(X, ROUNDUP(q/100*COUNT(X), 0))`,
which ignores blanks and text.

**Excel mechanics, verified in PK-118.** `tools/build_audit_workbook.py` generates the workbook from this spec,
and `tests/test_audit_workbook_known_answer.py` recalculates it in a real engine (Excel locally, LibreOffice in
CI) and compares it with `data/synthetic/cost-export/answer-key.json` per account and per period to the cent.
This spec is the reference: every formula body below is the formula the build writes (the build is checked
against it, not the other way round). Each mechanic has a planted row in the test fixture and a mutant build
that restores the original construction and must fail that row.

1. **Rank precision (C).** `COUNTIFS(x, ">" & v)` turns `v` into text at 15 significant digits. What was
   observed: in Excel, per-account cost ranks built that way still came out right on the planted ties, because
   Excel also reads the cells at 15 digits, so no per-account rank row proves C. The row that fails the original
   construction (in Excel and in LibreOffice) is the allocation tie: a 10,000,000.00 pool split 4:1:1 gives three
   mathematically equal remainders of 2/3 of a cent that carry float noise near 3e-8, so `COUNTIFS` orders them
   by the noise and gives the leftover cents to the wrong accounts. Ranks therefore never use a number-to-text
   criterion: `SUMPRODUCT` over the numbers, with a noise band (below, F-05). Limit: remainders closer than the
   band are treated as tied (driver sum above about 1e9).
2. **Same-row references inside array expressions (D).** An array expression over ranges of different lengths
   (key map, pool table, period or account list against the cost table) must reduce every same-row reference to
   one row with an explicit `@`. A bare named range pairs element `i` of one column with element `i` of the
   other, and the result is wrong without an error. The stored form of `@` is `_xlfn.SINGLE(name)`, which
   LibreOffice reads as `#NAME?`. Ruling (founder, PK-118 review): the substitute
   `INDEX(name, ROW() - ROW(INDEX(name, 1)) + 1)` meets the requirement for explicit `@`, because it reduces to
   the cell in the formula's own row, anchored to the first row of the range wherever the range starts. The
   generated workbook writes that form; `--excel-at` writes `_xlfn.SINGLE`, and a test proves the two builds give
   identical values in Excel. Every formula body below writes `@name` for it. Array expressions are single-cell
   array formulas. A table used in `MATCH(1, ...)` needs at least two rows (a one-row result is a scalar and
   `MATCH` rejects it), so the generator never sizes `KeyMap`, `AllocRules`, `Inputs_AccountMap`,
   `Inputs_Driver`, `Inputs_Customers`, `Inputs_Structure`, `Inputs_Pilot` or `Inputs_Credits` below two rows.
3. **Text keys (K).** `COUNTIFS`, `SUMIFS`, `MATCH` and `COUNTIF` treat `*`, `?` and `~` as wildcards, ignore
   case, read a text that looks like a number as a number, and reject a criterion over 255 characters.
   Customer keys are opaque, so every key comparison is exact and case-sensitive (`EXACT`), and every join is
   on a numeric surrogate: `rv_acct_ix` (row of the first exact match of the account in `Inputs_Revenue`),
   `cc_acct_ix`, `cc_map_row`, `cc_pool_ix`, `bp_id`, `bp_acct_ix`, `bp_plan_ix`, `ac_ix`, and `cc_idgrp` and
   `cc_rowgrp` for the hygiene identity. `bp_account`, `cc_account` and `cc_pool` are display text only.
   `cc_idkey` writes the dates as serial numbers instead of `TEXT(..., "yyyy-mm-dd")`, so it does not depend on
   the locale. A key that differs only by case is a different key, and a key that differs only after character
   255 is a different key.
4. **Tie-break order (collation).** Where cents or ranks tie, the order is by account code compared by ASCII
   codepoint, then by first appearance in `Inputs_Revenue` for two codes that are identical. The generator
   sizes the key from the longest account id: it writes ceil(longest / 7) windows `rv_k1` ... `rv_kN`, seven
   characters each, 7 bits per character, as one number per window (the empty template has 3, which covers 21
   characters). A code shorter than its windows counts 0 for the missing characters, so a prefix sorts first,
   as in Python's `str` ordering. `rv_acct_sort` is the resulting 1-based order. It does not use spreadsheet
   text `<`, whose collation differs between engines. This matches the answer key's "ties by id ascending" for
   ASCII codes of any length. The key is only exact for ASCII, and only if no two ids share a key, so two
   checks guard it. The generator raises an error before writing the file when an id has a code point above
   127 or when two distinct ids produce identical keys. In the workbook, `rv_key_bad` marks the first row of an
   account whose id is longer than the windows (a longer id pasted into a smaller build), has a code point above
   127, or shares its key, and `chk_idkeys` (part of `chk_all`) is FALSE when any row is marked. Re-run the
   generator with the full export to size the windows.
5. **Size.** Tested: 360 revenue rows, 766 cost rows, 31 accounts, 359 periods, two pools (718 allocation
   rows); a full recalculation took about 7 seconds in Excel (measured on the PK-118 build; PK-122 added the raw-row
   pivot and readout columns and did not re-measure, because Excel was not usable at the end of that task). ESTIMATE, not measured: the per-row
   `SUMPRODUCT` and `EXACT` scans grow roughly with the square of the row count, so about 10,000 cost rows is
   expected to take minutes. Re-run the known-answer test before relying on a larger book.

**Other changes made while building (each also in the PR body).**

- **Same-period conflicting and duplicate revenue lines (new sheet `Calc_Revenue`).** The text above says
  one row per invoice line, so two rows for the same account, start and end could not be told from two
  lines. A line is identified by account, start, end, `rev_line_type` and `rev_plan`. Identical copies are
  collapsed to the first (`rv_dup`, `rv_keep`); copies with the same identity and different amounts are a
  conflict (`rv_conflict`) and the whole period is `period_billing_conflict`, like `billing._clean_periods`.
  `bp_*` sums use only `rv_keep` lines and filter on `rev_period_end` as well as the start. The planted
  synthetic export has 360 billing rows and 359 unique periods because of this conflict.
- **Allocation base (F-05).** `al_driver_used` also requires the period to carry at least one direct cost
  row (`bp_has_direct`: a cost row placed `ok` with an account). The planted allocation variant does not
  allocate to an account with no cost rows, and this keeps the formula free of a circular reference through
  `bp_has_cost`. Consequence: allocation alone never makes a period scored, so an account whose only cost is
  allocated (for example storage only) is excluded as `period_no_cost_rows`.
- **Cost coverage (F-02).** `cost_cov_start` and `cost_cov_end` are taken over hygiene-ok cost rows that
  overlap some billing period (`cc_in_period`: the period starts on or before the row ends and ends on or
  after the row starts). A stray row that overlaps no billing period (the planted 2025-12-01 row) does not
  widen coverage or create an empty storage month. Overlap, not containment: a book billed on the 15th with a
  cost export by calendar month has no cost row inside any period, and a containment test would leave no
  coverage at all (every period `period_outside_cost_coverage`, storage trend `insufficient_data`). Such rows
  straddle their periods and are excluded as `cost_straddles_periods`, and a period with no other cost row is
  `period_no_cost_rows`.
- **Cost of an account excluded for currency (F-06).** A cost row placed in a period whose pre-flag is
  `period_currency_mismatch` carries that reason instead of `cost_outside_billing_periods`, so the cost
  disclosure matches the answer key (4 rows, 650.00 outside; 12 rows, 3,600.00 currency mismatch).
- **Straddle test (F-06).** `cost_straddles_periods` counts only billing periods that pass `bp_pre_ok`. A cost
  row for an account whose periods are all excluded (for example weekly billing) is
  `cost_outside_billing_periods`, as in the answer key.
- **Storage share (F-15)** is by calendar month of `cost_start`, including a row that runs into the next
  month, as the planted trend states.
- **Pilot classification (F-16)** is an input table `Inputs_Pilot` keyed by account and period start
  (`pilot_account_id`, `pilot_period_start`, `pilot_class`), not a hand-typed column. `pilot_share`,
  `arr_restated` show `not_provided` when nothing is classified.
- **ARR (F-16)** divides by `bp_n + (bp_n < 1)` so periods that are not whole months (`bp_n` 0) do not give
  `#DIV/0!` through a term that is multiplied by zero. `ac_cv_mean` is wrapped in `IFERROR`, and
  `ac_max_swing` tests the account's own swings, not the whole column.
- **Reconciliation tolerances (F-08, F-10).** `book_recon_ok` is `ROUND(book_recon_gap, 2) = 0` (the pool total
  is split in whole cents, so the gap is whole cents or zero). `chk_revenue` and `chk_cost` allow a half cent.
- **Declared tolerance default.** `p_recon_tolerance` is 0.01 in the generated `Params` sheet (the spec said set at
  Day 1).
- **`MINIFS` and `MAXIFS`** are written with the `_xlfn.` prefix in the file, or Excel reads them as unknown
  functions.
- **Stated-total checks** return `not_stated` when the customer gave no total, and `chk_all` accepts that.
- **Declaration.** The loader never invents a declaration: `decl_received` is FALSE unless the build is given
  both `--declared-on` and `--declared-role`.
- The `Selftest` sheet holds the ten F-01 rows through the same formula; `self_f01_ok` must be TRUE.
- **Built in PK-122 (each also in the PR body).** `Out_Credits` and `credits_by_account`; `top_n` and `top_n_share`;
  the `Out_MethodLog` sheet; the raw-row pivot cross-check `chk_pivot`; the per-vendor cost-unit table (`Inputs_CostUnits`, `chk_units`);
  `chk_all` on the send path (`readout_state` reads `checks_failed` when `chk_all` is FALSE). F-18 below has the
  formula bodies and the table that maps each template slot to its named range. Spec deviations: the PivotTable
  the spec promised on Day 12 is replaced by `chk_pivot` (an independent formula path, F-10), because openpyxl
  cannot write a PivotTable that both Excel and LibreOffice recalculate; and `cc_amount` and `ck_amt` multiply by
  the vendor's factor from the cost-unit table and round to 10 decimals, so a file in cents is read to the cent. The
  unit is per vendor, not per file, because a mixed export (one vendor in cents, another in dollars) has no single
  scale; a vendor with no declared unit reads as 0 and fails `chk_units`, so nothing is read at a guessed unit.

### F-00 Account to customer code (presentation only, Day 2)

- **Rule in words:** the customer code shown in the readout comes from an explicit table, never from a
  join of cost to customers.
- **Formula:** `ac_customer_code = IFERROR(INDEX(am_customer_code,MATCH(TRUE,EXACT(am_account_id,@ac_id),0)),@ac_id)    (single-cell array formula)`
- **Candidate software function:** `present_customer_codes` (proposed here, planned, PK-105 or PK-104
  presentation layer, not PK-102). Basis label `revenue-only`.

### F-01 Whole-month period test, identical to `billing._whole_months` (R5, B3; Day 2)

- **Rule in words:** a period counts when it is exactly N whole calendar months, end inclusive, for any
  billing day (anchor) from the start day to 31 that clamps to the start. A sub billed on the 31st runs
  Jan 31 to Feb 27, Feb 28 to Mar 30, Mar 31 to Apr 29.
- **Formula:**

```
bp_nxt = @bp_end+1
bp_n = (YEAR(@bp_nxt)-YEAR(@bp_start))*12+MONTH(@bp_nxt)-MONTH(@bp_start)
bp_eom_s = DAY(EOMONTH(@bp_start,0))
bp_eom_n = DAY(EOMONTH(@bp_nxt,0))
bp_whole = AND(@bp_n>=1,IF(DAY(@bp_start)<@bp_eom_s,MIN(DAY(@bp_start),@bp_eom_n)=DAY(@bp_nxt),IF(DAY(@bp_nxt)=@bp_eom_n,TRUE,DAY(@bp_nxt)>=DAY(@bp_start))))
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
  Jan 7 FALSE, Jan 1 to Feb 27 FALSE. All ten are run in the `Selftest` sheet by the PK-118 test and read TRUE in Excel.
- **Inputs:** `bp_start`, `bp_end` (from `rev_period_start`, `rev_period_end`).
- **Judgement call:** none; the rule is fixed by `billing.py` (alternative considered: pro-rating by
  days, rejected, R5).
- **Candidate software function:** reuse `billing._whole_months` read-only (design doc section 3.1);
  `align_periods` (proposed here, planned, PK-102) wraps it. Basis label `revenue-only`.

### F-02 Cost hygiene, two checks before any attribution (Day 3)

- **Rule in words:** each cost row is read as it came. Missing dates, blank, unparseable and negative
  amounts, conflicts and duplicates are flagged and excluded with a reason and their dollars. The first
  copy of a duplicate is kept; the rest are counted. Rows with the same identity but a different amount
  are a conflict and every copy is excluded. A blank key is part of the identity like any other field.
  Conflict and duplicate tests count only rows that passed the first four checks, so a bad row never
  makes a good row a conflict.
- **Formula:**

```
cc_cur = UPPER(@cost_currency)
cc_month = IFERROR(DATE(YEAR(@cost_start),MONTH(@cost_start),1),0)
cc_one_month = IFERROR(DATE(YEAR(@cost_end),MONTH(@cost_end),1)=@cc_month,FALSE)
cc_in_period = COUNTIFS(bp_start,"<="&@cost_end,bp_end,">="&@cost_start)>0
cc_parses = AND(@cost_amount<>"",ISERROR(SEARCH(",",@cost_amount)),ISERROR(SEARCH("$",@cost_amount)),ISNUMBER(VALUE(@cost_amount)))
cu_factor = IF(@cu_unit="dollars",1,IF(@cu_unit="cents",0.01,""))
cu_dup = AND(@cu_vendor<>"",SUMPRODUCT(--EXACT(cu_vendor,@cu_vendor))>1)
cc_unit_ix = IFERROR(MATCH(TRUE,EXACT(cu_vendor,@cost_vendor),0),0)    (single-cell array formula)
cc_factor = IF(@cc_unit_ix=0,0,IF(ISNUMBER(INDEX(cu_factor,@cc_unit_ix)),INDEX(cu_factor,@cc_unit_ix),0))
cc_unit_ok = @cc_factor>0
cc_amount = IF(@cc_parses,ROUND(VALUE(@cost_amount)*@cc_factor,10),0)
cc_idkey = @cost_vendor&"|"&@cost_category&"|"&@cost_line&"|"&@customer_key&"|"&@customer_key_type&"|"&@cost_start&"|"&@cost_end&"|"&@cc_cur
cc_rowkey = @cc_idkey&"|"&TEXT(@cc_amount,"0.0000000000")
cc_idgrp = IFERROR(MATCH(TRUE,EXACT(cc_idkey,@cc_idkey),0),0)    (single-cell array formula)
cc_rowgrp = IFERROR(MATCH(TRUE,EXACT(cc_rowkey,@cc_rowkey),0),0)    (single-cell array formula)
cc_pre_flag = IF(OR(@cost_start="",@cost_end="",@cost_end<@cost_start),"cost_missing_date",IF(@cost_amount="","cost_blank_amount",IF(NOT(@cc_parses),"cost_unparseable_amount",IF(@cc_amount<0,"cost_negative_amount","ok"))))
cc_pre_ok = @cc_pre_flag="ok"
cc_hy_flag = IF(NOT(@cc_pre_ok),@cc_pre_flag,IF(COUNTIFS(cc_idgrp,@cc_idgrp,cc_pre_ok,TRUE)>COUNTIFS(cc_rowgrp,@cc_rowgrp,cc_pre_ok,TRUE),"cost_conflict",IF(COUNTIFS(cc_rowgrp,@cc_rowgrp,cost_row_id,"<"&@cost_row_id,cc_pre_ok,TRUE)>0,"cost_duplicate_collapsed","ok")))
cc_hy_ok = @cc_hy_flag="ok"
cost_cov_start = MINIFS(cost_start,cc_hy_ok,TRUE,cc_in_period,TRUE)
cost_cov_end = MAXIFS(cost_end,cc_hy_ok,TRUE,cc_in_period,TRUE)
ac_vendor_credits = SUMIFS(cc_amount,cc_hy_flag,"cost_negative_amount",cc_cur,book_currency,cc_acct_ix,@ac_ix)
```

  Negative cost lines (vendor credits) are excluded as `cost_negative_amount` until the customer confirms
  credits are in scope. They are disclosed by account in `ac_vendor_credits` (M5) and listed in `Out_Credits` (F-18). Excluded credits
  would raise an account's result if included.
  **Cost units (S1).** The amount is multiplied by its vendor's factor from the cost-unit table `Inputs_CostUnits`
  (`cu_vendor`, `cu_unit` typed by the analyst from the customer's dictionary; `cu_factor` is 1 for `dollars`, 0.01 for
  `cents`). Vendor names are matched exactly and case-sensitively. A vendor with no row, a blank or unknown unit reads
  as factor 0 (the amount reads 0, never a guess), and `chk_units` (F-10) fails; so does a vendor listed twice
  (`cu_dup`). `cc_amount` rounds to 10 decimals so a cents file reads to the cent.
- **Judgement call:** credits out of scope; alternative considered: netting credits against cost,
  rejected for v1.
- **Candidate software function:** `clean_cost_rows` (proposed here, planned, PK-102; PK-101 owns the
  loader side). Basis label `declared_cost`.

### F-03 Book currency from billing rows only (M1; Day 1)

- **Rule in words:** the book currency is the billing currency with the most billing-ok periods. It is
  fixed before alignment, so it does not depend on cost or on `bp_aligned`.
- **Formula:**

```
bp_cur_first = AND(@bp_currency<>"",IFERROR(MATCH(@bp_currency,bp_currency,0)=@bp_id,FALSE))
bp_cur_seq = IF(@bp_cur_first,COUNTIF(RUN(bp_cur_first),TRUE),"")
cur_code = IFERROR(INDEX(bp_currency,MATCH(@cur_idx,bp_cur_seq,0)),"")
cur_count = IF(@cur_code="",0,COUNTIFS(bp_currency,@cur_code,bp_billing_ok,TRUE))
bp_billing_ok = AND(@bp_overlap_n<=1,NOT(@bp_same_conflict),NOT(@bp_inv_blank),NOT(@bp_invalid),NOT(@bp_cur_mixed),@bp_whole)
book_currency = IF(COUNTIF(cur_count,MAX(cur_count))>1,"currency_tie",INDEX(cur_code,MATCH(MAX(cur_count),cur_count,0)))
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
map_valid = AND(@map_customer_key<>"",SUMPRODUCT(EXACT(map_customer_key_type,@map_customer_key_type)*EXACT(map_customer_key,@map_customer_key)*(1-EXACT(map_source_record_id,@map_source_record_id)))=0)    (single-cell array formula)
cc_map_row = IF(OR(NOT(decl_received),@customer_key=""),0,IFERROR(MATCH(1,EXACT(map_customer_key_type,@customer_key_type)*EXACT(map_customer_key,@customer_key)*map_valid,0),0))    (single-cell array formula)
cc_acct_ix = IF(OR(NOT(decl_received),@customer_key=""),0,IF(@customer_key_type="source_record_id",IFERROR(MATCH(TRUE,EXACT(rev_account_id,@customer_key),0),0),IF(@cc_map_row=0,0,IFERROR(MATCH(TRUE,EXACT(rev_account_id,INDEX(map_source_record_id,@cc_map_row)),0),0))))    (single-cell array formula)
cc_account = IF(@cc_acct_ix=0,"",INDEX(rev_account_id,@cc_acct_ix))
cc_key_mapped = AND(decl_received,@customer_key<>"",OR(AND(@customer_key_type="source_record_id",@cc_acct_ix>0),@cc_map_row>0))
cc_attribution = IF(@cc_acct_ix>0,"direct",IF(AND(@cc_pool_ix>0,@cc_one_month,SUMIFS(al_driver_used,al_pool_ix,@cc_pool_ix,al_month,@cc_month)>0),"allocated","not_attributable"))
cc_unalloc_reason = IF(@cc_class<>"unallocated","",IF(@cc_key_mapped,"account_has_no_billing_rows",IF(@cc_pool_ix>0,"pool_driver_missing",IF(@customer_key<>"","key_not_in_map","shared_cost_no_confirmed_rule"))))
```

  Rules inside the formula: a map row with a blank key is invalid (`map_valid` FALSE); a key that maps
  to two accounts is invalid, and while any invalid row exists the map is refused and the customer
  corrects it; identical duplicate map rows are harmless; a blank cost key is shared cost; a key with no
  entry, or whose account has no billing rows, is `not_attributable`; an allocated row needs a confirmed
  pool whose driver sums above 0 for its month (F-05). A key that is mapped (`cc_key_mapped`) never goes
  through a pool, so mapped cost is either direct, excluded with a reason, or unallocated with reason
  `account_has_no_billing_rows`. **Declaration gate:** if `decl_received` is FALSE, `cc_key_mapped`,
  `cc_account` and `cc_pool` are all blank/FALSE, so nothing is attributed and no allocation exists; F-06,
  F-09 and F-14 are gated on the same cell, so no account-level figure of any kind exists (ADR-006, ADR-007).
- **Judgement call:** none by us; coverage is set by the customer's own map. Alternative considered:
  fuzzy matching by name, rejected (ADR-007).
- **Candidate software function:** `attribute_cost` (proposed here, planned, PK-102). PK-101
  (`pricing/ingest.py`, `cost_export`) loads the file, the declaration and the map. Basis label
  `declared_cost`.

### F-05 Pool membership and exact-cent allocation (M8, B1, B2; Day 3)

- **Rule in words:** only a pool the customer confirmed gets a rule, and only declared, unmapped or
  shared cost is in a pool. A pool row is split across the account-periods whose `period_start` falls in
  the row's calendar month, in proportion to the rule's driver. **Pool cost is allocated only to billing
  periods of exactly one month (`bp_n` = 1).** An account whose period is longer than one month still has
  its share computed, and that share goes to the unallocated line with reason
  `pool_cost_period_not_monthly`, counted and disclosed; it is never placed in that account. A
  pool-month whose driver sums to 0 is not attributable (`pool_driver_missing`). A pool row in a calendar
  month with no billing period at all is a counted exclusion `cost_outside_billing_periods`, the same
  treatment as direct cost from a month with no billing period (F-06). Allocated cents sum to the pool
  total exactly.
- **Formula:**

```
cc_pool_ix = IF(OR(NOT(decl_received),@cc_key_mapped),0,IFERROR(MATCH(1,(alloc_confirmed=TRUE)*(((alloc_pool_category="")+EXACT(alloc_pool_category,@cost_category))>0)*(((alloc_pool_vendor="")+EXACT(alloc_pool_vendor,@cost_vendor))>0)*(((alloc_pool_line="")+EXACT(alloc_pool_line,@cost_line))>0),0),0))    (single-cell array formula)
cc_pool = IF(@cc_pool_ix=0,"",INDEX(alloc_pool_id,@cc_pool_ix))
al_row = ROW()-1
al_pool_ix = INT((@al_row-1)/ROWS(bp_id))+1
al_bp_id = MOD(@al_row-1,ROWS(bp_id))+1
al_pool = INDEX(alloc_pool_id,@al_pool_ix)
al_account = INDEX(bp_account,@al_bp_id)
al_acct_ix = INDEX(bp_acct_ix,@al_bp_id)
al_acct_sort = INDEX(rv_acct_sort,@al_acct_ix)
al_month = INDEX(bp_month,@al_bp_id)
al_currency = INDEX(bp_currency,@al_bp_id)
al_n = INDEX(bp_n,@al_bp_id)
al_pool_total = SUMIFS(cc_amount,cc_pool_ix,@al_pool_ix,cc_month,@al_month,cc_hy_ok,TRUE,cc_one_month,TRUE,cc_cur,@al_currency,cc_acct_ix,0)
al_rule = IF(INDEX(alloc_confirmed,@al_pool_ix)=TRUE,INDEX(alloc_rule_id,@al_pool_ix),"")
al_driver = IF(@al_rule="",0,IF(@al_rule="proportional_to_usage_units",INDEX(bp_units,@al_bp_id),IF(@al_rule="proportional_to_customer_driver",INDEX(bp_cdrv,@al_bp_id),INDEX(bp_revenue,@al_bp_id))))
al_driver_used = IF(AND(@al_rule<>"",INDEX(bp_pre_ok,@al_bp_id),INDEX(bp_has_direct,@al_bp_id),@al_driver>0),@al_driver,0)
al_driver_sum = SUMIFS(al_driver_used,al_pool_ix,@al_pool_ix,al_month,@al_month)
al_raw_cents = IF(@al_driver_sum=0,0,ROUND(@al_pool_total*100,0)*@al_driver_used/@al_driver_sum)
al_floor_cents = ROUNDDOWN(@al_raw_cents,0)
al_rem = @al_raw_cents-@al_floor_cents
al_left_cents = ROUND(@al_pool_total*100,0)-SUMIFS(al_floor_cents,al_pool_ix,@al_pool_ix,al_month,@al_month)
al_rank = SUMPRODUCT((al_pool_ix=@al_pool_ix)*(al_month=@al_month)*(((al_rem-@al_rem)>(0.000000001+0.000000000000001*ROUND(@al_pool_total*100,0)))+(ABS(al_rem-@al_rem)<=(0.000000001+0.000000000000001*ROUND(@al_pool_total*100,0)))*(al_acct_sort<@al_acct_sort)))+1
al_amount = (@al_floor_cents+IF(AND(@al_driver_used>0,@al_rank<=@al_left_cents),1,0))/100
al_placed_amount = IF(@al_n=1,@al_amount,0)
al_long_amount = IF(@al_n>1,@al_amount,0)
al_rule_alt = IF(INDEX(alloc_alt_confirmed,@al_pool_ix)=TRUE,INDEX(alloc_alt_rule_id,@al_pool_ix),"")
al_driver_alt = IF(@al_rule_alt="",0,IF(@al_rule_alt="proportional_to_usage_units",INDEX(bp_units,@al_bp_id),IF(@al_rule_alt="proportional_to_customer_driver",INDEX(bp_cdrv,@al_bp_id),INDEX(bp_revenue,@al_bp_id))))
al_driver_used_alt = IF(AND(@al_rule_alt<>"",INDEX(bp_pre_ok,@al_bp_id),INDEX(bp_has_direct,@al_bp_id),@al_driver_alt>0),@al_driver_alt,0)
al_driver_sum_alt = SUMIFS(al_driver_used_alt,al_pool_ix,@al_pool_ix,al_month,@al_month)
al_raw_cents_alt = IF(@al_driver_sum_alt=0,0,ROUND(@al_pool_total*100,0)*@al_driver_used_alt/@al_driver_sum_alt)
al_floor_cents_alt = ROUNDDOWN(@al_raw_cents_alt,0)
al_rem_alt = @al_raw_cents_alt-@al_floor_cents_alt
al_left_cents_alt = ROUND(@al_pool_total*100,0)-SUMIFS(al_floor_cents_alt,al_pool_ix,@al_pool_ix,al_month,@al_month)
al_rank_alt = SUMPRODUCT((al_pool_ix=@al_pool_ix)*(al_month=@al_month)*(((al_rem_alt-@al_rem_alt)>(0.000000001+0.000000000000001*ROUND(@al_pool_total*100,0)))+(ABS(al_rem_alt-@al_rem_alt)<=(0.000000001+0.000000000000001*ROUND(@al_pool_total*100,0)))*(al_acct_sort<@al_acct_sort)))+1
al_amount_alt = (@al_floor_cents_alt+IF(AND(@al_driver_used_alt>0,@al_rank_alt<=@al_left_cents_alt),1,0))/100
al_placed_amount_alt = IF(@al_n=1,@al_amount_alt,0)
al_long_amount_alt = IF(@al_n>1,@al_amount_alt,0)
rv_k1 = SUMPRODUCT(IFERROR(UNICODE(MID(@rev_account_id,{1;2;3;4;5;6;7},1)),0)*128^{6;5;4;3;2;1;0})    (single-cell array formula)
rv_k2 = SUMPRODUCT(IFERROR(UNICODE(MID(@rev_account_id,{8;9;10;11;12;13;14},1)),0)*128^{6;5;4;3;2;1;0})    (single-cell array formula)
rv_k3 = SUMPRODUCT(IFERROR(UNICODE(MID(@rev_account_id,{15;16;17;18;19;20;21},1)),0)*128^{6;5;4;3;2;1;0})    (single-cell array formula)
rv_acct_sort = IF(@rv_acct_first,SUMPRODUCT(rv_acct_first*((rv_k1<@rv_k1)+(rv_k1=@rv_k1)*((rv_k2<@rv_k2)+(rv_k2=@rv_k2)*((rv_k3<@rv_k3)+(rv_k3=@rv_k3)*(rv_acct_ix<@rv_acct_ix)))))+1,"")
rv_key_bad = AND(@rv_acct_first,OR(LEN(@rev_account_id)>21,SUMPRODUCT(--(IFERROR(UNICODE(MID(@rev_account_id,{1;2;3;4;5;6;7;8;9;10;11;12;13;14;15;16;17;18;19;20;21},1)),0)>127))>0,SUMPRODUCT(rv_acct_first*(rv_k1=@rv_k1)*(rv_k2=@rv_k2)*(rv_k3=@rv_k3))>1))    (single-cell array formula)
bp_alloc_cost = SUMIFS(al_placed_amount,al_bp_id,@bp_id)
bp_alloc_cost_alt = SUMIFS(al_placed_amount_alt,al_bp_id,@bp_id)
```

  `al_currency` is the period's billing currency. The method C driver is `bp_cdrv =
  SUMPRODUCT(EXACT(drv_account_id, @bp_account) * (drv_month = @bp_month) * drv_amount)`. A blank driver gets no share and
  is counted. `proportional_to_invoiced_amount` gives every account the same result on a pool by
  construction, is never a default, and is used only when the customer confirms it by id; the readout
  says so. Every allocated row is labelled "allocated". The alternative run repeats the block with
  `alloc_alt_rule_id`, into `al_placed_amount_alt` and `bp_alloc_cost_alt`, with the same one-month
  rule.
- **Judgement call:** the rule for each pool (customer-confirmed, F12). The pool-month convention
  (calendar month of `cost_start` against the month of `bp_start`) and the one-month rule are fixed by
  the founder ruling and logged. Alternative considered: no rule, which leaves the pool unallocated.
- **Candidate software function:** `allocate_pool` (proposed here, planned, PK-102; design doc section
  2.4). Basis label `declared_cost`.

### F-06 Period eligibility, cost placement and class (B1, B2, B3; Day 2, Day 3)

- **Rule in words:** a billing period is scored only if it passes the design doc section 3.1 conditions in
  order, with the cost-row count tested last. A cost row is placed in an account-period only when its
  whole range lies inside a period that passes the earlier conditions; otherwise it is a counted
  exclusion with a reason. Scoring accepts direct or allocated cost.
- **Formula:**

```
rv_row = ROW()-1
rv_valid = AND(@rev_account_id<>"",ISNUMBER(@rev_period_start),ISNUMBER(@rev_period_end),@rev_period_end>=@rev_period_start)
rv_cur = UPPER(@rev_currency)
rv_acct_ix = IF(@rev_account_id="",0,IFERROR(MATCH(TRUE,EXACT(rev_account_id,@rev_account_id),0),0))    (single-cell array formula)
rv_acct_first = AND(@rv_acct_ix>0,@rv_acct_ix=@rv_row)
rv_acct_seq = IF(@rv_acct_first,COUNTIF(RUN(rv_acct_first),TRUE),"")
rv_plan_ix = IF(@rev_plan="",0,IFERROR(MATCH(TRUE,EXACT(rev_plan,@rev_plan),0),0))    (single-cell array formula)
rv_plan_first = AND(@rv_plan_ix>0,@rv_plan_ix=@rv_row)
rv_plan_seq = IF(@rv_plan_first,COUNTIF(RUN(rv_plan_first),TRUE),"")
rv_period_first = AND(@rv_valid,COUNTIFS(rv_acct_ix,@rv_acct_ix,rev_period_start,@rev_period_start,rev_period_end,@rev_period_end,rv_valid,TRUE,rv_row,"<"&@rv_row)=0)
rv_period_seq = IF(@rv_period_first,COUNTIF(RUN(rv_period_first),TRUE),"")
rv_idkey = @rv_acct_ix&"|"&@rev_period_start&"|"&@rev_period_end&"|"&@rev_line_type&"|"&@rv_plan_ix
rv_rowkey = @rv_idkey&"|"&@rv_cur&"|"&@rev_list_amount&"|"&@rev_invoiced_amount&"|"&@rev_discount_amount&"|"&@rev_credit_amount&"|"&@rev_usage_units&"|"&@rev_usage_amount&"|"&@rev_committed_amount
rv_line_grp = IFERROR(MATCH(TRUE,EXACT(rv_idkey,@rv_idkey),0),0)    (single-cell array formula)
rv_row_grp = IFERROR(MATCH(TRUE,EXACT(rv_rowkey,@rv_rowkey),0),0)    (single-cell array formula)
rv_conflict = AND(@rv_valid,COUNTIFS(rv_line_grp,@rv_line_grp,rv_valid,TRUE)>COUNTIFS(rv_row_grp,@rv_row_grp,rv_valid,TRUE))
rv_dup = AND(@rv_valid,COUNTIFS(rv_row_grp,@rv_row_grp,rv_row,"<"&@rv_row,rv_valid,TRUE)>0)
rv_keep = AND(@rv_valid,NOT(@rv_dup))
cur_idx = ROW()-1
cost_row_id = ROW()-1
cc_period_start = IF(@cc_acct_ix=0,0,MAXIFS(bp_start,bp_acct_ix,@cc_acct_ix,bp_start,"<="&@cost_start,bp_end,">="&@cost_end))
cc_period_id = IF(@cc_period_start=0,0,MAXIFS(bp_id,bp_acct_ix,@cc_acct_ix,bp_start,@cc_period_start,bp_end,">="&@cost_end))
cc_period_key = IF(@cc_period_id=0,"",INDEX(bp_key,@cc_period_id))
cc_flag = IF(@cc_hy_flag<>"ok",@cc_hy_flag,IF(@cc_cur<>book_currency,"cost_currency_not_book",IF(@cc_pool_ix>0,IF(NOT(@cc_one_month),"cost_straddles_periods",IF(COUNTIFS(bp_month,@cc_month)=0,"cost_outside_billing_periods","ok")),IF(@cc_acct_ix=0,"ok",IF(@cc_period_id=0,IF(COUNTIFS(bp_acct_ix,@cc_acct_ix,bp_start,"<="&@cost_end,bp_end,">="&@cost_start,bp_pre_ok,TRUE)>0,"cost_straddles_periods","cost_outside_billing_periods"),IF(INDEX(bp_pre_ok,@cc_period_id),"ok",IF(INDEX(bp_pre_flag,@cc_period_id)="period_currency_mismatch","period_currency_mismatch","cost_outside_billing_periods")))))))
cc_class = IF(@cc_hy_flag<>"ok","hygiene_excluded",IF(@cc_flag<>"ok","excluded",IF(@cc_attribution="not_attributable","unallocated","in_customer_period")))
bp_id = ROW()-1
bp_src = IFERROR(MATCH(@bp_id,rv_period_seq,0),0)
bp_acct_ix = IF(@bp_src=0,0,INDEX(rv_acct_ix,@bp_src))
bp_account = IF(@bp_src=0,"",INDEX(rev_account_id,@bp_src))
bp_start = IF(@bp_src=0,0,INDEX(rev_period_start,@bp_src))
bp_end = IF(@bp_src=0,0,INDEX(rev_period_end,@bp_src))
bp_key = @bp_account&"|"&TEXT(@bp_start,"yyyy-mm-dd")
bp_month = DATE(YEAR(@bp_start),MONTH(@bp_start),1)
bp_currency = IF(@bp_src=0,"",INDEX(rv_cur,@bp_src))
bp_cur_mixed = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rv_cur,"<>"&@bp_currency)>0
bp_lines = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_inv_blank = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_invoiced_amount,"")>0
bp_same_conflict = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_conflict,TRUE)>0
bp_invoiced = SUMIFS(rev_invoiced_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_discount = SUMIFS(rev_discount_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_credit = SUMIFS(rev_credit_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_list = SUMIFS(rev_list_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_units = SUMIFS(rev_usage_units,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_usage_amount = SUMIFS(rev_usage_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_units_present = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_usage_units,"<>")>0
bp_usage_present = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_usage_amount,"<>")>0
bp_recurring_fee = SUMIFS(rev_invoiced_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_line_type,"recurring")
bp_plan_ix = IF(@bp_src=0,0,IFERROR(INDEX(rv_plan_ix,MATCH(1,(rv_acct_ix=@bp_acct_ix)*(rev_period_start=@bp_start)*(rev_period_end=@bp_end)*(rev_line_type="recurring")*rv_keep,0)),INDEX(rv_plan_ix,@bp_src)))    (single-cell array formula)
bp_plan = IF(@bp_plan_ix=0,"",INDEX(rev_plan,@bp_plan_ix))
bp_min_line = MINIFS(rev_invoiced_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE)
bp_list_present = COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_list_amount,"<>")=@bp_lines
bp_invalid = OR(@bp_invoiced<0,@bp_min_line<0,@bp_discount<0,@bp_credit<0,AND(@bp_list_present,@bp_list<@bp_invoiced+@bp_discount+@bp_credit))
bp_overlap_n = COUNTIFS(bp_acct_ix,@bp_acct_ix,bp_start,"<="&@bp_end,bp_end,">="&@bp_start)
bp_cdrv = SUMPRODUCT(EXACT(drv_account_id,@bp_account)*(drv_month=@bp_month)*drv_amount)
bp_pre_flag = IF(OR(@bp_overlap_n>1,@bp_same_conflict),"period_billing_conflict",IF(@bp_inv_blank,"revenue_blank",IF(@bp_invalid,"invalid_money_value",IF(NOT(@bp_whole),"period_not_whole_months",IF(OR(@bp_start<cost_cov_start,@bp_end>cost_cov_end),"period_outside_cost_coverage",IF(OR(@bp_currency<>book_currency,@bp_cur_mixed),"period_currency_mismatch","ok"))))))
bp_pre_ok = @bp_pre_flag="ok"
bp_has_direct = COUNTIFS(cc_period_id,@bp_id,cc_flag,"ok",cc_acct_ix,">0")>0
bp_has_cost = ((COUNTIFS(cc_period_id,@bp_id,cc_class,"in_customer_period")>0)+(COUNTIFS(al_bp_id,@bp_id,al_placed_amount,">0")>0))>0
bp_flag = IF(@bp_pre_flag<>"ok",@bp_pre_flag,IF(@bp_has_cost,"ok","period_no_cost_rows"))
bp_aligned = AND(decl_received,@bp_flag="ok")
bp_be_use = AND(@bp_aligned,@bp_units_present,@bp_usage_present)
bp_direct_cost = SUMIFS(cc_amount,cc_period_id,@bp_id,cc_class,"in_customer_period",cc_attribution,"direct")
```

  A cost row that straddles two billing periods is excluded and counted with its dollars; it is not split
  by days and not assigned to the larger half. The pool test comes first in `cc_flag`, so a pool row
  that crosses a calendar month is reported as `cost_straddles_periods`, not hidden behind the
  attribution. **Months with no billing period are treated alike for direct and pool cost: a counted
  exclusion `cost_outside_billing_periods`, with its dollars.** Shared cost with no confirmed pool has no
  allocation target, so it stays in the unallocated line whatever the month. A mapped key whose account
  has no billing rows never reaches `direct` (F-04), so its cost is unallocated with reason
  `account_has_no_billing_rows`. A pool-month whose driver sums to 0 is `not_attributable` (F-04), reason
  `pool_driver_missing`.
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
bp_revenue = SUMIFS(rev_invoiced_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_line_type,"<>one_time",rev_line_type,"<>setup")
bp_one_time = SUMIFS(rev_invoiced_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_line_type,"one_time")+SUMIFS(rev_invoiced_amount,rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE,rev_line_type,"setup")
bp_attributed_cost = @bp_direct_cost+@bp_alloc_cost
bp_result = IF(AND(decl_received,@bp_aligned),@bp_revenue-@bp_attributed_cost,"no result")
bp_result_num = IF(@bp_aligned,@bp_revenue-@bp_attributed_cost,0)
bp_result_pct = IF(NOT(@bp_aligned),"",IF(@bp_revenue>0,ROUND(@bp_result_num/@bp_revenue,4),"zero_revenue"))
bp_alloc_share = IF(@bp_attributed_cost=0,"",@bp_alloc_cost/@bp_attributed_cost)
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
book_billing_rows = COUNTIF(rv_valid,TRUE)
book_periods = ROWS(bp_id)
book_cost_rows = ROWS(cost_row_id)
book_cost_valid_rows = COUNTIF(cc_hy_ok,TRUE)
book_valid_cost = SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency)
book_placed_direct = SUM(bp_direct_cost)
book_placed_alloc = SUM(al_placed_amount)
book_unalloc_pool_longperiod = SUM(al_long_amount)
book_unalloc_cost = SUMIFS(cc_amount,cc_class,"unallocated",cc_cur,book_currency)+book_unalloc_pool_longperiod
book_excluded_cost = SUMIFS(cc_amount,cc_class,"excluded",cc_hy_ok,TRUE,cc_cur,book_currency)
book_recon_gap = book_valid_cost-(book_placed_direct+book_placed_alloc+book_unalloc_cost+book_excluded_cost)
book_recon_ok = ROUND(book_recon_gap,2)=0
book_unalloc_share = IF(book_valid_cost=0,"",book_unalloc_cost/book_valid_cost)
book_alloc_share = IF(book_valid_cost=0,"",book_placed_alloc/book_valid_cost)
book_attr_coverage = IF(book_valid_cost=0,"",(book_placed_direct+book_placed_alloc)/book_valid_cost)
readout_state = IF(NOT(chk_all),"checks_failed",IF(NOT(decl_received),"cost_basis_not_declared",IF(book_unalloc_share>p_unalloc_cap,"upper_bound","ready")))
```

  The one reconciliation tolerance is half a cent per allocated pool-month (the pool total is rounded to
  the cent before it is split), and exactly zero when no pool is allocated. The template states the same
  tolerance. A failed reconciliation blocks the readout until the gap is explained. Hygiene exclusions
  (`cc_hy_flag` other than ok) and `cost_currency_not_book` rows are listed by reason and by currency
  with their dollars; the first are outside `book_valid_cost`. The unallocated line is listed by
  `cc_unalloc_reason`, with `pool_cost_period_not_monthly` shown as its own reason. The disclosure block
  prints the lines separately: placed direct, placed allocated, unallocated, excluded.
  The stated-totals tolerance `p_recon_tolerance` (F-10) is a different test, on the customer's own
  numbers. **Send path:** `readout_state` reads `checks_failed` whenever `chk_all` (F-10) is FALSE. It is tested
  first, before the declaration test, so a failure the declaration cannot excuse (an id-key, revenue or unit failure)
  is not hidden by the refusal readout; the cost-side checks that cannot apply without the declaration
  (`chk_keymap_dest`, `chk_headline`) read TRUE in that state, so the refusal readout can pass the gate. `chk_all` does not depend on `readout_state`, so there is no
  circular reference. A book in `checks_failed` is not sent. `chk_all` is wrapped in `IFERROR(..., FALSE)`, so a check that cannot be
  computed (an error value) reads as failed and the state is still `checks_failed`, not an error.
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
ac_idx = ROW()-1
ac_ix = IFERROR(MATCH(@ac_idx,rv_acct_seq,0),0)
ac_id = IF(@ac_ix=0,"",INDEX(rev_account_id,@ac_ix))
ac_periods = COUNTIFS(bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_months = SUMIFS(bp_n,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_revenue = SUMIFS(bp_revenue,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_direct_cost = SUMIFS(bp_direct_cost,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_alloc_cost = SUMIFS(bp_alloc_cost,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_attributed_cost = @ac_direct_cost+@ac_alloc_cost
ac_result = @ac_revenue-@ac_attributed_cost
ac_result_pct = IF(@ac_revenue>0,ROUND(@ac_result/@ac_revenue,4),"zero_revenue")
ac_confidence = IF(@ac_alloc_cost>0,"allocated","direct")
ac_band = IF(@ac_periods=0,"not_scored",IF(@ac_result<0,"negative",IF(@ac_revenue=0,"not_scored",IF(@ac_result_pct<=p_band_thin_max,"thin","healthy"))))
ac_last_start = MAXIFS(bp_start,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_last_id = IF(@ac_periods=0,0,MAXIFS(bp_id,bp_acct_ix,@ac_ix,bp_start,@ac_last_start,bp_aligned,TRUE))
ac_plan_ix = IF(@ac_last_id=0,0,INDEX(bp_plan_ix,@ac_last_id))
ac_plan = IF(@ac_plan_ix=0,"",INDEX(rev_plan,@ac_plan_ix))
win_start = MINIFS(bp_start,bp_aligned,TRUE)
win_end = MAXIFS(bp_end,bp_aligned,TRUE)
recent_start = EDATE(DATE(YEAR(win_end),MONTH(win_end),1),-2)
ac_a3_amount = (SUMPRODUCT(EXACT(crn_account_id,@ac_id)*(crn_note_type="refund")*(crn_date>=win_start)*(crn_date<=win_end)*crn_amount)+SUMPRODUCT(EXACT(crn_account_id,@ac_id)*(crn_note_type="credit_note_unapplied")*(crn_date>=win_start)*(crn_date<=win_end)*crn_amount))
ac_a3_applied = SUMPRODUCT(EXACT(crn_account_id,@ac_id)*(crn_note_type="credit_note_applied")*(crn_date>=win_start)*(crn_date<=win_end)*crn_amount)
ac_a3_flag = @ac_a3_amount>0
ac_revenue_less_a3 = @ac_revenue-@ac_a3_amount
book_scored = COUNTIF(ac_periods,">0")
book_revenue = SUMIFS(ac_revenue,ac_periods,">0")
book_attributed_cost = SUMIFS(ac_attributed_cost,ac_periods,">0")
book_result = book_revenue-book_attributed_cost
book_result_pct = IF(book_scored>=p_min_accounts,IF(book_revenue>0,book_result/book_revenue,"zero_revenue"),"totals only")
label_declared_cost = "contribution margin, customer-supplied cost basis"
```

  The book percentage is pooled (sum of results over sum of revenue), not a mean of ratios.
  **Declaration gate (A):** every `ac_*` and `book_*` figure above sums `bp_aligned`, which is FALSE
  throughout when `decl_received` is FALSE. So `ac_periods` is 0, `book_scored` is 0, `ac_band` reads
  `not_scored`, and no account-level figure exists. `readout_state` reads `cost_basis_not_declared` and
  the template refuses the readout (no customer table, no negative list, no shares). `win_end` is
  `MAXIFS(bp_end, bp_aligned, TRUE)` (F-14).
  **A3 credit notes and refunds (finding 12):** the revenue used for the result is unchanged. Every
  account with A3 credit-note or refund amounts dated inside the window is flagged (`ac_a3_flag`), and
  `ac_revenue_less_a3` is shown beside the result, tagged revenue-only. The readout carries a disclosure
  line with the count of flagged accounts and the A3 total.
- **Judgement call:** `p_band_thin_max`, set with the customer. Alternative considered: other bands.
- **Candidate software function:** `account_result` (design doc, M1; planned, PK-102) for result and
  percent; `health_band` (proposed here, planned, PK-102) for the band. Basis label `declared_cost`.

### F-10 Independent second method (Day 4, Day 12)

- **Rule in words:** each total is recomputed along a different path from the first. The revenue, cost
  and headline checks rebuild the amounts from `Inputs_*` and use the calculated eligibility columns
  (`bp_aligned`, `cc_class`, `cc_attribution`) only as filters. The key-map check (`chk_keymap`) is
  stronger: it is built from `Inputs_Cost`, `KeyMap` and `Inputs_Revenue` only, with no calculated
  `cc_*` or `bp_*` amount on its left side, and it can fail.
- **Formula:** on `Check`, one row per account in `ck_account`:

```
ck_ix = INDEX(ac_ix,ROW()-ROW(INDEX(ac_ix,1))+1)
ck_account = INDEX(ac_id,ROW()-ROW(INDEX(ac_id,1))+1)
ck_rev = SUMPRODUCT((rv_acct_ix=@ck_ix)*(rev_line_type<>"one_time")*(rev_line_type<>"setup")*rv_keep*(COUNTIFS(bp_acct_ix,rv_acct_ix,bp_start,rev_period_start,bp_aligned,TRUE)>0)*rev_invoiced_amount)
ck_cost = SUMPRODUCT((cc_acct_ix=@ck_ix)*(cc_class="in_customer_period")*(cc_attribution="direct")*cc_amount)+SUMIFS(al_placed_amount,al_acct_ix,@ck_ix)
ck_neg = @ck_cost>@ck_rev
ck_in_map = AND(@customer_key<>"",OR(SUMPRODUCT(EXACT(map_customer_key_type,@customer_key_type)*EXACT(map_customer_key,@customer_key))>0,AND(@customer_key_type="source_record_id",SUMPRODUCT(--EXACT(rev_account_id,@customer_key))>0)))    (single-cell array formula)
ck_factor = IFERROR(INDEX(cu_factor,MATCH(TRUE,EXACT(cu_vendor,@cost_vendor),0)),0)    (single-cell array formula)
ck_amt = IF(ISERROR(SEARCH(",",@cost_amount))*ISERROR(SEARCH("$",@cost_amount)),IFERROR(ROUND(VALUE(@cost_amount)*@ck_factor,10),0),0)
ck_acct = IF(@customer_key_type="source_record_id",@customer_key,IFERROR(INDEX(map_source_record_id,MATCH(1,EXACT(map_customer_key_type,@customer_key_type)*EXACT(map_customer_key,@customer_key),0)),""))    (single-cell array formula)
ck_no_billing = AND(@ck_in_map,SUMPRODUCT(--EXACT(rev_account_id,@ck_acct))=0)    (single-cell array formula)
ck_mapped_total = SUMPRODUCT(ck_in_map*ck_amt)
ck_mapped_placed = SUM(bp_direct_cost)
ck_mapped_not_placed = SUMPRODUCT(ck_in_map*(cc_class<>"in_customer_period")*ck_amt)
chk_keymap_total = ABS(ck_mapped_total-(ck_mapped_placed+ck_mapped_not_placed))<=0.005
chk_keymap_dest = IF(NOT(decl_received),TRUE,SUMPRODUCT(ck_in_map*(cc_class="unallocated")*(1-ck_no_billing)*ck_amt)=0)
chk_keymap = AND(chk_keymap_total=TRUE,chk_keymap_dest=TRUE)
chk_revenue = ABS(SUM(ck_rev)-SUMIFS(bp_revenue,bp_aligned,TRUE))<=0.005
chk_cost = ABS(SUM(ck_cost)-SUMIFS(bp_attributed_cost,bp_aligned,TRUE))<=0.005
chk_headline = IF(NOT(decl_received),TRUE,AND(SUMPRODUCT(--ck_neg)=neg_count,SUMPRODUCT(ck_neg*(ck_cost-ck_rev))=neg_shortfall))
chk_revenue_stated = IF(recon_revenue_stated="","not_stated",ABS(SUMIFS(bp_invoiced,bp_currency,book_currency,bp_billing_ok,TRUE)-recon_revenue_stated)<=p_recon_tolerance*recon_revenue_stated)
chk_provider_stated = IF(recon_provider_bill="","not_stated",ABS(SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"inference")-recon_provider_bill)<=p_recon_tolerance*recon_provider_bill)
chk_cloud_stated = IF(recon_cloud_bill="","not_stated",ABS(SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"<>inference")-recon_cloud_bill)<=p_recon_tolerance*recon_cloud_bill)
chk_capacity = AND(ROWS(bp_id)=COUNTIF(rv_period_first,TRUE),ROWS(ac_idx)=COUNTIF(rv_acct_first,TRUE),ROWS(pl_idx)>=MAX(1,COUNTIF(rv_plan_first,TRUE)),ROWS(cur_idx)>COUNTIF(bp_cur_first,TRUE))
chk_idkeys = COUNTIF(rv_key_bad,TRUE)=0
pv_rev_ix = IF(@rev_account_id="",0,IFERROR(MATCH(TRUE,EXACT(rev_account_id,@rev_account_id),0),0))    (single-cell array formula)
pv_rev_amt = IF(AND(@pv_rev_ix>0,ISNUMBER(@rev_invoiced_amount),@rev_line_type<>"one_time",@rev_line_type<>"setup",@rv_keep,COUNTIFS(bp_acct_ix,@pv_rev_ix,bp_start,@rev_period_start,bp_end,@rev_period_end,bp_aligned,TRUE)>0),@rev_invoiced_amount,0)
pv_cost_ix = IF(OR(NOT(decl_received),@ck_acct=""),0,IFERROR(MATCH(TRUE,EXACT(rev_account_id,@ck_acct),0),0))    (single-cell array formula)
pv_cost_amt = IF(AND(@pv_cost_ix>0,@cc_hy_ok,UPPER(@cost_currency)=book_currency,COUNTIFS(bp_acct_ix,@pv_cost_ix,bp_start,"<="&@cost_start,bp_end,">="&@cost_end,bp_aligned,TRUE)>0),@ck_amt,0)
pv_rev = SUMIFS(pv_rev_amt,pv_rev_ix,@ck_ix)
pv_direct = SUMIFS(pv_cost_amt,pv_cost_ix,@ck_ix)
pv_ok = AND(ABS(@pv_rev-@ac_revenue)<=0.005,ABS(@pv_direct-@ac_direct_cost)<=0.005)
chk_pivot = AND(COUNTIF(pv_ok,TRUE)=ROWS(pv_ok),ABS(SUM(pv_rev)-book_revenue)<=0.005,ABS(SUM(pv_direct)-SUMIFS(ac_direct_cost,ac_periods,">0"))<=0.005)
chk_credits = ABS(SUM(oc_amount)+credits_unattributed-credits_total)<=0.005
chk_units = AND(COUNTIF(cc_unit_ok,TRUE)=ROWS(cc_unit_ok),COUNTIF(cu_dup,TRUE)=0)
chk_all = IFERROR(AND(book_recon_ok=TRUE,chk_revenue=TRUE,chk_cost=TRUE,chk_keymap=TRUE,chk_headline=TRUE,chk_capacity=TRUE,chk_idkeys=TRUE,self_f01_ok=TRUE,chk_pivot=TRUE,chk_units=TRUE,chk_credits=TRUE,OR(chk_revenue_stated="not_stated",chk_revenue_stated=TRUE),OR(chk_provider_stated="not_stated",chk_provider_stated=TRUE),OR(chk_cloud_stated="not_stated",chk_cloud_stated=TRUE)),FALSE)
chk_failed = TEXTJOIN(", ",TRUE,IF(IFERROR(book_recon_ok=TRUE,FALSE),"","book_recon_ok"),IF(IFERROR(chk_revenue=TRUE,FALSE),"","chk_revenue"),IF(IFERROR(chk_cost=TRUE,FALSE),"","chk_cost"),IF(IFERROR(chk_keymap=TRUE,FALSE),"","chk_keymap"),IF(IFERROR(chk_headline=TRUE,FALSE),"","chk_headline"),IF(IFERROR(chk_capacity=TRUE,FALSE),"","chk_capacity"),IF(IFERROR(chk_idkeys=TRUE,FALSE),"","chk_idkeys"),IF(IFERROR(self_f01_ok=TRUE,FALSE),"","self_f01_ok"),IF(IFERROR(chk_pivot=TRUE,FALSE),"","chk_pivot"),IF(IFERROR(chk_units=TRUE,FALSE),"","chk_units"),IF(IFERROR(chk_credits=TRUE,FALSE),"","chk_credits"),IF(IFERROR(OR(chk_revenue_stated="not_stated",chk_revenue_stated=TRUE),FALSE),"","chk_revenue_stated"),IF(IFERROR(OR(chk_provider_stated="not_stated",chk_provider_stated=TRUE),FALSE),"","chk_provider_stated"),IF(IFERROR(OR(chk_cloud_stated="not_stated",chk_cloud_stated=TRUE),FALSE),"","chk_cloud_stated"))
```

  `recon_revenue_stated`, `recon_provider_bill` and `recon_cloud_bill` are `Inputs_Recon` cells, tested
  only when stated. Valid (duplicate-free) cost is compared with the bill; collapsed duplicate copies are
  not added back. Hygiene-excluded dollars (for example vendor credits) are shown beside each stated-total
  check so the reader sees the cause of any gap. A combined stated total, if that is all the customer
  has, is compared with the sum of the two valid-cost figures. `chk_keymap` has two parts, both must be
  TRUE. `chk_keymap_total`: cost whose key is in the declared key map equals mapped cost placed plus
  mapped cost not placed (excluded or unallocated, listed by reason). `chk_keymap_dest`: no mapped cost
  whose account has billing rows (by the inputs-only test `ck_no_billing`) sits in the unallocated class,
  so keyed cost wrongly sent to unallocated fails it. A mapped key that maps to two accounts also fails it
  (the map is refused). Without the declaration no cost is attributed and every mapped row is unallocated by
  design, so `chk_keymap_dest` and `chk_headline` read TRUE (not applicable) when `decl_received` is FALSE.
  **Raw-row pivot (PK-122), `chk_pivot`.** A real PivotTable cannot be generated portably: openpyxl cannot write one,
  so the build cannot generate one for both engines to recalculate in CI. Instead the pivot is an
  independent formula path over the raw rows. Each raw revenue row (`pv_rev_ix`, `pv_rev_amt`) and each raw cost row
  (`pv_cost_ix`, `pv_cost_amt`) finds its own account with an exact match on the raw text, never through
  `rv_acct_ix`, `cc_acct_ix` or `cc_class`, takes its amount from the raw cells (`rev_invoiced_amount`, `ck_amt`),
  and is placed by its raw dates against the aligned periods. **Shared inputs, stated plainly:** the pivot is
  not independent of the cost hygiene (`cc_hy_ok`), the revenue duplicate collapse (`rv_keep`), the alignment of
  periods (`bp_aligned`, `bp_acct_ix`) or the period list; it uses them as filters. The unit factor is looked up
  again (`ck_factor`) from the same cost-unit table, so a wrong table is not caught by it either. What it re-derives
  independently is the account of each raw row (exact match on the raw text), the amount, and the placement of a
  cost row by its dates. **The revenue side duplicates `chk_revenue`** (same filters, same account grain; the one
  difference is the account match), and gives no more assurance than it does; no second revenue dedup is built. The cost side is the new assurance: `chk_cost` and `book_recon_ok` compare totals, the pivot compares
  per account. `pv_rev` and `pv_direct` are the per-account sums (SUMIFS over the pivot rows), `pv_ok` ties each to
  `ac_revenue` and `ac_direct_cost`, and `chk_pivot` also ties the totals to `book_revenue` and the scored direct
  cost. It does not recompute allocated cost; that is covered by `book_recon_ok`. It can fail, and does under the
  wildcard mutant (test `test_raw_row_pivot_catches_the_wildcard_mutant_and_the_send_path_refuses`), where the main
  path merges twin accounts that the pivot keeps apart. A mutant that only the pivot sees is in the tests (`Fixes(pid=False)`, `cc_period_id` ignores the account: cost
  of the one month two accounts share lands in the other account's period, every total still reconciles, every other
  `chk_all` member stays TRUE including `chk_headline`, and only the per-account tie fails).
  `chk_units` and `chk_credits` are in `chk_all` too: every cost row has a vendor with a declared unit and no vendor is
  declared twice, and the credits listed by account plus the unattributed part equal the credits total (F-18).
  **Every `chk_all` member is written `x=TRUE`** (the stated-total checks as `OR(x="not_stated",x=TRUE)`), so a text
  value can never pass `AND`, and `chk_all` is wrapped in `IFERROR(...,FALSE)`. `chk_failed` on `Check` is the list
  of the names of the members that are not TRUE or cannot be computed, empty when `chk_all` is TRUE. **What the unit
  check can and cannot catch:** it catches a vendor with no declared unit, a blank or unknown unit and a vendor
  declared twice. It cannot know a declared unit is right. A wrong unit shows only against the customer's stated
  provider or cloud totals (`chk_provider_stated`, `chk_cloud_stated`); without stated totals a well-formed wrong
  table passes every check (test `test_a_wrong_unit_is_caught_only_by_the_customers_stated_totals`). The headline equals the sheet two ways: `chk_headline` and `chk_pivot`.
- **Candidate software function:** `reconcile_totals` (proposed here, planned, PK-102; also the PK-103
  known-answer test target). Basis label `declared_cost` for cost checks, `revenue-only` for revenue checks.

### F-11 Sensitivity: direct-only and the alternative rule (Day 6)

- **Rule in words:** recompute each account's result with direct cost only, and with the alternative
  allocation the customer confirmed. An account whose sign flips is uncertain, not asserted.
- **Formula:**

```
ac_result_direct_only = @ac_revenue-@ac_direct_cost
ac_alloc_cost_alt = SUMIFS(bp_alloc_cost_alt,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_result_alt = IF(alloc_alt_any,@ac_revenue-@ac_direct_cost-@ac_alloc_cost_alt,"")
ac_uncertain = OR(SIGN(@ac_result)<>SIGN(@ac_result_direct_only),AND(@ac_result_alt<>"",SIGN(@ac_result)<>SIGN(@ac_result_alt)))
alloc_alt_any = COUNTIF(alloc_alt_confirmed,TRUE)>0
sens_pct = IF(OR(NOT(alloc_alt_any),SUMIFS(ac_result,ac_periods,">0")=0),"not_provided",ABS(SUMIFS(ac_result_alt,ac_periods,">0")-SUMIFS(ac_result,ac_periods,">0"))/ABS(SUMIFS(ac_result,ac_periods,">0")))
```

  With no confirmed alternative, `sens_pct` is `not_provided` (never 0 and never 100 percent), the
  alternative-allocation column is empty, and the readout prints "not_provided: no alternative rule was
  confirmed". The uncertain flag then covers direct-only against with-allocation only, and says so.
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
ac_cost_pm = IF(@ac_months>0,@ac_attributed_cost/@ac_months,0)
ac_rev_pm = IF(@ac_months>0,@ac_revenue/@ac_months,0)
ac_cost_rank = IF(@ac_periods=0,"",SUMPRODUCT((ac_periods>0)*((ac_cost_pm-@ac_cost_pm)>0.000001))+1)
ac_revenue_rank = IF(@ac_periods=0,"",SUMPRODUCT((ac_periods>0)*((ac_rev_pm-@ac_rev_pm)>0.000001))+1)
ac_decile = IF(@ac_periods=0,"",MIN(10,ROUNDUP(10*@ac_cost_rank/book_scored,0)))
ac_cost_tail = AND(@ac_periods>0,@ac_cost_rank<=ROUNDUP(0.1*book_scored,0))
ac_rev_middle = AND(@ac_periods>0,@ac_revenue_rank/book_scored>=0.25,@ac_revenue_rank/book_scored<=0.75)
ac_units = SUMIFS(bp_units,bp_acct_ix,@ac_ix,bp_aligned,TRUE)
ac_units_pm = IF(AND(@ac_months>0,COUNTIFS(bp_acct_ix,@ac_ix,bp_aligned,TRUE,bp_units_present,TRUE)>0),@ac_units/@ac_months,"")
n_u = COUNT(ac_units_pm)
usage_p50 = IF(n_u>=p_min_accounts,SMALL(ac_units_pm,ROUNDUP(0.5*n_u,0)),"insufficient_data")
usage_p90 = IF(n_u>=p_min_accounts_p90,SMALL(ac_units_pm,ROUNDUP(0.9*n_u,0)),"insufficient_data")
usage_p99 = IF(n_u>=100,SMALL(ac_units_pm,ROUNDUP(0.99*n_u,0)),"insufficient_data")
usage_p99_multiple = IF(AND(ISNUMBER(usage_p99),ISNUMBER(usage_p50)),usage_p99/usage_p50,"insufficient_data")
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
ac_cpu = IF(@ac_units>0,@ac_attributed_cost/@ac_units,"zero_usage_units")
ac_be_periods = COUNTIFS(bp_acct_ix,@ac_ix,bp_be_use,TRUE)
ac_be_units = SUMIFS(bp_units,bp_acct_ix,@ac_ix,bp_be_use,TRUE)
ac_be_usage_amount = SUMIFS(bp_usage_amount,bp_acct_ix,@ac_ix,bp_be_use,TRUE)
ac_be_cost = SUMIFS(bp_attributed_cost,bp_acct_ix,@ac_ix,bp_be_use,TRUE)
ac_be_months = SUMIFS(bp_n,bp_acct_ix,@ac_ix,bp_be_use,TRUE)
ac_fixed = SUMIFS(bp_revenue,bp_acct_ix,@ac_ix,bp_be_use,TRUE)-@ac_be_usage_amount
ac_p = IF(@ac_be_units>0,@ac_be_usage_amount/@ac_be_units,"")
ac_c = IF(@ac_be_units>0,@ac_be_cost/@ac_be_units,"")
ac_fm = IF(@ac_be_months>0,@ac_fixed/@ac_be_months,"")
ac_um = IF(@ac_be_months>0,@ac_be_units/@ac_be_months,"")
ac_be_shape = IF(@ac_be_periods<p_breakeven_min_periods,"insufficient_data",IF(@ac_be_units=0,"zero_usage_units",IF(@ac_fixed<0,"invalid_money_value",IF(@ac_c<=@ac_p,"price_above_cost",IF(@ac_fm=0,"negative_at_any_usage","break_even")))))
ac_be_usage = IF(@ac_be_shape="break_even",@ac_fm/(@ac_c-@ac_p),"")
ac_headroom = IF(@ac_be_shape="break_even",@ac_be_usage/@ac_um,"")
ac_near = IF(@ac_be_shape="break_even",AND(@ac_headroom>=1,@ac_headroom<p_near_headroom),FALSE)
ac_be_scored = OR(@ac_be_shape="break_even",@ac_be_shape="price_above_cost",@ac_be_shape="negative_at_any_usage")
pl_idx = ROW()-1
pl_ix = IFERROR(MATCH(@pl_idx,rv_plan_seq,0),0)
pl_name = IF(@pl_ix=0,"",INDEX(rev_plan,@pl_ix))
pl_n = COUNTIFS(ac_plan_ix,@pl_ix,ac_be_scored,TRUE)
pl_fixed_min = IF(@pl_n=0,"",MINIFS(ac_fm,ac_plan_ix,@pl_ix,ac_be_scored,TRUE))
pl_fixed_max = IF(@pl_n=0,"",MAXIFS(ac_fm,ac_plan_ix,@pl_ix,ac_be_scored,TRUE))
pl_fixed_same = AND(@pl_n>0,@pl_fixed_min=@pl_fixed_max)
pl_cpu_min = IF(@pl_n=0,"",MINIFS(ac_c,ac_plan_ix,@pl_ix,ac_be_scored,TRUE))
pl_cpu_max = IF(@pl_n=0,"",MAXIFS(ac_c,ac_plan_ix,@pl_ix,ac_be_scored,TRUE))
pl_p = IF(@pl_n=0,"",SUMIFS(ac_be_usage_amount,ac_plan_ix,@pl_ix,ac_be_scored,TRUE)/SUMIFS(ac_be_units,ac_plan_ix,@pl_ix,ac_be_scored,TRUE))
pl_c = IF(@pl_n=0,"",SUMIFS(ac_be_cost,ac_plan_ix,@pl_ix,ac_be_scored,TRUE)/SUMIFS(ac_be_units,ac_plan_ix,@pl_ix,ac_be_scored,TRUE))
pl_fm = @pl_fixed_min
pl_be_shape = IF(@pl_n=0,"insufficient_data",IF(NOT(@pl_fixed_same),"per_customer_range_only",IF(@pl_c<=@pl_p,"price_above_cost",IF(@pl_fm=0,"negative_at_any_usage","break_even"))))
pl_be_usage = IF(@pl_be_shape="break_even",@pl_fm/(@pl_c-@pl_p),"")
pl_past = COUNTIFS(ac_plan_ix,@pl_ix,ac_be_scored,TRUE,ac_headroom,"<1")
md_provider_cost = SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"inference")
md_units = SUMIFS(bp_units,bp_billing_ok,TRUE,bp_currency,book_currency,bp_start,">="&cost_cov_start,bp_end,"<="&cost_cov_end)
md_cpu = IF(md_units>0,md_provider_cost/md_units,"zero_usage_units")
bp_md_use = AND(@bp_billing_ok,@bp_currency=book_currency,@bp_units_present,@bp_usage_present)
ac_md_months = SUMIFS(bp_n,bp_acct_ix,@ac_ix,bp_md_use,TRUE)
ac_md_fm = IF(@ac_md_months=0,"",(SUMIFS(bp_revenue,bp_acct_ix,@ac_ix,bp_md_use,TRUE)-SUMIFS(bp_usage_amount,bp_acct_ix,@ac_ix,bp_md_use,TRUE))/@ac_md_months)
ac_md_plan_ix = IFERROR(INDEX(bp_plan_ix,MATCH(1,(bp_acct_ix=@ac_ix)*bp_md_use,0)),0)    (single-cell array formula)
pl_md_n = COUNTIFS(ac_md_plan_ix,@pl_ix,ac_md_months,">0")
pl_md_fixed_min = IF(@pl_md_n=0,"",MINIFS(ac_md_fm,ac_md_plan_ix,@pl_ix,ac_md_months,">0"))
pl_md_fixed_max = IF(@pl_md_n=0,"",MAXIFS(ac_md_fm,ac_md_plan_ix,@pl_ix,ac_md_months,">0"))
pl_md_p = IF(@pl_md_n=0,"",SUMIFS(bp_usage_amount,bp_plan_ix,@pl_ix,bp_md_use,TRUE)/SUMIFS(bp_units,bp_plan_ix,@pl_ix,bp_md_use,TRUE))
pl_md_shape = IF(@pl_md_n=0,"insufficient_data",IF(@pl_md_fixed_min<>@pl_md_fixed_max,"per_customer_range_only",IF(md_cpu<=@pl_md_p,"price_above_cost",IF(@pl_md_fixed_min=0,"negative_at_any_usage","break_even"))))
pl_md_usage = IF(@pl_md_shape="break_even",@pl_md_fixed_min/(md_cpu-@pl_md_p),"")
```

  Plan view (`Calc_Plan`). Accounts whose shape is `insufficient_data`, `zero_usage_units` or
  `invalid_money_value` are not in any plan figure:


  When `pl_be_shape` is `per_customer_range_only` the readout shows the per-customer break-even range
  and states that no pooled figure is produced. Percentiles of `ac_cpu` across the book use
  `usage_p`-style nearest rank over numeric cells and are stated only at `p_min_accounts` (median) and
  `p_min_accounts_p90` (90th).
- **Method D plan-level view (data request B3 item 4, only if the attribution method is D):** company
  level, no allocation across customers. Provider total divided by billed units:


  The method D plan cells use billing rows only (`bp_md_use`), because without a key map no period can
  be aligned to cost. They apply the same fixed-fee rule as the per-customer view.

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
ac_neg = AND(decl_received,@ac_periods>0,@ac_attributed_cost>@ac_revenue)
ac_neg_periods = SUMPRODUCT((bp_acct_ix=@ac_ix)*(bp_aligned=TRUE)*(bp_attributed_cost>bp_revenue))
ac_persistent = AND(@ac_periods>=3,@ac_neg_periods=@ac_periods)
ac_recent_result = SUMPRODUCT((bp_acct_ix=@ac_ix)*(bp_aligned=TRUE)*(bp_end>=recent_start)*bp_result_num)
ac_neg_recent = AND(COUNTIFS(bp_acct_ix,@ac_ix,bp_aligned,TRUE,bp_end,">="&recent_start)>0,@ac_recent_result<0)
neg_count = IF(NOT(decl_received),"refused",SUMPRODUCT(--ac_neg))
neg_shortfall = IF(NOT(decl_received),"refused",SUMPRODUCT(ac_neg*(ac_attributed_cost-ac_revenue)))
neg_share_of_accounts = IF(NOT(decl_received),"refused",IF(book_scored>=p_min_accounts,neg_count/book_scored,"not_provided"))
neg_share_of_revenue = IF(NOT(decl_received),"refused",IF(AND(book_scored>=p_min_accounts,book_revenue>0),SUMPRODUCT(ac_neg*ac_revenue)/book_revenue,"not_provided"))
neg_share_of_cost = IF(NOT(decl_received),"refused",IF(AND(book_scored>=p_min_accounts,book_attributed_cost>0),SUMPRODUCT(ac_neg*ac_attributed_cost)/book_attributed_cost,"not_provided"))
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
st_idx_row = ROW()-1
st_month = EDATE(DATE(YEAR(cost_cov_start),MONTH(cost_cov_start),1),@st_idx_row-1)
st_storage = SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"storage",cc_month,@st_month)
st_total = SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cc_month,@st_month)
st_share = IF(@st_total=0,"",@st_storage/@st_total)
st_complete = AND(@st_month>=IF(DAY(cost_cov_start)=1,DATE(YEAR(cost_cov_start),MONTH(cost_cov_start),1),EDATE(DATE(YEAR(cost_cov_start),MONTH(cost_cov_start),1),1)),@st_month<=IF(cost_cov_end=EOMONTH(cost_cov_end,0),DATE(YEAR(cost_cov_end),MONTH(cost_cov_end),1),EDATE(DATE(YEAR(cost_cov_end),MONTH(cost_cov_end),1),-1)))
st_complete_idx = IF(@st_complete,COUNTIFS(st_month,"<="&@st_month,st_complete,TRUE),"")
st_n = MAX(st_complete_idx)
first3_share = IFERROR(SUMIFS(st_storage,st_complete_idx,"<=3")/SUMIFS(st_total,st_complete_idx,"<=3"),"")
last3_share = IFERROR(SUMIFS(st_storage,st_complete_idx,">"&(st_n-3))/SUMIFS(st_total,st_complete_idx,">"&(st_n-3)),"")
storage_shift = IF(st_n>=6,last3_share-first3_share,"insufficient_data")
uncategorized_share = IF(book_valid_cost=0,"",SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"")/book_valid_cost)
```

  Incomplete months (`st_complete` FALSE) are dropped and counted. Uncategorized cost above 10 percent suppresses the figure.
- **Candidate software function:** `storage_share` (design doc, M7; planned, PK-102). Basis label
  `declared_cost`.

### F-16 Revenue-only analyses (Days 8 to 10)

- **Rule in words:** discounts, bill variance, pilot split and the static re-pricing replay use revenue
  and billed usage only. None is in PK-102 or any board task. They are hand-only today.
- **Formula:**

```
bp_concession = IF(AND(@bp_list_present,@bp_list>0),(@bp_list-@bp_invoiced)/@bp_list,"list not confirmed")
bp_rev_pm = IF(AND(@bp_billing_ok,@bp_currency=book_currency),@bp_revenue/@bp_n,"")
bp_rev_pm_sq = IF(ISNUMBER(@bp_rev_pm),@bp_rev_pm^2,0)
bp_prev_pm = IF(COUNTIFS(bp_acct_ix,@bp_acct_ix,bp_nxt,@bp_start)=1,SUMIFS(bp_rev_pm,bp_acct_ix,@bp_acct_ix,bp_nxt,@bp_start),"")
bp_swing = IF(AND(ISNUMBER(@bp_rev_pm),ISNUMBER(@bp_prev_pm)),IF(@bp_prev_pm>0,ABS(@bp_rev_pm/@bp_prev_pm-1),"zero_prior"),"")
ac_cv_n = COUNTIFS(bp_acct_ix,@ac_ix,bp_rev_pm,">=0")
ac_cv_mean = IFERROR(AVERAGEIFS(bp_rev_pm,bp_acct_ix,@ac_ix),0)
ac_cv = IF(OR(@ac_cv_n<3,@ac_cv_mean=0),"insufficient_data",SQRT(MAX(0,(SUMIFS(bp_rev_pm_sq,bp_acct_ix,@ac_ix)-@ac_cv_n*@ac_cv_mean^2)/(@ac_cv_n-1)))/@ac_cv_mean)
ac_max_swing = IF(COUNTIFS(bp_acct_ix,@ac_ix,bp_swing,">=0")=0,"insufficient_data",MAXIFS(bp_swing,bp_acct_ix,@ac_ix))
win_end_billing = MAXIFS(bp_end,bp_billing_ok,TRUE)
bp_pilot = IFERROR(INDEX(pilot_class,MATCH(1,EXACT(pilot_account_id,@bp_account)*(pilot_period_start=@bp_start),0)),"unclassified")    (single-cell array formula)
pilot_classified = COUNTIF(bp_pilot,"pilot")+COUNTIF(bp_pilot,"recurring")
pilot_share = IF(OR(pilot_classified=0,SUMIFS(bp_revenue,bp_billing_ok,TRUE,bp_currency,book_currency)=0),"not_provided",SUMIFS(bp_revenue,bp_billing_ok,TRUE,bp_currency,book_currency,bp_pilot,"pilot")/SUMIFS(bp_revenue,bp_billing_ok,TRUE,bp_currency,book_currency))
conversion_rate = IF(COUNTIF(cust_pilot_ended,TRUE)=0,"not_provided",COUNTIFS(cust_pilot_ended,TRUE,cust_pilot_converted,TRUE)/COUNTIF(cust_pilot_ended,TRUE))
arr_restated = IF(pilot_classified=0,"not_provided",12*SUMPRODUCT(bp_billing_ok*(bp_currency=book_currency)*(bp_pilot="recurring")*(bp_start<=win_end_billing)*(bp_end>=DATE(YEAR(win_end_billing),MONTH(win_end_billing),1))*bp_recurring_fee/(bp_n+(bp_n<1))))
arr_reported = 12*SUMPRODUCT(bp_billing_ok*(bp_currency=book_currency)*(bp_start<=win_end_billing)*(bp_end>=DATE(YEAR(win_end_billing),MONTH(win_end_billing),1))*bp_recurring_fee/(bp_n+(bp_n<1)))
bp_reprice_1 = IF(AND(@bp_billing_ok,@bp_currency=book_currency),@bp_n*IF(INDEX(st_commit,1)="",IF(INDEX(st_cap,1)="",(INDEX(st_platform_fee,1)+MAX(0,IF(@bp_units_present,@bp_units/@bp_n,0)-INDEX(st_allowance,1))*INDEX(st_overage_rate,1)),MIN((INDEX(st_platform_fee,1)+MAX(0,IF(@bp_units_present,@bp_units/@bp_n,0)-INDEX(st_allowance,1))*INDEX(st_overage_rate,1)),INDEX(st_cap,1))),MAX(IF(INDEX(st_cap,1)="",(INDEX(st_platform_fee,1)+MAX(0,IF(@bp_units_present,@bp_units/@bp_n,0)-INDEX(st_allowance,1))*INDEX(st_overage_rate,1)),MIN((INDEX(st_platform_fee,1)+MAX(0,IF(@bp_units_present,@bp_units/@bp_n,0)-INDEX(st_allowance,1))*INDEX(st_overage_rate,1)),INDEX(st_cap,1))),INDEX(st_commit,1))),0)
ac_revenue_today = SUMIFS(bp_revenue,bp_acct_ix,@ac_ix,bp_billing_ok,TRUE,bp_currency,book_currency)
ac_reprice_1 = SUMIFS(bp_reprice_1,bp_acct_ix,@ac_ix,bp_billing_ok,TRUE,bp_currency,book_currency)
reprice_change_1 = @ac_reprice_1-@ac_revenue_today
```

  `win_end_billing = MAXIFS(bp_end, bp_billing_ok, TRUE)` is its own named cell (section 4.4), so these
  two cells do not need a declaration.

  Re-pricing, one `Inputs_Structure` row per structure `s` (`st_platform_fee`, `st_allowance`,
  `st_overage_rate`, `st_commit`, `st_cap`, all per month; blank commit and cap mean none). Per
  billing-ok period, in the book currency:


  The cap applies before the commit floor, so a commit above the cap wins; if the customer's structure
  orders them the other way the order is logged as a judgement call.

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

### F-18 Readout outputs: vendor credits, top-customer concentration, method log (PK-122; Day 11)

- **Rule in words:** three outputs the delivery template needs from the workbook. (1) Vendor credits (negative
  cost lines, left out of cost by F-02) are listed by account, with the part no account owns as its own item, and
  tie to the credits total (`chk_credits`). Credit rows in a currency other than the book currency are not summed
  (rule 5) and are not dropped: `credits_other_rows` counts them and `credits_by_account` says so. (2) The share of attributed cost held by the top N scored accounts, ranked
  by attributed cost over the window, ties by account code ascending (the same order as F-05); stated only with
  `p_min_accounts` scored accounts, refused without the declaration. (3) The method log, one row per formula and
  threshold, with the formula bodies printed from this spec.
- **Formula:**

```
ac_credit_n = IF(@ac_ix=0,0,COUNTIFS(cc_hy_flag,"cost_negative_amount",cc_cur,book_currency,cc_acct_ix,@ac_ix))
ac_credit_seq = IF(@ac_credit_n>0,COUNTIF(RUN(ac_credit_n),">0"),"")
ac_sort = IF(@ac_ix=0,0,INDEX(rv_acct_sort,@ac_ix))
ac_top_rank = IF(@ac_periods=0,0,SUMPRODUCT((ac_periods>0)*(((ac_attributed_cost-@ac_attributed_cost)>0.000001)+(ABS(ac_attributed_cost-@ac_attributed_cost)<=0.000001)*(ac_sort<@ac_sort)))+1)
oc_idx = ROW()-1
oc_ix = IFERROR(MATCH(@oc_idx,ac_credit_seq,0),0)
oc_account = IF(@oc_ix=0,"",INDEX(ac_id,@oc_ix))
oc_code = IF(@oc_ix=0,"",INDEX(ac_customer_code,@oc_ix))
oc_rows = IF(@oc_ix=0,0,INDEX(ac_credit_n,@oc_ix))
oc_amount = IF(@oc_ix=0,0,INDEX(ac_vendor_credits,@oc_ix))
oc_line = IF(@oc_ix=0,"",@oc_code&": "&TEXT(@oc_amount,"#,##0.00"))
credits_total = SUMIFS(cc_amount,cc_hy_flag,"cost_negative_amount",cc_cur,book_currency)
credits_rows = COUNTIFS(cc_hy_flag,"cost_negative_amount",cc_cur,book_currency)
credits_unattributed = SUMIFS(cc_amount,cc_hy_flag,"cost_negative_amount",cc_cur,book_currency,cc_acct_ix,0)
credits_other_rows = COUNTIFS(cc_hy_flag,"cost_negative_amount",cc_cur,"<>"&book_currency)
credits_by_account = IF(AND(credits_rows=0,credits_other_rows=0),"none",TEXTJOIN("; ",TRUE,oc_line,IF(credits_unattributed<>0,"not attributed to an account: "&TEXT(credits_unattributed,"#,##0.00"),""),IF(credits_other_rows>0,"vendor credit rows in another currency, not summed: "&credits_other_rows,"")))
top_n = MIN(p_top_n,book_scored)
top_n_share = IF(NOT(decl_received),"refused",IF(AND(book_scored>=p_min_accounts,book_attributed_cost>0),SUMPRODUCT((ac_periods>0)*(ac_top_rank<=top_n)*ac_attributed_cost)/book_attributed_cost,"not_provided"))
keymap_entries = SUMPRODUCT(--(map_customer_key<>""))
alloc_confirmed_n = COUNTIF(alloc_confirmed,TRUE)
ml_date_slug = IF(audit_slug="","slug_not_entered",IF(audit_date="","",TEXT(audit_date,"yyyy-mm-dd")&" ")&audit_slug)
ml_sensitivity_pct = IF(OR(@ml_ref="F-11",@ml_ref="F-14"),sens_pct,"not_applicable")
```

  `Out_MethodLog` has one row per formula F-00 to F-16 and F-18 and one per threshold (the cost-unit table,
  `p_band_thin_max`, `p_unalloc_cap`, `p_alloc_caution`, `p_min_accounts`, `p_top_n`). Its columns are the runbook's
  method-log fields that the appendix prints; Time taken, Candidate software function and Failure or surprise stay in
  the repo log, as the template says. `ml_formula` prints each formula's body as this spec writes it (generated from
  the build, so it cannot drift). `ml_sensitivity_pct` is the live `sens_pct` on the F-11 and F-14 rows and
  `not_applicable` elsewhere. Entry ids ML-001 onward number the workbook's own rows; the repo log keeps its own ids.
- **Template slot to named range.** Every slot below is a `{{slot}}` in `gtm/ai-margin-audit-delivery-template.md`;
  a test checks that each slot is in the template and each named range is in the generated workbook.

| Template slot | Named range | Where in the template |
|---|---|---|
| `{{credits_by_account}}` | `credits_by_account` (list in `oc_line`, parts `oc_account`, `oc_code`, `oc_amount`) | Section 2 exclusions, section 6 direction of what is missing |
| `{{top_n}}` | `top_n` | Section 5 |
| `{{top_share}}` | `top_n_share` | Section 5 |
| `{{decl_date}}` | `decl_date` | Method appendix, item 1 |
| `{{decl_role}}` | `decl_role` | Method appendix, item 1 |
| `{{keymap_entries}}` | `keymap_entries` | Method appendix, item 2 |
| `{{pool_id}}` | `alloc_pool_id` (rows where `alloc_confirmed` is TRUE; none when `alloc_confirmed_n` is 0) | Method appendix, item 3 |
| `{{rule_id}}` | `alloc_rule_id` | Method appendix, item 3 |
| `{{confirmed_role}}` | `alloc_confirmed_role` | Method appendix, item 3 |
| `{{confirmed_date}}` | `alloc_confirmed_on` | Method appendix, item 3 |
| `{{band_thin_max}}` | `p_band_thin_max` | Method appendix, item 4 |
| `{{ml_id}}` | `ml_id` | Method appendix table |
| `{{ml_date_slug}}` | `ml_date_slug` | Method appendix table |
| `{{ml_step}}` | `ml_step` | Method appendix table |
| `{{ml_rule}}` | `ml_rule` | Method appendix table |
| `{{ml_formula}}` | `ml_formula` | Method appendix table |
| `{{ml_inputs}}` | `ml_inputs` | Method appendix table |
| `{{ml_judgement}}` | `ml_judgement` | Method appendix table |
| `{{ml_alternative}}` | `ml_alternative` | Method appendix table |
| `{{ml_sensitivity_pct}}` | `ml_sensitivity_pct` | Method appendix table |
| `{{ml_basis_label}}` | `ml_basis_label` | Method appendix table |

- **Judgement call:** the value of N (`p_top_n`, default 5, the number of accounts rehearsed at Day 12); ranking by
  attributed cost over the window rather than per month (the decile table in F-12 ranks per month). Alternative
  considered: the costliest tenth of accounts (`ac_cost_tail`), which changes with the book size.
- **Candidate software function:** `cost_concentration` (proposed here, planned, PK-102) for the top-N share;
  `list_vendor_credits` (proposed here, planned, PK-102) for the credits; the method log is the engineering input,
  not a function. Basis label `declared_cost` for the credits and the share; the method log row carries its own.

## 6. Coverage table: readout section to formula

| Template section | Formulas |
|---|---|
| 1 Headline | F-14, F-08, F-10 (headline check) |
| 2 Disclosure block | F-01, F-02, F-03, F-04, F-05, F-06, F-08, F-10, F-18 (vendor credits by account) |
| 3 Per-customer health table | F-07, F-09, F-11 |
| 4 Plan-level cost floor | F-13 |
| 5 Heavy-user tail | F-12, F-18 (top-customer concentration) |
| 6 Accounts that cost more to serve than they pay | F-14, F-11 |
| 7 Recommended packaging structure and alternatives | F-16 (re-pricing, revenue change only) |
| 8 Predictability review | F-16 |
| 9 Discount and packaging review | F-16 |
| 10 Pilot-to-ARR view | F-16 |
| 11 Variance, trust, and bundling notes | judgement; no formula |
| 12 What we would not change | judgement; no formula |
| 13 Method appendix | generated from the method log (`Out_MethodLog`, F-18); entries for F-00 to F-16 and F-18 |

## 7. Pre-send checks (Day 12)

- `Check!chk_all` reads TRUE, and `readout_state` is not `checks_failed`. `chk_all` includes every check named in
  this list, the F-01 self-test, the raw-row pivot, the cost unit scale and the vendor-credit tie-out.
- The headline equals the spreadsheet, computed two ways (`chk_headline`, and the raw-row pivot `chk_pivot`).
- `book_recon_ok`, `chk_revenue`, `chk_cost` and `chk_keymap` are TRUE, and each stated-total check that
  applies is TRUE or its gap is explained. When `decl_received` is FALSE the cost-side checks
  `chk_keymap_dest` and `chk_headline` are not applicable and read TRUE, so the refusal readout passes the same gate.
  (`ck_acct` takes the first map match without `map_valid`; an invalid map already fails
  `chk_keymap_total`.)
- If `decl_received` is FALSE the readout is the refusal branch of the template, with no account-level
  figure.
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
2. **Cent rounding.** I allocate by floor then largest remainder, ties by account ascending. The design
   doc says round half-up then give leftover cents to the largest remainders. They agree on the design
   doc's worked example but can differ elsewhere. Which should PK-102 pin?
3. **One-time and setup lines** are kept out of the revenue used for the result, which the engine design
   does not do (it takes `invoiced_amount` as it stands). Confirm.
4. **Labels on cost-only and revenue-only figures.** ADR-006 gives one label. Cost-only figures (cost
   share, cost per unit) carry the verbatim label because the basis is the declared one. Revenue-only
   figures have no ADR-006 label, so they are tagged "revenue-only, no cost basis applies", the runbook's
   method-log basis label, not text from `cost_basis.py`. Unit counts are tagged "usage-only, no cost basis
   applies". Confirm or give the wording.
5. **Module and function names.** Only the metric ids `account_result`, `usage_cohorts`,
   `break_even_usage`, `negative_accounts`, `cost_per_unit`, `storage_share` appear in a source. The rest
   are proposed here for the PK-102 owner. The board says `pricing/margin_health.py` and the design doc
   says `pricing/margin.py`.

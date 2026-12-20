"""Generate the AI pricing and margin audit workbook from the PK-97 spec.

    python tools/build_audit_workbook.py -o gtm/ai-margin-audit-workbook.xlsx
    python tools/build_audit_workbook.py --load-dir DIR -o out.xlsx

Source of truth: gtm/ai-margin-audit-workbook-spec.md (named ranges in section
4, formulas F-00 to F-16 in section 5). Every formula in the workbook is
written here and filled down per row; nothing is edited by hand afterwards.
The file is written by openpyxl with NO cached values: it is only meaningful
after a real spreadsheet engine (Excel, LibreOffice) recalculates it.

Sizing. Named ranges are sized to the data (spec section 4: "rows 2 to N,
sized to the data"), so a customer build passes the export (--load-dir, or
AuditData from Python) and the script sizes every sheet. With no data the
output is the empty template at a small default capacity.

Engine mechanics (spec section 5, "Excel mechanics"). Three switches in
`Fixes` rebuild the spec's original constructions so a test can prove each fix
is load-bearing:

  c  rank tie-breaks. Fixed: ranks by SUMPRODUCT over ROUNDed keys, no
     number-to-text criteria. Unfixed: COUNTIFS(rng, ">" & x) as in the
     original spec, which compares at 15 significant digits.
  d  mixed-length arrays. Fixed: an explicit single-row reduction (@) on every
     same-row reference inside an array expression. Written INDEX(name,ROW()-1)
     by default because LibreOffice has no @; with --excel-at it is written as
     _xlfn.SINGLE(name), which is the stored form of Excel's @. Unfixed: the
     bare named range.
  k  text keys. Fixed: exact, case-sensitive matching (EXACT) and numeric
     surrogate ids for every join. Unfixed: MATCH/COUNTIF on the key text,
     which treats * ? ~ as wildcards, ignores case and rejects criteria
     longer than 255 characters.
  u  cost units. Fixed: cost_amount is multiplied by the vendor's factor from the cost-unit table
     (Inputs_CostUnits: dollars 1, cents 0.01). Unfixed: the table is ignored, so a cents file is read 100
     times too large.
  pid  test-only mutant for the raw-row pivot. Fixed: a cost row is placed in a period of its own account.
     Unfixed: cc_period_id ignores the account, so cost lands in another account's period of the same month.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.formula import ArrayFormula

LABEL_DECLARED_COST = "contribution margin, customer-supplied cost basis"
BOOK_CELL_SHEET = "Calc_Book"


@dataclass(frozen=True)
class Fixes:
    c: bool = True
    d: bool = True
    k: bool = True
    ov: bool = True      # cost coverage by overlap with a billing period (False: the earlier containment test)
    u: bool = True       # cost amounts times the vendor's unit factor (False: the cost-unit table is ignored)
    pid: bool = True     # cc_period_id matches the cost row's own account (False: test-only mutant, any account's period)


# --------------------------------------------------------------------------
# data model (inputs the customer supplied)
# --------------------------------------------------------------------------

@dataclass
class AuditData:
    revenue: list[dict] = field(default_factory=list)      # rev_* keys without prefix
    credits: list[dict] = field(default_factory=list)
    cost: list[dict] = field(default_factory=list)
    keymap: list[dict] = field(default_factory=list)
    alloc_rules: list[dict] = field(default_factory=list)
    driver: list[dict] = field(default_factory=list)
    account_map: list[dict] = field(default_factory=list)
    customers: list[dict] = field(default_factory=list)
    structures: list[dict] = field(default_factory=list)
    recon: dict = field(default_factory=dict)
    declaration: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)
    cost_units: list[dict] = field(default_factory=list)   # {vendor, unit}: unit is "dollars" or "cents"
    pilot: list[dict] = field(default_factory=list)         # {account_id, period_start, class}: pilot | recurring
    driver_unit: str = ""


REV_FIELDS = ["account_id", "period_start", "period_end", "currency", "list_amount",
              "invoiced_amount", "discount_amount", "credit_amount", "usage_units",
              "usage_amount", "committed_amount", "plan", "line_type"]
COST_FIELDS = ["vendor", "category", "line", "customer_key", "customer_key_type",
               "start", "end", "currency", "amount"]


def _d(text: str):
    text = (text or "").strip()
    return datetime.strptime(text, "%Y-%m-%d").date() if text else None


def _n(text: str):
    text = (text or "").strip()
    return float(text) if text else None


def load_synthetic_export(folder: Path, billing: str = "billing-cost-plus.csv",
                          cost: str = "cost.csv", plan: str = "standard",
                          declaration: dict | None = None) -> AuditData:
    """Map the PK-99 synthetic export onto the workbook inputs. The billing grain
    has one row per period, so every row is a recurring line on one plan."""
    folder = Path(folder)
    data = AuditData()
    with open(folder / billing, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            data.revenue.append({
                "account_id": r["source_record_id"],
                "period_start": _d(r["period_start"]), "period_end": _d(r["period_end"]),
                "currency": r["currency"], "list_amount": _n(r["list_amount"]),
                "invoiced_amount": _n(r["invoiced_amount"]),
                "discount_amount": _n(r["discount_amount"]),
                "credit_amount": _n(r["credit_amount"]),
                "usage_units": _n(r["usage_units"]), "usage_amount": _n(r["usage_amount"]),
                "committed_amount": _n(r["committed_amount"]),
                "plan": plan, "line_type": "recurring"})
    with open(folder / cost, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            data.cost.append({
                "vendor": r["cost_vendor"], "category": r["cost_category"],
                "line": r["cost_line"], "customer_key": r["customer_key"],
                "customer_key_type": r["customer_key_type"],
                "start": _d(r["cost_start"]), "end": _d(r["cost_end"]),
                "currency": r["cost_currency"], "amount": r["cost_amount"]})
    with open(folder / "key-map.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            data.keymap.append({"customer_key_type": r["customer_key_type"],
                                "customer_key": r["customer_key"],
                                "source_record_id": r["source_record_id"]})
    # No declaration is invented here. The upload declaration is the customer's written statement
    # (ADR-007); without it decl_received stays FALSE and the workbook takes the refusal branch.
    data.declaration = dict(declaration or {})
    return data


# --------------------------------------------------------------------------
# column and cell registry
# --------------------------------------------------------------------------

@dataclass
class Col:
    name: str
    formula: str | None = None       # template; None means an input column
    arr: bool = False                # write as a single-cell array formula
    fmt: str | None = None
    head: str | None = None
    n: int | None = None             # row count override (default: sheet rows)
    const: object = None             # constant for every row (hand-entered columns)


@dataclass
class Cell:
    name: str
    formula: str
    fmt: str | None = None
    note: str = ""
    arr: bool = False


DATE_FMT = "yyyy-mm-dd"
MONEY_FMT = "#,##0.00"

_AT = re.compile(r"@@?([A-Za-z_][A-Za-z_0-9]*)")
_RUN = re.compile(r"\{run:([A-Za-z_0-9]+)\}")
_XLFN = re.compile(r"(?<![A-Za-z_.])(MINIFS|MAXIFS|UNICODE|TEXTJOIN)\(")


class Registry:
    def __init__(self, fixes: Fixes, at: bool = False):
        self.fixes = fixes
        self.at = at
        self.addr: dict[str, tuple[str, str, int, int]] = {}   # name -> sheet, col letter, r1, r2
        self.names: dict[str, str] = {}                         # name -> ref text

    def add(self, name: str, sheet: str, col: int, r1: int, r2: int):
        if name in self.addr:
            raise ValueError(f"duplicate named range {name}")
        letter = get_column_letter(col)
        self.addr[name] = (sheet, letter, r1, r2)
        if r1 == r2:
            self.names[name] = f"'{sheet}'!${letter}${r1}"
        else:
            self.names[name] = f"'{sheet}'!${letter}${r1}:${letter}${r2}"

    def expand(self, text: str, row: int, arr: bool) -> str:
        def at(m: re.Match) -> str:
            name = m.group(1)
            if m.group(0).startswith("@@") and not self.fixes.d:
                return name              # the unfixed spec construction
            if self.at:
                return f"_xlfn.SINGLE({name})"      # the Excel @ operator as stored in the file
            # same meaning as @: the cell of this column in the formula's own row, anchored to the first row
            # of the range so it holds wherever the range starts. Runs in Excel and LibreOffice.
            return f"INDEX({name},ROW()-ROW(INDEX({name},1))+1)"
        def run(m: re.Match) -> str:
            sheet, letter, r1, _ = self.addr[m.group(1)]
            return f"${letter}${r1}:{letter}{row}"
        out = _RUN.sub(run, text)
        out = _AT.sub(at, out)
        out = _XLFN.sub(lambda m: f"_xlfn.{m.group(1)}(", out)
        return out


# --------------------------------------------------------------------------
# the workbook definition
# --------------------------------------------------------------------------

def _codekey(start: int) -> str:
    """Engine-independent sort key: seven characters of the account code from `start`, each by its
    codepoint (ASCII assumed, 7 bits each), as one number. A code shorter than the window counts 0
    for the missing characters, so a prefix sorts first, as Python's str ordering does."""
    pos = ";".join(str(start + i) for i in range(7))
    wts = ";".join(str(7 - 1 - i) for i in range(7))
    return (f'SUMPRODUCT(IFERROR(UNICODE(MID(@rev_account_id,{{{pos}}},1)),0)*128^{{{wts}}})')


def _sortexpr(nkey: int) -> str:
    """Lexicographic less-than over the key windows, then first appearance (rv_acct_ix) as the last resort."""
    inner = "(rv_acct_ix<@rv_acct_ix)"
    for i in range(nkey, 0, -1):
        inner = f"((rv_k{i}<@rv_k{i})+(rv_k{i}=@rv_k{i})*{inner})"
    return inner


def _keybad(nkey: int) -> str:
    """TRUE on the first row of an account whose code the sort key cannot order exactly: longer than the
    key windows, a character above codepoint 127, or a key identical to another account's."""
    cap = 7 * nkey
    pos = ";".join(str(i) for i in range(1, cap + 1))
    same = "*".join(f"(rv_k{i}=@rv_k{i})" for i in range(1, nkey + 1))
    return (f'AND(@rv_acct_first,OR(LEN(@rev_account_id)>{cap},'
            f'SUMPRODUCT(--(IFERROR(UNICODE(MID(@rev_account_id,{{{pos}}},1)),0)>127))>0,'
            f'SUMPRODUCT(rv_acct_first*{same})>1))')


def _first(fx: Fixes, rng: str, val: str) -> str:
    return f"MATCH(TRUE,EXACT({rng},{val}),0)" if fx.k else f"MATCH({val},{rng},0)"


def _cnt(fx: Fixes, rng: str, val: str) -> str:
    return f"SUMPRODUCT(--EXACT({rng},{val}))" if fx.k else f"COUNTIF({rng},{val})"


def definition(fx: Fixes, nrev: int, ncost: int, nper: int, nacc: int, npool: int,
               nplan: int, ncur: int, nmonth: int, nstruct: int, nkey: int = 3):
    """Return the sheets: ordered list of (sheet name, row count or None, [Col | Cell])."""
    S = []

    # ---------------- inputs -------------------------------------------------
    rev_cols = [Col("rev_" + f, fmt=DATE_FMT if "period_" in f else (MONEY_FMT if f.endswith("amount") else None))
                for f in REV_FIELDS]
    S.append(("Inputs_Revenue", nrev, rev_cols))
    S.append(("Inputs_Credits", None, [
        Col("crn_account_id"), Col("crn_date", fmt=DATE_FMT), Col("crn_amount", fmt=MONEY_FMT),
        Col("crn_reason"), Col("crn_note_type")]))
    S.append(("Inputs_Cost", ncost, [
        Col("cost_vendor"), Col("cost_category"), Col("cost_line"), Col("customer_key"),
        Col("customer_key_type"), Col("cost_start", fmt=DATE_FMT), Col("cost_end", fmt=DATE_FMT),
        Col("cost_currency"), Col("cost_amount")]))
    S.append(("Inputs_CostUnits", None, [
        Col("cu_vendor"), Col("cu_unit"),
        Col("cu_factor", 'IF(@cu_unit="dollars",1,IF(@cu_unit="cents",0.01,""))'),
        Col("cu_dup", 'AND(@cu_vendor<>"",SUMPRODUCT(--EXACT(cu_vendor,@cu_vendor))>1)')]))
    S.append(("Inputs_AccountMap", None, [Col("am_account_id"), Col("am_customer_code")]))
    S.append(("Inputs_Driver", None, [
        Col("drv_account_id"), Col("drv_month", fmt=DATE_FMT), Col("drv_amount")]))
    S.append(("Inputs_Customers", None, [
        Col("cust_account_id"), Col("cust_pilot_ended"), Col("cust_pilot_converted")]))
    S.append(("Inputs_Pilot", None, [Col("pilot_account_id"), Col("pilot_period_start", fmt=DATE_FMT), Col("pilot_class")]))
    S.append(("Inputs_Structure", None, [
        Col("st_name"), Col("st_platform_fee"), Col("st_allowance"), Col("st_overage_rate"),
        Col("st_commit"), Col("st_cap")]))
    S.append(("KeyMap", None, [
        Col("map_customer_key_type"), Col("map_customer_key"), Col("map_source_record_id"),
        Col("map_valid", f'AND(@map_customer_key<>"",SUMPRODUCT(EXACT(map_customer_key_type,@map_customer_key_type)'
                         f'*EXACT(map_customer_key,@map_customer_key)*(1-EXACT(map_source_record_id,@map_source_record_id)))=0)'
            if fx.k else
            'AND(@map_customer_key<>"",COUNTIFS(map_customer_key_type,@map_customer_key_type,map_customer_key,'
            '@map_customer_key,map_source_record_id,"<>"&@map_source_record_id)=0)', arr=True)]))
    S.append(("AllocRules", npool, [
        Col("alloc_pool_id"), Col("alloc_pool_category"), Col("alloc_pool_vendor"), Col("alloc_pool_line"),
        Col("alloc_rule_id"), Col("alloc_confirmed"), Col("alloc_confirmed_role"),
        Col("alloc_confirmed_on", fmt=DATE_FMT), Col("alloc_alt_rule_id"), Col("alloc_alt_confirmed")]))

    # ---------------- Calc_Revenue (line level helpers, added in PK-118) ----
    S.append(("Calc_Revenue", nrev, [
        Col("rv_row", "ROW()-1"),
        Col("rv_valid", 'AND(@rev_account_id<>"",ISNUMBER(@rev_period_start),ISNUMBER(@rev_period_end),'
                        '@rev_period_end>=@rev_period_start)'),
        Col("rv_cur", "UPPER(@rev_currency)"),
        Col("rv_acct_ix", f'IF(@rev_account_id="",0,IFERROR({_first(fx, "rev_account_id", "@rev_account_id")},0))', arr=True),
        Col("rv_acct_first", "AND(@rv_acct_ix>0,@rv_acct_ix=@rv_row)"),
        Col("rv_acct_seq", 'IF(@rv_acct_first,COUNTIF({run:rv_acct_first},TRUE),"")'),
    ] + [Col(f"rv_k{i}", _codekey(7 * (i - 1) + 1), arr=True) for i in range(1, nkey + 1)] + [
        Col("rv_acct_sort", f'IF(@rv_acct_first,SUMPRODUCT(rv_acct_first*{_sortexpr(nkey)})+1,"")'),
        Col("rv_key_bad", _keybad(nkey), arr=True),
        Col("rv_plan_ix", f'IF(@rev_plan="",0,IFERROR({_first(fx, "rev_plan", "@rev_plan")},0))', arr=True),
        Col("rv_plan_first", "AND(@rv_plan_ix>0,@rv_plan_ix=@rv_row)"),
        Col("rv_plan_seq", 'IF(@rv_plan_first,COUNTIF({run:rv_plan_first},TRUE),"")'),
        Col("rv_period_first", 'AND(@rv_valid,COUNTIFS(rv_acct_ix,@rv_acct_ix,rev_period_start,@rev_period_start,'
                               'rev_period_end,@rev_period_end,rv_valid,TRUE,rv_row,"<"&@rv_row)=0)'),
        Col("rv_period_seq", 'IF(@rv_period_first,COUNTIF({run:rv_period_first},TRUE),"")'),
        Col("rv_idkey", '@rv_acct_ix&"|"&@rev_period_start&"|"&@rev_period_end&"|"&@rev_line_type&"|"&@rv_plan_ix'),
        Col("rv_rowkey", '@rv_idkey&"|"&@rv_cur&"|"&@rev_list_amount&"|"&@rev_invoiced_amount&"|"&@rev_discount_amount'
                         '&"|"&@rev_credit_amount&"|"&@rev_usage_units&"|"&@rev_usage_amount&"|"&@rev_committed_amount'),
        Col("rv_line_grp", "IFERROR(MATCH(TRUE,EXACT(rv_idkey,@rv_idkey),0),0)", arr=True),
        Col("rv_row_grp", "IFERROR(MATCH(TRUE,EXACT(rv_rowkey,@rv_rowkey),0),0)", arr=True),
        Col("rv_conflict", 'AND(@rv_valid,COUNTIFS(rv_line_grp,@rv_line_grp,rv_valid,TRUE)'
                           '>COUNTIFS(rv_row_grp,@rv_row_grp,rv_valid,TRUE))'),
        Col("rv_dup", 'AND(@rv_valid,COUNTIFS(rv_row_grp,@rv_row_grp,rv_row,"<"&@rv_row,rv_valid,TRUE)>0)'),
        Col("rv_keep", "AND(@rv_valid,NOT(@rv_dup))"),
    ]))

    # ---------------- Calc_Currency -----------------------------------------
    S.append(("Calc_Currency", ncur, [
        Col("cur_idx", "ROW()-1"),
        Col("cur_code", 'IFERROR(INDEX(bp_currency,MATCH(@cur_idx,bp_cur_seq,0)),"")'),
        Col("cur_count", 'IF(@cur_code="",0,COUNTIFS(bp_currency,@cur_code,bp_billing_ok,TRUE))'),
    ]))

    # ---------------- Calc_Cost ----------------------------------------------
    if fx.k:
        hy = ('IF(NOT(@cc_pre_ok),@cc_pre_flag,'
              'IF(COUNTIFS(cc_idgrp,@cc_idgrp,cc_pre_ok,TRUE)>COUNTIFS(cc_rowgrp,@cc_rowgrp,cc_pre_ok,TRUE),"cost_conflict",'
              'IF(COUNTIFS(cc_rowgrp,@cc_rowgrp,cost_row_id,"<"&@cost_row_id,cc_pre_ok,TRUE)>0,"cost_duplicate_collapsed","ok")))')
        idgrp = "IFERROR(MATCH(TRUE,EXACT(cc_idkey,@cc_idkey),0),0)"
        rowgrp = "IFERROR(MATCH(TRUE,EXACT(cc_rowkey,@cc_rowkey),0),0)"
    else:   # the spec's original text-criteria construction
        hy = ('IF(NOT(@cc_pre_ok),@cc_pre_flag,'
              'IF(COUNTIFS(cc_idkey,@cc_idkey,cc_pre_ok,TRUE)>COUNTIFS(cc_rowkey,@cc_rowkey,cc_pre_ok,TRUE),"cost_conflict",'
              'IF(COUNTIFS(cc_rowkey,@cc_rowkey,cost_row_id,"<"&@cost_row_id,cc_pre_ok,TRUE)>0,"cost_duplicate_collapsed","ok")))')
        idgrp = "0"
        rowgrp = "0"
    map_match = ('MATCH(1,EXACT(map_customer_key_type,@@customer_key_type)*EXACT(map_customer_key,@@customer_key)*map_valid,0)'
                 if fx.k else
                 'MATCH(1,(map_customer_key_type=@@customer_key_type)*(map_customer_key=@@customer_key)*map_valid,0)')
    if fx.k:
        pool_match = ('MATCH(1,(alloc_confirmed=TRUE)'
                      '*(((alloc_pool_category="")+EXACT(alloc_pool_category,@@cost_category))>0)'
                      '*(((alloc_pool_vendor="")+EXACT(alloc_pool_vendor,@@cost_vendor))>0)'
                      '*(((alloc_pool_line="")+EXACT(alloc_pool_line,@@cost_line))>0),0)')
    else:
        pool_match = ('MATCH(1,(alloc_confirmed=TRUE)'
                      '*(((alloc_pool_category="")+(alloc_pool_category=@@cost_category))>0)'
                      '*(((alloc_pool_vendor="")+(alloc_pool_vendor=@@cost_vendor))>0)'
                      '*(((alloc_pool_line="")+(alloc_pool_line=@@cost_line))>0),0)')
    S.append(("Calc_Cost", ncost, [
        Col("cost_row_id", "ROW()-1"),
        Col("cc_parses", 'AND(@cost_amount<>"",ISERROR(SEARCH(",",@cost_amount)),ISERROR(SEARCH("$",@cost_amount)),'
                         'ISNUMBER(VALUE(@cost_amount)))'),
        Col("cc_unit_ix", "IFERROR(MATCH(TRUE,EXACT(cu_vendor,@cost_vendor),0),0)", arr=True),
        Col("cc_factor", "IF(@cc_unit_ix=0,0,IF(ISNUMBER(INDEX(cu_factor,@cc_unit_ix)),INDEX(cu_factor,@cc_unit_ix),0))"),
        Col("cc_unit_ok", "@cc_factor>0"),
        Col("cc_amount", "IF(@cc_parses,ROUND(VALUE(@cost_amount)*@cc_factor,10),0)" if fx.u
            else "IF(@cc_parses,VALUE(@cost_amount),0)", fmt=MONEY_FMT),
        Col("cc_cur", "UPPER(@cost_currency)"),
        Col("cc_month", "IFERROR(DATE(YEAR(@cost_start),MONTH(@cost_start),1),0)", fmt=DATE_FMT),
        Col("cc_one_month", "IFERROR(DATE(YEAR(@cost_end),MONTH(@cost_end),1)=@cc_month,FALSE)"),
        Col("cc_in_period", 'COUNTIFS(bp_start,"<="&@cost_end,bp_end,">="&@cost_start)>0' if fx.ov
            else 'COUNTIFS(bp_start,"<="&@cost_start,bp_end,">="&@cost_end)>0'),
        Col("cc_idkey", '@cost_vendor&"|"&@cost_category&"|"&@cost_line&"|"&@customer_key&"|"&@customer_key_type'
                        '&"|"&@cost_start&"|"&@cost_end&"|"&@cc_cur'),
        Col("cc_rowkey", '@cc_idkey&"|"&TEXT(@cc_amount,"0.0000000000")'),
        Col("cc_idgrp", idgrp, arr=True),
        Col("cc_rowgrp", rowgrp, arr=True),
        Col("cc_pre_flag", 'IF(OR(@cost_start="",@cost_end="",@cost_end<@cost_start),"cost_missing_date",'
                           'IF(@cost_amount="","cost_blank_amount",IF(NOT(@cc_parses),"cost_unparseable_amount",'
                           'IF(@cc_amount<0,"cost_negative_amount","ok"))))'),
        Col("cc_pre_ok", '@cc_pre_flag="ok"'),
        Col("cc_hy_flag", hy),
        Col("cc_hy_ok", '@cc_hy_flag="ok"'),
        Col("cc_map_row", f'IF(OR(NOT(decl_received),@customer_key=""),0,IFERROR({map_match},0))', arr=True),
        Col("cc_acct_ix",
            f'IF(OR(NOT(decl_received),@customer_key=""),0,'
            f'IF(@customer_key_type="source_record_id",IFERROR({_first(fx, "rev_account_id", "@customer_key")},0),'
            f'IF(@cc_map_row=0,0,IFERROR({_first(fx, "rev_account_id", "INDEX(map_source_record_id,@cc_map_row)")},0))))',
            arr=True),
        Col("cc_account", 'IF(@cc_acct_ix=0,"",INDEX(rev_account_id,@cc_acct_ix))'),
        Col("cc_key_mapped", 'AND(decl_received,@customer_key<>"",OR(AND(@customer_key_type="source_record_id",@cc_acct_ix>0),'
                             '@cc_map_row>0))'),
        Col("cc_pool_ix", f'IF(OR(NOT(decl_received),@cc_key_mapped),0,IFERROR({pool_match},0))', arr=True),
        Col("cc_pool", 'IF(@cc_pool_ix=0,"",INDEX(alloc_pool_id,@cc_pool_ix))'),
        Col("cc_period_start", 'IF(@cc_acct_ix=0,0,MAXIFS(bp_start,bp_acct_ix,@cc_acct_ix,bp_start,"<="&@cost_start,'
                               'bp_end,">="&@cost_end))', fmt=DATE_FMT),
        Col("cc_period_id", ('IF(@cc_period_start=0,0,MAXIFS(bp_id,bp_acct_ix,@cc_acct_ix,bp_start,@cc_period_start,'
                             'bp_end,">="&@cost_end))') if fx.pid else
                            'IF(@cc_period_start=0,0,MAXIFS(bp_id,bp_start,@cc_period_start,bp_end,">="&@cost_end))'),
        Col("cc_period_key", 'IF(@cc_period_id=0,"",INDEX(bp_key,@cc_period_id))'),
        Col("cc_flag", 'IF(@cc_hy_flag<>"ok",@cc_hy_flag,IF(@cc_cur<>book_currency,"cost_currency_not_book",'
                       'IF(@cc_pool_ix>0,IF(NOT(@cc_one_month),"cost_straddles_periods",'
                       'IF(COUNTIFS(bp_month,@cc_month)=0,"cost_outside_billing_periods","ok")),'
                       'IF(@cc_acct_ix=0,"ok",IF(@cc_period_id=0,'
                       'IF(COUNTIFS(bp_acct_ix,@cc_acct_ix,bp_start,"<="&@cost_end,bp_end,">="&@cost_start,bp_pre_ok,TRUE)>0,'
                       '"cost_straddles_periods","cost_outside_billing_periods"),'
                       'IF(INDEX(bp_pre_ok,@cc_period_id),"ok",IF(INDEX(bp_pre_flag,@cc_period_id)="period_currency_mismatch",'
                       '"period_currency_mismatch","cost_outside_billing_periods")))))))'),
        Col("cc_attribution", 'IF(@cc_acct_ix>0,"direct",IF(AND(@cc_pool_ix>0,@cc_one_month,'
                              'SUMIFS(al_driver_used,al_pool_ix,@cc_pool_ix,al_month,@cc_month)>0),"allocated","not_attributable"))'),
        Col("cc_class", 'IF(@cc_hy_flag<>"ok","hygiene_excluded",IF(@cc_flag<>"ok","excluded",'
                        'IF(@cc_attribution="not_attributable","unallocated","in_customer_period")))'),
        Col("cc_unalloc_reason", 'IF(@cc_class<>"unallocated","",IF(@cc_key_mapped,"account_has_no_billing_rows",'
                                 'IF(@cc_pool_ix>0,"pool_driver_missing",IF(@customer_key<>"","key_not_in_map",'
                                 '"shared_cost_no_confirmed_rule"))))'),
    ]))

    # ---------------- Calc_Period -------------------------------------------
    rsel = ("rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_keep,TRUE")
    bp = [
        Col("bp_id", "ROW()-1"),
        Col("bp_src", "IFERROR(MATCH(@bp_id,rv_period_seq,0),0)"),
        Col("bp_acct_ix", "IF(@bp_src=0,0,INDEX(rv_acct_ix,@bp_src))"),
        Col("bp_account", 'IF(@bp_src=0,"",INDEX(rev_account_id,@bp_src))'),
        Col("bp_start", "IF(@bp_src=0,0,INDEX(rev_period_start,@bp_src))", fmt=DATE_FMT),
        Col("bp_end", "IF(@bp_src=0,0,INDEX(rev_period_end,@bp_src))", fmt=DATE_FMT),
        Col("bp_key", '@bp_account&"|"&TEXT(@bp_start,"yyyy-mm-dd")'),
        Col("bp_month", "DATE(YEAR(@bp_start),MONTH(@bp_start),1)", fmt=DATE_FMT),
        Col("bp_currency", 'IF(@bp_src=0,"",INDEX(rv_cur,@bp_src))'),
        Col("bp_cur_first", 'AND(@bp_currency<>"",IFERROR(MATCH(@bp_currency,bp_currency,0)=@bp_id,FALSE))'),
        Col("bp_cur_seq", 'IF(@bp_cur_first,COUNTIF({run:bp_cur_first},TRUE),"")'),
        Col("bp_cur_mixed", f'COUNTIFS({rsel},rv_cur,"<>"&@bp_currency)>0'),
        Col("bp_nxt", "@bp_end+1", fmt=DATE_FMT),
        Col("bp_n", "(YEAR(@bp_nxt)-YEAR(@bp_start))*12+MONTH(@bp_nxt)-MONTH(@bp_start)"),
        Col("bp_eom_s", "DAY(EOMONTH(@bp_start,0))"),
        Col("bp_eom_n", "DAY(EOMONTH(@bp_nxt,0))"),
        Col("bp_whole", "AND(@bp_n>=1,IF(DAY(@bp_start)<@bp_eom_s,MIN(DAY(@bp_start),@bp_eom_n)=DAY(@bp_nxt),"
                        "IF(DAY(@bp_nxt)=@bp_eom_n,TRUE,DAY(@bp_nxt)>=DAY(@bp_start))))"),
        Col("bp_lines", f"COUNTIFS({rsel})"),
        Col("bp_inv_blank", f'COUNTIFS({rsel},rev_invoiced_amount,"")>0'),
        Col("bp_same_conflict", f"COUNTIFS(rv_acct_ix,@bp_acct_ix,rev_period_start,@bp_start,rev_period_end,@bp_end,rv_conflict,TRUE)>0"),
        Col("bp_invoiced", f"SUMIFS(rev_invoiced_amount,{rsel})", fmt=MONEY_FMT),
        Col("bp_discount", f"SUMIFS(rev_discount_amount,{rsel})", fmt=MONEY_FMT),
        Col("bp_credit", f"SUMIFS(rev_credit_amount,{rsel})", fmt=MONEY_FMT),
        Col("bp_list", f"SUMIFS(rev_list_amount,{rsel})", fmt=MONEY_FMT),
        Col("bp_units", f"SUMIFS(rev_usage_units,{rsel})"),
        Col("bp_usage_amount", f"SUMIFS(rev_usage_amount,{rsel})", fmt=MONEY_FMT),
        Col("bp_units_present", f'COUNTIFS({rsel},rev_usage_units,"<>")>0'),
        Col("bp_usage_present", f'COUNTIFS({rsel},rev_usage_amount,"<>")>0'),
        Col("bp_recurring_fee", f'SUMIFS(rev_invoiced_amount,{rsel},rev_line_type,"recurring")', fmt=MONEY_FMT),
        Col("bp_plan_ix", 'IF(@bp_src=0,0,IFERROR(INDEX(rv_plan_ix,MATCH(1,(rv_acct_ix=@@bp_acct_ix)*(rev_period_start=@@bp_start)'
                          '*(rev_period_end=@@bp_end)*(rev_line_type="recurring")*rv_keep,0)),INDEX(rv_plan_ix,@bp_src)))', arr=True),
        Col("bp_plan", 'IF(@bp_plan_ix=0,"",INDEX(rev_plan,@bp_plan_ix))'),
        Col("bp_min_line", f"MINIFS(rev_invoiced_amount,{rsel})", fmt=MONEY_FMT),
        Col("bp_list_present", f'COUNTIFS({rsel},rev_list_amount,"<>")=@bp_lines'),
        Col("bp_invalid", "OR(@bp_invoiced<0,@bp_min_line<0,@bp_discount<0,@bp_credit<0,"
                          "AND(@bp_list_present,@bp_list<@bp_invoiced+@bp_discount+@bp_credit))"),
        Col("bp_overlap_n", 'COUNTIFS(bp_acct_ix,@bp_acct_ix,bp_start,"<="&@bp_end,bp_end,">="&@bp_start)'),
        Col("bp_billing_ok", "AND(@bp_overlap_n<=1,NOT(@bp_same_conflict),NOT(@bp_inv_blank),NOT(@bp_invalid),"
                             "NOT(@bp_cur_mixed),@bp_whole)"),
        Col("bp_revenue", f'SUMIFS(rev_invoiced_amount,{rsel},rev_line_type,"<>one_time",rev_line_type,"<>setup")', fmt=MONEY_FMT),
        Col("bp_one_time", f'SUMIFS(rev_invoiced_amount,{rsel},rev_line_type,"one_time")'
                           f'+SUMIFS(rev_invoiced_amount,{rsel},rev_line_type,"setup")', fmt=MONEY_FMT),
        Col("bp_pilot", 'IFERROR(INDEX(pilot_class,MATCH(1,EXACT(pilot_account_id,@@bp_account)*(pilot_period_start=@@bp_start),0)),"unclassified")', arr=True),
        Col("bp_cdrv", "SUMPRODUCT(EXACT(drv_account_id,@bp_account)*(drv_month=@bp_month)*drv_amount)"),
        Col("bp_pre_flag", 'IF(OR(@bp_overlap_n>1,@bp_same_conflict),"period_billing_conflict",'
                           'IF(@bp_inv_blank,"revenue_blank",IF(@bp_invalid,"invalid_money_value",'
                           'IF(NOT(@bp_whole),"period_not_whole_months",'
                           'IF(OR(@bp_start<cost_cov_start,@bp_end>cost_cov_end),"period_outside_cost_coverage",'
                           'IF(OR(@bp_currency<>book_currency,@bp_cur_mixed),"period_currency_mismatch","ok"))))))'),
        Col("bp_pre_ok", '@bp_pre_flag="ok"'),
        Col("bp_has_direct", 'COUNTIFS(cc_period_id,@bp_id,cc_flag,"ok",cc_acct_ix,">0")>0'),
        Col("bp_has_cost", '((COUNTIFS(cc_period_id,@bp_id,cc_class,"in_customer_period")>0)'
                           '+(COUNTIFS(al_bp_id,@bp_id,al_placed_amount,">0")>0))>0'),
        Col("bp_flag", 'IF(@bp_pre_flag<>"ok",@bp_pre_flag,IF(@bp_has_cost,"ok","period_no_cost_rows"))'),
        Col("bp_aligned", 'AND(decl_received,@bp_flag="ok")'),
        Col("bp_be_use", "AND(@bp_aligned,@bp_units_present,@bp_usage_present)"),
        Col("bp_direct_cost", 'SUMIFS(cc_amount,cc_period_id,@bp_id,cc_class,"in_customer_period",cc_attribution,"direct")', fmt=MONEY_FMT),
        Col("bp_alloc_cost", "SUMIFS(al_placed_amount,al_bp_id,@bp_id)", fmt=MONEY_FMT),
        Col("bp_alloc_cost_alt", "SUMIFS(al_placed_amount_alt,al_bp_id,@bp_id)", fmt=MONEY_FMT),
        Col("bp_attributed_cost", "@bp_direct_cost+@bp_alloc_cost", fmt=MONEY_FMT),
        Col("bp_result", 'IF(AND(decl_received,@bp_aligned),@bp_revenue-@bp_attributed_cost,"no result")', fmt=MONEY_FMT),
        Col("bp_result_num", "IF(@bp_aligned,@bp_revenue-@bp_attributed_cost,0)", fmt=MONEY_FMT),
        Col("bp_result_pct", 'IF(NOT(@bp_aligned),"",IF(@bp_revenue>0,ROUND(@bp_result_num/@bp_revenue,4),"zero_revenue"))'),
        Col("bp_alloc_share", 'IF(@bp_attributed_cost=0,"",@bp_alloc_cost/@bp_attributed_cost)'),
        Col("bp_rev_pm", 'IF(AND(@bp_billing_ok,@bp_currency=book_currency),@bp_revenue/@bp_n,"")'),
        Col("bp_rev_pm_sq", "IF(ISNUMBER(@bp_rev_pm),@bp_rev_pm^2,0)"),
        Col("bp_prev_pm", 'IF(COUNTIFS(bp_acct_ix,@bp_acct_ix,bp_nxt,@bp_start)=1,'
                          'SUMIFS(bp_rev_pm,bp_acct_ix,@bp_acct_ix,bp_nxt,@bp_start),"")'),
        Col("bp_swing", 'IF(AND(ISNUMBER(@bp_rev_pm),ISNUMBER(@bp_prev_pm)),'
                        'IF(@bp_prev_pm>0,ABS(@bp_rev_pm/@bp_prev_pm-1),"zero_prior"),"")'),
        Col("bp_md_use", "AND(@bp_billing_ok,@bp_currency=book_currency,@bp_units_present,@bp_usage_present)"),
        Col("bp_concession", 'IF(AND(@bp_list_present,@bp_list>0),(@bp_list-@bp_invoiced)/@bp_list,"list not confirmed")'),
    ]
    for s in range(1, nstruct + 1):
        i = s
        units = f'IF(@bp_units_present,@bp_units/@bp_n,0)'
        raw = f'(INDEX(st_platform_fee,{i})+MAX(0,{units}-INDEX(st_allowance,{i}))*INDEX(st_overage_rate,{i}))'
        capped = f'IF(INDEX(st_cap,{i})="",{raw},MIN({raw},INDEX(st_cap,{i})))'
        bp.append(Col(f"bp_reprice_{s}",
                      f'IF(AND(@bp_billing_ok,@bp_currency=book_currency),@bp_n*IF(INDEX(st_commit,{i})="",{capped},'
                      f'MAX({capped},INDEX(st_commit,{i}))),0)', fmt=MONEY_FMT))
    S.append(("Calc_Period", nper, bp))

    # ---------------- Calc_Alloc --------------------------------------------
    S.append(("Calc_Alloc", npool * nper, alloc_cols(fx, "", "alloc_rule_id", "alloc_confirmed")
              + alloc_cols(fx, "_alt", "alloc_alt_rule_id", "alloc_alt_confirmed", shared=False)))

    # ---------------- Calc_Account ------------------------------------------
    S.append(("Calc_Account", nacc, account_cols(fx, nstruct)))
    # ---------------- Calc_Plan ----------------------------------------------
    S.append(("Calc_Plan", nplan, plan_cols()))
    # ---------------- Calc_Storage --------------------------------------------
    S.append(("Calc_Storage", nmonth, storage_cols()))
    # ---------------- readout outputs (PK-122) ---------------------------------
    S.append(("Out_Credits", nacc, [
        Col("oc_idx", "ROW()-1"),
        Col("oc_ix", "IFERROR(MATCH(@oc_idx,ac_credit_seq,0),0)"),
        Col("oc_account", 'IF(@oc_ix=0,"",INDEX(ac_id,@oc_ix))'),
        Col("oc_code", 'IF(@oc_ix=0,"",INDEX(ac_customer_code,@oc_ix))'),
        Col("oc_rows", "IF(@oc_ix=0,0,INDEX(ac_credit_n,@oc_ix))"),
        Col("oc_amount", "IF(@oc_ix=0,0,INDEX(ac_vendor_credits,@oc_ix))", fmt=MONEY_FMT),
        Col("oc_line", 'IF(@oc_ix=0,"",@oc_code&": "&TEXT(@oc_amount,"#,##0.00"))'),
    ]))
    S.append(("Out_MethodLog", len(METHOD_LOG), [
        Col("ml_id"), Col("ml_ref"),
        Col("ml_date_slug", 'IF(audit_slug="","slug_not_entered",IF(audit_date="","",TEXT(audit_date,"yyyy-mm-dd")&" ")&audit_slug)'),
        Col("ml_step"), Col("ml_rule"), Col("ml_formula"), Col("ml_inputs"), Col("ml_judgement"), Col("ml_alternative"),
        Col("ml_sensitivity_pct", 'IF(OR(@ml_ref="F-11",@ml_ref="F-14"),sens_pct,"not_applicable")'),
        Col("ml_basis_label"),
    ]))
    return S


# One entry per spec formula and per threshold. (ref, step, rule in words, formula names printed in the log,
# inputs, judgement call, alternative considered, basis label). The formula text is the spec's formula body for
# each name, generated from the build, so the log cannot drift from the spec.
DC, RO = "declared_cost", "revenue-only"
METHOD_LOG = [
    ("F-00", "Day 2, account to customer code",
     "The customer code shown in the readout comes from an explicit table, never from a join of cost to customers.",
     ["ac_customer_code"], "am_account_id, am_customer_code", "none", "none", RO),
    ("F-01", "Day 2, whole-month period test",
     "A period counts when it is exactly N whole calendar months, end inclusive, for any billing day.",
     ["bp_nxt", "bp_n", "bp_whole"], "rev_period_start, rev_period_end",
     "none, fixed by billing._whole_months", "pro-rating by days, rejected (R5)", RO),
    ("F-02", "Day 3, cost hygiene",
     "Each cost row is read as it came. Missing dates, blank, unparseable and negative amounts, conflicts and duplicates "
     "are flagged and excluded with a reason and their dollars. The amount is multiplied by the cost unit scale.",
     ["cc_parses", "cc_amount", "cc_pre_flag", "cc_hy_flag"],
     "cost_amount, cost_start, cost_end, cost_currency, cu_vendor, cu_unit",
     "vendor credits are left out, not netted", "netting credits against cost", DC),
    ("F-03", "Day 1, book currency",
     "The book currency is the billing currency with the most billing-ok periods, fixed before alignment.",
     ["book_currency"], "rev_currency", "none", "none", RO),
    ("F-04", "Day 1 and Day 3, attribution through the declared key map",
     "A cost row reaches an account only through the declared key map, or a source_record_id key that is a billing account. "
     "Nothing is inferred.", ["cc_map_row", "cc_acct_ix", "cc_key_mapped"],
     "customer_key, customer_key_type, map_customer_key, map_customer_key_type, map_source_record_id",
     "none by us, coverage is set by the customer's own map", "inferred or fuzzy matching, rejected (ADR-007)", DC),
    ("F-05", "Day 3, pool membership and exact-cent allocation",
     "Only a pool the customer confirmed gets a rule. A pool row is split by the rule's driver in whole cents, leftover "
     "cents by largest remainder, ties by account code ascending, only to periods of exactly one month.",
     ["cc_pool_ix", "al_pool_total", "al_rank", "al_amount"],
     "alloc_pool_id, alloc_rule_id, alloc_confirmed, drv_amount, bp_units, bp_revenue",
     "the rule for each pool, confirmed by the customer", "no rule, which leaves the pool unallocated", DC),
    ("F-06", "Day 2 and Day 3, period eligibility, cost placement and class",
     "A period is scored only if it passes the conditions in order. A cost row is placed only when its whole range lies "
     "inside a period that passes the earlier conditions; otherwise it is a counted exclusion with a reason.",
     ["bp_pre_flag", "bp_flag", "cc_flag", "cc_class"], "bp_start, bp_end, cost_start, cost_end",
     "the exclusion order is fixed by the design doc", "majority-of-days assignment for straddling cost rows", DC),
    ("F-07", "Day 2 and Day 4, revenue and result per period",
     "Result is revenue less attributed cost on aligned periods only. Revenue is the recurring and usage lines; "
     "one-time and setup lines are shown, not used.", ["bp_revenue", "bp_result_num"],
     "rev_invoiced_amount, rev_line_type", "one-time and setup lines kept out; no proration (R5)",
     "invoiced_amount as it stands", DC),
    ("F-08", "Day 1 and Day 3, reconciliation and readout state",
     "Total valid cost read equals cost placed plus the unallocated line plus counted exclusions. A failed check on "
     "chk_all blocks the readout (checks_failed); above the unallocated cap the readout is an upper bound.",
     ["book_valid_cost", "book_recon_gap", "book_recon_ok", "readout_state"], "cc_amount, cc_class, p_unalloc_cap",
     "the 20 percent cap is a policy starting point", "withholding per-account figures above the cap", DC),
    ("F-09", "Day 4, account rollup and health band",
     "Sum aligned periods per account and band the result. Unallocated cost is outside every term.",
     ["ac_revenue", "ac_attributed_cost", "ac_result", "ac_band"], "bp_revenue, bp_attributed_cost, p_band_thin_max",
     "the thin band, set with the customer", "other bands", DC),
    ("F-10", "Day 4 and Day 12, independent second method and raw-row pivot",
     "Each total is recomputed along a different path. The raw-row pivot finds each account from the raw text and places "
     "each raw row by its raw dates, and must tie to the per-account totals.",
     ["chk_revenue", "chk_cost", "chk_keymap", "chk_pivot", "chk_all"], "rev_invoiced_amount, cost_amount, map_customer_key",
     "none", "a PivotTable, not portable between engines", DC),
    ("F-11", "Day 6, sensitivity",
     "Recompute each account with direct cost only and with the alternative allocation the customer confirmed. "
     "An account whose sign flips is uncertain.", ["ac_result_direct_only", "ac_result_alt", "ac_uncertain", "sens_pct"],
     "alloc_alt_rule_id, alloc_alt_confirmed", "which alternative rule", "the other confirmed driver", DC),
    ("F-12", "Day 5, heavy-user tail and top-customer concentration",
     "Rank accounts by attributed cost per month for the deciles. The top N share ranks by attributed cost over the window, "
     "not per month. Unallocated cost is outside the denominator.",
     ["ac_cost_rank", "ac_decile", "top_n", "top_n_share"], "ac_attributed_cost, p_top_n, p_min_accounts",
     "decile boundaries on small books, the revenue-middle definition, the value of N", "none", DC),
    ("F-13", "Day 5 and Day 6, cost per unit and break-even",
     "Break-even is computed per customer from that customer's own fixed fee, price per unit and cost per unit.",
     ["ac_cpu", "ac_be_shape", "ac_be_usage", "ac_headroom"], "bp_units, bp_usage_amount, bp_attributed_cost",
     "cost proportional to units at the account's own cost per unit", "a fixed plus variable cost split", DC),
    ("F-14", "Day 6, accounts that cost more to serve than they pay",
     "An account is negative when attributed cost exceeds revenue over its aligned periods; the shortfall and persistence "
     "are reported beside the driver of the gap.", ["ac_neg", "neg_count", "neg_shortfall", "ac_persistent"],
     "ac_revenue, ac_attributed_cost", "the driver of each gap, chosen per account", "none", DC),
    ("F-15", "Day 3, storage share of cost",
     "Storage share is by calendar month of cost_start over complete months; the shift compares the last three with the first three.",
     ["st_share", "first3_share", "last3_share", "storage_shift"], "cost_category, cost_start, cc_amount",
     "none", "none", DC),
    ("F-16", "Day 8 to Day 10, revenue-only analyses",
     "Predictability, discount, pilot-to-ARR and the static re-pricing table use revenue only; nothing here has a cost basis.",
     ["bp_concession", "arr_reported", "pilot_share", "bp_reprice_1"], "bp_list, bp_invoiced, pilot_class, st_platform_fee",
     "pilot classification, structure design, value metric", "other structures", RO),
    ("F-18", "Day 11, readout outputs: vendor credits",
     "Vendor credits (negative cost lines) are left out of cost and listed by account, so the reader can see the direction "
     "of what is missing.", ["credits_total", "credits_unattributed", "credits_by_account", "chk_credits"],
     "cost_amount, cc_hy_flag, ac_vendor_credits", "none", "netting credits against cost", DC),
    ("T-01", "Threshold, cost units",
     "The cost-unit table declares each vendor's unit (dollars or cents); every cost amount is multiplied by its vendor's "
     "factor, and a vendor with no declared unit fails the unit check.", ["chk_units"],
     "cu_vendor, cu_unit", "the unit of each vendor's cost lines, read from the customer's field dictionary",
     "one scale for the whole file, rejected because a mixed export has one unit per vendor", DC),
    ("T-02", "Threshold, thin band",
     "p_band_thin_max is the share of revenue at or below which a non-negative account is thin.", [], "p_band_thin_max",
     "set with the customer", "other bands", DC),
    ("T-03", "Threshold, unallocated cap",
     "p_unalloc_cap is the unallocated share above which the readout is an upper bound.", [], "p_unalloc_cap",
     "a policy starting point (F12)", "withholding per-account figures", DC),
    ("T-04", "Threshold, allocated caution",
     "p_alloc_caution is the allocated share at or above which the caution prints.", [], "p_alloc_caution",
     "a policy starting point", "none", DC),
    ("T-05", "Threshold, minimum accounts",
     "p_min_accounts and p_min_accounts_p90 gate every book percentage, median and percentile.", [],
     "p_min_accounts, p_min_accounts_p90", "a policy starting point", "none", DC),
    ("T-06", "Threshold, top N",
     "p_top_n is the number of accounts in the top-customer concentration figure.", [], "p_top_n",
     "set with the customer", "the costliest tenth of accounts", DC),
]


def alloc_cols(fx: Fixes, sfx: str, rule_rng: str, conf_rng: str, shared: bool = True):
    """Calc_Alloc columns. The alternative run repeats the block with suffix _alt."""
    n = lambda base: base + sfx
    cols: list[Col] = []
    if shared:
        cols += [
            Col("al_row", "ROW()-1"),
            Col("al_pool_ix", "INT((@al_row-1)/ROWS(bp_id))+1"),
            Col("al_bp_id", "MOD(@al_row-1,ROWS(bp_id))+1"),
            Col("al_pool", "INDEX(alloc_pool_id,@al_pool_ix)"),
            Col("al_account", "INDEX(bp_account,@al_bp_id)"),
            Col("al_acct_ix", "INDEX(bp_acct_ix,@al_bp_id)"),
            Col("al_acct_sort", "INDEX(rv_acct_sort,@al_acct_ix)"),
            Col("al_month", "INDEX(bp_month,@al_bp_id)", fmt=DATE_FMT),
            Col("al_currency", "INDEX(bp_currency,@al_bp_id)"),
            Col("al_n", "INDEX(bp_n,@al_bp_id)"),
            Col("al_pool_total",
                'SUMIFS(cc_amount,cc_pool_ix,@al_pool_ix,cc_month,@al_month,cc_hy_ok,TRUE,cc_one_month,TRUE,'
                'cc_cur,@al_currency,cc_acct_ix,0)', fmt=MONEY_FMT),
        ]
    cols += [
        Col(n("al_rule"), f'IF(INDEX({conf_rng},@al_pool_ix)=TRUE,INDEX({rule_rng},@al_pool_ix),"")'),
        Col(n("al_driver"), f'IF(@{n("al_rule")}="",0,IF(@{n("al_rule")}="proportional_to_usage_units",INDEX(bp_units,@al_bp_id),'
                            f'IF(@{n("al_rule")}="proportional_to_customer_driver",INDEX(bp_cdrv,@al_bp_id),INDEX(bp_revenue,@al_bp_id))))'),
        Col(n("al_driver_used"), f'IF(AND(@{n("al_rule")}<>"",INDEX(bp_pre_ok,@al_bp_id),INDEX(bp_has_direct,@al_bp_id),'
                                 f'@{n("al_driver")}>0),@{n("al_driver")},0)'),
        Col(n("al_driver_sum"), f"SUMIFS({n('al_driver_used')},al_pool_ix,@al_pool_ix,al_month,@al_month)"),
    ]
    if fx.c:
        # No number-to-text criteria. Ranks compare the numbers directly with a tolerance for float
        # noise (the remainder of a large raw value carries error of about raw * 1e-16).
        raw = (f'IF(@{n("al_driver_sum")}=0,0,ROUND(@al_pool_total*100,0)*@{n("al_driver_used")}'
               f'/@{n("al_driver_sum")})')
        rem = f'@{n("al_raw_cents")}-@{n("al_floor_cents")}'
        eps = f'(0.000000001+0.000000000000001*ROUND(@al_pool_total*100,0))'
        rank = (f'SUMPRODUCT((al_pool_ix=@al_pool_ix)*(al_month=@al_month)*((({n("al_rem")}-@{n("al_rem")})>{eps})'
                f'+(ABS({n("al_rem")}-@{n("al_rem")})<={eps})*(al_acct_sort<@al_acct_sort)))+1')
    else:   # the spec's original number-to-text criteria
        raw = (f'IF(@{n("al_driver_sum")}=0,0,ROUND(@al_pool_total*100,0)*@{n("al_driver_used")}/@{n("al_driver_sum")})')
        rem = f'@{n("al_raw_cents")}-@{n("al_floor_cents")}'
        rank = (f'COUNTIFS(al_pool_ix,@al_pool_ix,al_month,@al_month,{n("al_rem")},">"&@{n("al_rem")})'
                f'+COUNTIFS(al_pool_ix,@al_pool_ix,al_month,@al_month,{n("al_rem")},@{n("al_rem")},al_acct_sort,"<"&@al_acct_sort)+1')
    cols += [
        Col(n("al_raw_cents"), raw),
        Col(n("al_floor_cents"), f'ROUNDDOWN(@{n("al_raw_cents")},0)'),
        Col(n("al_rem"), rem),
        Col(n("al_left_cents"), f'ROUND(@al_pool_total*100,0)-SUMIFS({n("al_floor_cents")},al_pool_ix,@al_pool_ix,al_month,@al_month)'),
        Col(n("al_rank"), rank),
        Col(n("al_amount"), f'(@{n("al_floor_cents")}+IF(AND(@{n("al_driver_used")}>0,@{n("al_rank")}<=@{n("al_left_cents")}),1,0))/100',
            fmt=MONEY_FMT),
        Col(n("al_placed_amount"), f'IF(@al_n=1,@{n("al_amount")},0)', fmt=MONEY_FMT),
        Col(n("al_long_amount"), f'IF(@al_n>1,@{n("al_amount")},0)', fmt=MONEY_FMT),
    ]
    return cols


def account_cols(fx: Fixes, nstruct: int):
    if fx.c:
        cost_rank = 'IF(@ac_periods=0,"",SUMPRODUCT((ac_periods>0)*((ac_cost_pm-@ac_cost_pm)>0.000001))+1)'
        rev_rank = 'IF(@ac_periods=0,"",SUMPRODUCT((ac_periods>0)*((ac_rev_pm-@ac_rev_pm)>0.000001))+1)'
    else:
        cost_rank = 'IF(@ac_periods=0,"",COUNTIFS(ac_cost_pm,">"&@ac_cost_pm,ac_periods,">0")+1)'
        rev_rank = 'IF(@ac_periods=0,"",COUNTIFS(ac_rev_pm,">"&@ac_rev_pm,ac_periods,">0")+1)'
    sel = "bp_acct_ix,@ac_ix"
    cols = [
        Col("ac_idx", "ROW()-1"),
        Col("ac_ix", "IFERROR(MATCH(@ac_idx,rv_acct_seq,0),0)"),
        Col("ac_id", 'IF(@ac_ix=0,"",INDEX(rev_account_id,@ac_ix))'),
        Col("ac_customer_code", f'IFERROR(INDEX(am_customer_code,{_first(fx, "am_account_id", "@ac_id")}),@ac_id)', arr=True),
        Col("ac_periods", f"COUNTIFS({sel},bp_aligned,TRUE)"),
        Col("ac_months", f"SUMIFS(bp_n,{sel},bp_aligned,TRUE)"),
        Col("ac_revenue", f"SUMIFS(bp_revenue,{sel},bp_aligned,TRUE)", fmt=MONEY_FMT),
        Col("ac_direct_cost", f"SUMIFS(bp_direct_cost,{sel},bp_aligned,TRUE)", fmt=MONEY_FMT),
        Col("ac_alloc_cost", f"SUMIFS(bp_alloc_cost,{sel},bp_aligned,TRUE)", fmt=MONEY_FMT),
        Col("ac_attributed_cost", "@ac_direct_cost+@ac_alloc_cost", fmt=MONEY_FMT),
        Col("ac_result", "@ac_revenue-@ac_attributed_cost", fmt=MONEY_FMT, head="result, " + LABEL_DECLARED_COST),
        Col("ac_result_pct", 'IF(@ac_revenue>0,ROUND(@ac_result/@ac_revenue,4),"zero_revenue")'),
        Col("ac_confidence", 'IF(@ac_alloc_cost>0,"allocated","direct")'),
        Col("ac_band", 'IF(@ac_periods=0,"not_scored",IF(@ac_result<0,"negative",IF(@ac_revenue=0,"not_scored",'
                       'IF(@ac_result_pct<=p_band_thin_max,"thin","healthy"))))'),
        Col("ac_last_start", f"MAXIFS(bp_start,{sel},bp_aligned,TRUE)", fmt=DATE_FMT),
        Col("ac_last_id", f"IF(@ac_periods=0,0,MAXIFS(bp_id,{sel},bp_start,@ac_last_start,bp_aligned,TRUE))"),
        Col("ac_plan_ix", "IF(@ac_last_id=0,0,INDEX(bp_plan_ix,@ac_last_id))"),
        Col("ac_plan", 'IF(@ac_plan_ix=0,"",INDEX(rev_plan,@ac_plan_ix))'),
        Col("ac_a3_amount",
            '(SUMPRODUCT(EXACT(crn_account_id,@ac_id)*(crn_note_type="refund")*(crn_date>=win_start)*(crn_date<=win_end)*crn_amount)'
            '+SUMPRODUCT(EXACT(crn_account_id,@ac_id)*(crn_note_type="credit_note_unapplied")*(crn_date>=win_start)*(crn_date<=win_end)*crn_amount))',
            fmt=MONEY_FMT),
        Col("ac_a3_applied",
            'SUMPRODUCT(EXACT(crn_account_id,@ac_id)*(crn_note_type="credit_note_applied")*(crn_date>=win_start)*(crn_date<=win_end)*crn_amount)',
            fmt=MONEY_FMT),
        Col("ac_a3_flag", "@ac_a3_amount>0"),
        Col("ac_revenue_less_a3", "@ac_revenue-@ac_a3_amount", fmt=MONEY_FMT),
        Col("ac_vendor_credits", 'SUMIFS(cc_amount,cc_hy_flag,"cost_negative_amount",cc_cur,book_currency,cc_acct_ix,@ac_ix)', fmt=MONEY_FMT),
        Col("ac_credit_n", 'IF(@ac_ix=0,0,COUNTIFS(cc_hy_flag,"cost_negative_amount",cc_cur,book_currency,cc_acct_ix,@ac_ix))'),
        Col("ac_credit_seq", 'IF(@ac_credit_n>0,COUNTIF({run:ac_credit_n},">0"),"")'),
        Col("ac_sort", "IF(@ac_ix=0,0,INDEX(rv_acct_sort,@ac_ix))"),
        Col("ac_top_rank", 'IF(@ac_periods=0,0,SUMPRODUCT((ac_periods>0)*(((ac_attributed_cost-@ac_attributed_cost)>0.000001)'
                           '+(ABS(ac_attributed_cost-@ac_attributed_cost)<=0.000001)*(ac_sort<@ac_sort)))+1)'),
        Col("ac_result_direct_only", "@ac_revenue-@ac_direct_cost", fmt=MONEY_FMT),
        Col("ac_alloc_cost_alt", f"SUMIFS(bp_alloc_cost_alt,{sel},bp_aligned,TRUE)", fmt=MONEY_FMT),
        Col("ac_result_alt", 'IF(alloc_alt_any,@ac_revenue-@ac_direct_cost-@ac_alloc_cost_alt,"")', fmt=MONEY_FMT),
        Col("ac_uncertain", 'OR(SIGN(@ac_result)<>SIGN(@ac_result_direct_only),'
                            'AND(@ac_result_alt<>"",SIGN(@ac_result)<>SIGN(@ac_result_alt)))'),
        Col("ac_cost_pm", "IF(@ac_months>0,@ac_attributed_cost/@ac_months,0)", fmt=MONEY_FMT),
        Col("ac_rev_pm", "IF(@ac_months>0,@ac_revenue/@ac_months,0)", fmt=MONEY_FMT),
        Col("ac_cost_rank", cost_rank),
        Col("ac_revenue_rank", rev_rank),
        Col("ac_decile", 'IF(@ac_periods=0,"",MIN(10,ROUNDUP(10*@ac_cost_rank/book_scored,0)))'),
        Col("ac_cost_tail", "AND(@ac_periods>0,@ac_cost_rank<=ROUNDUP(0.1*book_scored,0))"),
        Col("ac_rev_middle", "AND(@ac_periods>0,@ac_revenue_rank/book_scored>=0.25,@ac_revenue_rank/book_scored<=0.75)"),
        Col("ac_units", f"SUMIFS(bp_units,{sel},bp_aligned,TRUE)"),
        Col("ac_units_pm", f'IF(AND(@ac_months>0,COUNTIFS({sel},bp_aligned,TRUE,bp_units_present,TRUE)>0),@ac_units/@ac_months,"")'),
        Col("ac_cpu", 'IF(@ac_units>0,@ac_attributed_cost/@ac_units,"zero_usage_units")'),
        Col("ac_be_periods", f"COUNTIFS({sel},bp_be_use,TRUE)"),
        Col("ac_be_units", f"SUMIFS(bp_units,{sel},bp_be_use,TRUE)"),
        Col("ac_be_usage_amount", f"SUMIFS(bp_usage_amount,{sel},bp_be_use,TRUE)", fmt=MONEY_FMT),
        Col("ac_be_cost", f"SUMIFS(bp_attributed_cost,{sel},bp_be_use,TRUE)", fmt=MONEY_FMT),
        Col("ac_be_months", f"SUMIFS(bp_n,{sel},bp_be_use,TRUE)"),
        Col("ac_fixed", f"SUMIFS(bp_revenue,{sel},bp_be_use,TRUE)-@ac_be_usage_amount", fmt=MONEY_FMT),
        Col("ac_p", 'IF(@ac_be_units>0,@ac_be_usage_amount/@ac_be_units,"")'),
        Col("ac_c", 'IF(@ac_be_units>0,@ac_be_cost/@ac_be_units,"")'),
        Col("ac_fm", 'IF(@ac_be_months>0,@ac_fixed/@ac_be_months,"")'),
        Col("ac_um", 'IF(@ac_be_months>0,@ac_be_units/@ac_be_months,"")'),
        Col("ac_be_shape", 'IF(@ac_be_periods<p_breakeven_min_periods,"insufficient_data",IF(@ac_be_units=0,"zero_usage_units",'
                           'IF(@ac_fixed<0,"invalid_money_value",IF(@ac_c<=@ac_p,"price_above_cost",'
                           'IF(@ac_fm=0,"negative_at_any_usage","break_even")))))'),
        Col("ac_be_usage", 'IF(@ac_be_shape="break_even",@ac_fm/(@ac_c-@ac_p),"")'),
        Col("ac_headroom", 'IF(@ac_be_shape="break_even",@ac_be_usage/@ac_um,"")'),
        Col("ac_near", 'IF(@ac_be_shape="break_even",AND(@ac_headroom>=1,@ac_headroom<p_near_headroom),FALSE)'),
        Col("ac_be_scored", 'OR(@ac_be_shape="break_even",@ac_be_shape="price_above_cost",@ac_be_shape="negative_at_any_usage")'),
        Col("ac_neg", "AND(decl_received,@ac_periods>0,@ac_attributed_cost>@ac_revenue)"),
        Col("ac_neg_periods", "SUMPRODUCT((bp_acct_ix=@ac_ix)*(bp_aligned=TRUE)*(bp_attributed_cost>bp_revenue))"),
        Col("ac_persistent", "AND(@ac_periods>=3,@ac_neg_periods=@ac_periods)"),
        Col("ac_recent_result", "SUMPRODUCT((bp_acct_ix=@ac_ix)*(bp_aligned=TRUE)*(bp_end>=recent_start)*bp_result_num)", fmt=MONEY_FMT),
        Col("ac_neg_recent", 'AND(COUNTIFS(bp_acct_ix,@ac_ix,bp_aligned,TRUE,bp_end,">="&recent_start)>0,@ac_recent_result<0)'),
        Col("ac_cv_n", 'COUNTIFS(bp_acct_ix,@ac_ix,bp_rev_pm,">=0")'),
        Col("ac_cv_mean", "IFERROR(AVERAGEIFS(bp_rev_pm,bp_acct_ix,@ac_ix),0)"),
        Col("ac_cv", 'IF(OR(@ac_cv_n<3,@ac_cv_mean=0),"insufficient_data",SQRT(MAX(0,(SUMIFS(bp_rev_pm_sq,bp_acct_ix,@ac_ix)'
                     '-@ac_cv_n*@ac_cv_mean^2)/(@ac_cv_n-1)))/@ac_cv_mean)'),
        Col("ac_max_swing", 'IF(COUNTIFS(bp_acct_ix,@ac_ix,bp_swing,">=0")=0,"insufficient_data",MAXIFS(bp_swing,bp_acct_ix,@ac_ix))'),
        Col("ac_md_months", f"SUMIFS(bp_n,{sel},bp_md_use,TRUE)"),
        Col("ac_md_fm", f'IF(@ac_md_months=0,"",(SUMIFS(bp_revenue,{sel},bp_md_use,TRUE)-SUMIFS(bp_usage_amount,{sel},bp_md_use,TRUE))/@ac_md_months)'),
        Col("ac_md_plan_ix", 'IFERROR(INDEX(bp_plan_ix,MATCH(1,(bp_acct_ix=@@ac_ix)*bp_md_use,0)),0)', arr=True),
        Col("ac_revenue_today", f"SUMIFS(bp_revenue,{sel},bp_billing_ok,TRUE,bp_currency,book_currency)", fmt=MONEY_FMT),
    ]
    for s in range(1, nstruct + 1):
        cols.append(Col(f"ac_reprice_{s}", f"SUMIFS(bp_reprice_{s},{sel},bp_billing_ok,TRUE,bp_currency,book_currency)", fmt=MONEY_FMT))
        cols.append(Col(f"reprice_change_{s}", f"@ac_reprice_{s}-@ac_revenue_today", fmt=MONEY_FMT))
    return cols


def plan_cols():
    sel = "ac_plan_ix,@pl_ix,ac_be_scored,TRUE"
    return [
        Col("pl_idx", "ROW()-1"),
        Col("pl_ix", "IFERROR(MATCH(@pl_idx,rv_plan_seq,0),0)"),
        Col("pl_name", 'IF(@pl_ix=0,"",INDEX(rev_plan,@pl_ix))'),
        Col("pl_n", f"COUNTIFS({sel})"),
        Col("pl_fixed_min", f'IF(@pl_n=0,"",MINIFS(ac_fm,{sel}))'),
        Col("pl_fixed_max", f'IF(@pl_n=0,"",MAXIFS(ac_fm,{sel}))'),
        Col("pl_fixed_same", "AND(@pl_n>0,@pl_fixed_min=@pl_fixed_max)"),
        Col("pl_cpu_min", f'IF(@pl_n=0,"",MINIFS(ac_c,{sel}))'),
        Col("pl_cpu_max", f'IF(@pl_n=0,"",MAXIFS(ac_c,{sel}))'),
        Col("pl_p", f'IF(@pl_n=0,"",SUMIFS(ac_be_usage_amount,{sel})/SUMIFS(ac_be_units,{sel}))'),
        Col("pl_c", f'IF(@pl_n=0,"",SUMIFS(ac_be_cost,{sel})/SUMIFS(ac_be_units,{sel}))'),
        Col("pl_fm", "@pl_fixed_min"),
        Col("pl_be_shape", 'IF(@pl_n=0,"insufficient_data",IF(NOT(@pl_fixed_same),"per_customer_range_only",'
                           'IF(@pl_c<=@pl_p,"price_above_cost",IF(@pl_fm=0,"negative_at_any_usage","break_even"))))'),
        Col("pl_be_usage", 'IF(@pl_be_shape="break_even",@pl_fm/(@pl_c-@pl_p),"")'),
        Col("pl_past", f'COUNTIFS({sel},ac_headroom,"<1")'),
        Col("pl_md_n", 'COUNTIFS(ac_md_plan_ix,@pl_ix,ac_md_months,">0")'),
        Col("pl_md_fixed_min", 'IF(@pl_md_n=0,"",MINIFS(ac_md_fm,ac_md_plan_ix,@pl_ix,ac_md_months,">0"))'),
        Col("pl_md_fixed_max", 'IF(@pl_md_n=0,"",MAXIFS(ac_md_fm,ac_md_plan_ix,@pl_ix,ac_md_months,">0"))'),
        Col("pl_md_p", 'IF(@pl_md_n=0,"",SUMIFS(bp_usage_amount,bp_plan_ix,@pl_ix,bp_md_use,TRUE)'
                       '/SUMIFS(bp_units,bp_plan_ix,@pl_ix,bp_md_use,TRUE))'),
        Col("pl_md_shape", 'IF(@pl_md_n=0,"insufficient_data",IF(@pl_md_fixed_min<>@pl_md_fixed_max,"per_customer_range_only",'
                           'IF(md_cpu<=@pl_md_p,"price_above_cost",IF(@pl_md_fixed_min=0,"negative_at_any_usage","break_even"))))'),
        Col("pl_md_usage", 'IF(@pl_md_shape="break_even",@pl_md_fixed_min/(md_cpu-@pl_md_p),"")'),
    ]


def storage_cols():
    return [
        Col("st_idx_row", "ROW()-1"),
        Col("st_month", "EDATE(DATE(YEAR(cost_cov_start),MONTH(cost_cov_start),1),@st_idx_row-1)", fmt=DATE_FMT),
        Col("st_storage", 'SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"storage",cc_month,@st_month)',
            fmt=MONEY_FMT),
        Col("st_total", "SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cc_month,@st_month)", fmt=MONEY_FMT),
        Col("st_share", 'IF(@st_total=0,"",@st_storage/@st_total)'),
        Col("st_complete", 'AND(@st_month>=IF(DAY(cost_cov_start)=1,DATE(YEAR(cost_cov_start),MONTH(cost_cov_start),1),'
                           'EDATE(DATE(YEAR(cost_cov_start),MONTH(cost_cov_start),1),1)),'
                           '@st_month<=IF(cost_cov_end=EOMONTH(cost_cov_end,0),DATE(YEAR(cost_cov_end),MONTH(cost_cov_end),1),'
                           'EDATE(DATE(YEAR(cost_cov_end),MONTH(cost_cov_end),1),-1)))'),
        Col("st_complete_idx", 'IF(@st_complete,COUNTIFS(st_month,"<="&@st_month,st_complete,TRUE),"")'),
    ]


def book_cells(nstruct: int):
    """Single named cells on Calc_Book, formulas verbatim from spec sections 5."""
    C = Cell
    cells = [
        C("label_declared_cost", f'"{LABEL_DECLARED_COST}"'),
        C("book_currency", 'IF(COUNTIF(cur_count,MAX(cur_count))>1,"currency_tie",INDEX(cur_code,MATCH(MAX(cur_count),cur_count,0)))'),
        C("cost_cov_start", "MINIFS(cost_start,cc_hy_ok,TRUE,cc_in_period,TRUE)", DATE_FMT),
        C("cost_cov_end", "MAXIFS(cost_end,cc_hy_ok,TRUE,cc_in_period,TRUE)", DATE_FMT),
        C("win_start", "MINIFS(bp_start,bp_aligned,TRUE)", DATE_FMT),
        C("win_end", "MAXIFS(bp_end,bp_aligned,TRUE)", DATE_FMT),
        C("recent_start", "EDATE(DATE(YEAR(win_end),MONTH(win_end),1),-2)", DATE_FMT),
        C("win_end_billing", "MAXIFS(bp_end,bp_billing_ok,TRUE)", DATE_FMT),
        C("book_billing_rows", "COUNTIF(rv_valid,TRUE)"),
        C("book_periods", "ROWS(bp_id)"),
        C("book_cost_rows", "ROWS(cost_row_id)"),
        C("book_cost_valid_rows", "COUNTIF(cc_hy_ok,TRUE)"),
        C("book_valid_cost", "SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency)", MONEY_FMT),
        C("book_placed_direct", "SUM(bp_direct_cost)", MONEY_FMT),
        C("book_placed_alloc", "SUM(al_placed_amount)", MONEY_FMT),
        C("book_unalloc_pool_longperiod", "SUM(al_long_amount)", MONEY_FMT),
        C("book_unalloc_cost", 'SUMIFS(cc_amount,cc_class,"unallocated",cc_cur,book_currency)+book_unalloc_pool_longperiod', MONEY_FMT),
        C("book_excluded_cost", 'SUMIFS(cc_amount,cc_class,"excluded",cc_hy_ok,TRUE,cc_cur,book_currency)', MONEY_FMT),
        C("book_recon_gap", "book_valid_cost-(book_placed_direct+book_placed_alloc+book_unalloc_cost+book_excluded_cost)", MONEY_FMT),
        C("book_recon_ok", "ROUND(book_recon_gap,2)=0"),
        C("book_unalloc_share", 'IF(book_valid_cost=0,"",book_unalloc_cost/book_valid_cost)'),
        C("book_alloc_share", 'IF(book_valid_cost=0,"",book_placed_alloc/book_valid_cost)'),
        C("book_attr_coverage", 'IF(book_valid_cost=0,"",(book_placed_direct+book_placed_alloc)/book_valid_cost)'),
        C("readout_state", 'IF(NOT(chk_all),"checks_failed",IF(NOT(decl_received),"cost_basis_not_declared",'
                           'IF(book_unalloc_share>p_unalloc_cap,"upper_bound","ready")))'),
        C("book_scored", 'COUNTIF(ac_periods,">0")'),
        C("book_revenue", 'SUMIFS(ac_revenue,ac_periods,">0")', MONEY_FMT),
        C("book_attributed_cost", 'SUMIFS(ac_attributed_cost,ac_periods,">0")', MONEY_FMT),
        C("book_result", "book_revenue-book_attributed_cost", MONEY_FMT, "result, " + LABEL_DECLARED_COST),
        C("book_result_pct", 'IF(book_scored>=p_min_accounts,IF(book_revenue>0,book_result/book_revenue,"zero_revenue"),"totals only")'),
        C("alloc_alt_any", "COUNTIF(alloc_alt_confirmed,TRUE)>0"),
        C("sens_pct", 'IF(OR(NOT(alloc_alt_any),SUMIFS(ac_result,ac_periods,">0")=0),"not_provided",'
                      'ABS(SUMIFS(ac_result_alt,ac_periods,">0")-SUMIFS(ac_result,ac_periods,">0"))/ABS(SUMIFS(ac_result,ac_periods,">0")))'),
        C("n_u", "COUNT(ac_units_pm)"),
        C("usage_p50", 'IF(n_u>=p_min_accounts,SMALL(ac_units_pm,ROUNDUP(0.5*n_u,0)),"insufficient_data")'),
        C("usage_p90", 'IF(n_u>=p_min_accounts_p90,SMALL(ac_units_pm,ROUNDUP(0.9*n_u,0)),"insufficient_data")'),
        C("usage_p99", 'IF(n_u>=100,SMALL(ac_units_pm,ROUNDUP(0.99*n_u,0)),"insufficient_data")'),
        C("usage_p99_multiple", 'IF(AND(ISNUMBER(usage_p99),ISNUMBER(usage_p50)),usage_p99/usage_p50,"insufficient_data")'),
        C("neg_count", 'IF(NOT(decl_received),"refused",SUMPRODUCT(--ac_neg))'),
        C("neg_shortfall", 'IF(NOT(decl_received),"refused",SUMPRODUCT(ac_neg*(ac_attributed_cost-ac_revenue)))', MONEY_FMT),
        C("neg_share_of_accounts", 'IF(NOT(decl_received),"refused",IF(book_scored>=p_min_accounts,neg_count/book_scored,"not_provided"))'),
        C("neg_share_of_revenue", 'IF(NOT(decl_received),"refused",IF(AND(book_scored>=p_min_accounts,book_revenue>0),'
                                  'SUMPRODUCT(ac_neg*ac_revenue)/book_revenue,"not_provided"))'),
        C("neg_share_of_cost", 'IF(NOT(decl_received),"refused",IF(AND(book_scored>=p_min_accounts,book_attributed_cost>0),'
                               'SUMPRODUCT(ac_neg*ac_attributed_cost)/book_attributed_cost,"not_provided"))'),
        C("md_provider_cost", 'SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"inference")', MONEY_FMT),
        C("md_units", 'SUMIFS(bp_units,bp_billing_ok,TRUE,bp_currency,book_currency,bp_start,">="&cost_cov_start,bp_end,"<="&cost_cov_end)'),
        C("md_cpu", 'IF(md_units>0,md_provider_cost/md_units,"zero_usage_units")'),
        C("st_n", "MAX(st_complete_idx)"),
        C("first3_share", 'IFERROR(SUMIFS(st_storage,st_complete_idx,"<=3")/SUMIFS(st_total,st_complete_idx,"<=3"),"")'),
        C("last3_share", 'IFERROR(SUMIFS(st_storage,st_complete_idx,">"&(st_n-3))/SUMIFS(st_total,st_complete_idx,">"&(st_n-3)),"")'),
        C("storage_shift", 'IF(st_n>=6,last3_share-first3_share,"insufficient_data")'),
        C("uncategorized_share", 'IF(book_valid_cost=0,"",SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,cost_category,"")/book_valid_cost)'),
        C("pilot_classified", 'COUNTIF(bp_pilot,"pilot")+COUNTIF(bp_pilot,"recurring")'),
        C("pilot_share", 'IF(OR(pilot_classified=0,SUMIFS(bp_revenue,bp_billing_ok,TRUE,bp_currency,book_currency)=0),"not_provided",'
                         'SUMIFS(bp_revenue,bp_billing_ok,TRUE,bp_currency,book_currency,bp_pilot,"pilot")'
                         '/SUMIFS(bp_revenue,bp_billing_ok,TRUE,bp_currency,book_currency))'),
        C("conversion_rate", 'IF(COUNTIF(cust_pilot_ended,TRUE)=0,"not_provided",'
                             'COUNTIFS(cust_pilot_ended,TRUE,cust_pilot_converted,TRUE)/COUNTIF(cust_pilot_ended,TRUE))'),
        C("arr_restated", 'IF(pilot_classified=0,"not_provided",12*SUMPRODUCT(bp_billing_ok*(bp_currency=book_currency)*(bp_pilot="recurring")'
                          '*(bp_start<=win_end_billing)*(bp_end>=DATE(YEAR(win_end_billing),MONTH(win_end_billing),1))'
                          '*bp_recurring_fee/(bp_n+(bp_n<1))))', MONEY_FMT),
        C("arr_reported", '12*SUMPRODUCT(bp_billing_ok*(bp_currency=book_currency)'
                          '*(bp_start<=win_end_billing)*(bp_end>=DATE(YEAR(win_end_billing),MONTH(win_end_billing),1))'
                          '*bp_recurring_fee/(bp_n+(bp_n<1)))', MONEY_FMT),
        C("top_n", "MIN(p_top_n,book_scored)"),
        C("top_n_share", 'IF(NOT(decl_received),"refused",IF(AND(book_scored>=p_min_accounts,book_attributed_cost>0),'
                         'SUMPRODUCT((ac_periods>0)*(ac_top_rank<=top_n)*ac_attributed_cost)/book_attributed_cost,"not_provided"))'),
        C("credits_total", 'SUMIFS(cc_amount,cc_hy_flag,"cost_negative_amount",cc_cur,book_currency)', MONEY_FMT),
        C("credits_rows", 'COUNTIFS(cc_hy_flag,"cost_negative_amount",cc_cur,book_currency)'),
        C("credits_unattributed", 'SUMIFS(cc_amount,cc_hy_flag,"cost_negative_amount",cc_cur,book_currency,cc_acct_ix,0)', MONEY_FMT),
        C("credits_other_rows", 'COUNTIFS(cc_hy_flag,"cost_negative_amount",cc_cur,"<>"&book_currency)'),
        C("credits_by_account", 'IF(AND(credits_rows=0,credits_other_rows=0),"none",TEXTJOIN("; ",TRUE,oc_line,'
                                'IF(credits_unattributed<>0,"not attributed to an account: "&TEXT(credits_unattributed,"#,##0.00"),""),'
                                'IF(credits_other_rows>0,"vendor credit rows in another currency, not summed: "&credits_other_rows,"")))'),
        C("keymap_entries", 'SUMPRODUCT(--(map_customer_key<>""))'),
        C("alloc_confirmed_n", "COUNTIF(alloc_confirmed,TRUE)"),
    ]
    return cells


def check_cols(fx: Fixes, nacc: int, ncost: int, nrev: int = 2):
    inm = (f'AND(@customer_key<>"",OR(SUMPRODUCT(EXACT(map_customer_key_type,@customer_key_type)*EXACT(map_customer_key,@customer_key))>0,'
           f'AND(@customer_key_type="source_record_id",{_cnt(fx, "rev_account_id", "@customer_key")}>0)))')
    cols = [
        Col("ck_ix", "INDEX(ac_ix,ROW()-ROW(INDEX(ac_ix,1))+1)", n=nacc),
        Col("ck_account", "INDEX(ac_id,ROW()-ROW(INDEX(ac_id,1))+1)", n=nacc),
        Col("ck_rev", 'SUMPRODUCT((rv_acct_ix=@ck_ix)*(rev_line_type<>"one_time")*(rev_line_type<>"setup")*rv_keep'
                      '*(COUNTIFS(bp_acct_ix,rv_acct_ix,bp_start,rev_period_start,bp_aligned,TRUE)>0)*rev_invoiced_amount)',
            n=nacc, fmt=MONEY_FMT),
        Col("ck_cost", 'SUMPRODUCT((cc_acct_ix=@ck_ix)*(cc_class="in_customer_period")*(cc_attribution="direct")*cc_amount)'
                       '+SUMIFS(al_placed_amount,al_acct_ix,@ck_ix)', n=nacc, fmt=MONEY_FMT),
        Col("ck_neg", "@ck_cost>@ck_rev", n=nacc),
        Col("ck_in_map", inm, n=ncost, arr=True),
        Col("ck_factor", 'IFERROR(INDEX(cu_factor,MATCH(TRUE,EXACT(cu_vendor,@cost_vendor),0)),0)', n=ncost, arr=True),
        Col("ck_amt", ('IF(ISERROR(SEARCH(",",@cost_amount))*ISERROR(SEARCH("$",@cost_amount)),'
                       'IFERROR(ROUND(VALUE(@cost_amount)*@ck_factor,10),0),0)') if fx.u else
                      'IF(ISERROR(SEARCH(",",@cost_amount))*ISERROR(SEARCH("$",@cost_amount)),IFERROR(VALUE(@cost_amount),0),0)',
            n=ncost, fmt=MONEY_FMT),
        Col("ck_acct", 'IF(@customer_key_type="source_record_id",@customer_key,IFERROR(INDEX(map_source_record_id,'
                       'MATCH(1,EXACT(map_customer_key_type,@@customer_key_type)*EXACT(map_customer_key,@@customer_key),0)),""))',
            n=ncost, arr=True),
        Col("ck_no_billing", f'AND(@ck_in_map,{_cnt(fx, "rev_account_id", "@ck_acct")}=0)', n=ncost, arr=True),
        # Raw-row pivot (PK-122). Each raw row finds its own account with an exact match on the raw text (never the
        # calculated surrogates), and is placed by its raw dates against the aligned periods. bp_aligned, rv_keep and
        # cc_hy_ok are used only as filters.
        Col("pv_rev_ix", 'IF(@rev_account_id="",0,IFERROR(MATCH(TRUE,EXACT(rev_account_id,@rev_account_id),0),0))',
            n=nrev, arr=True),
        Col("pv_rev_amt", 'IF(AND(@pv_rev_ix>0,ISNUMBER(@rev_invoiced_amount),@rev_line_type<>"one_time",@rev_line_type<>"setup",'
                          '@rv_keep,COUNTIFS(bp_acct_ix,@pv_rev_ix,bp_start,@rev_period_start,bp_end,@rev_period_end,'
                          'bp_aligned,TRUE)>0),@rev_invoiced_amount,0)', n=nrev, fmt=MONEY_FMT),
        Col("pv_cost_ix", 'IF(OR(NOT(decl_received),@ck_acct=""),0,IFERROR(MATCH(TRUE,EXACT(rev_account_id,@ck_acct),0),0))',
            n=ncost, arr=True),
        Col("pv_cost_amt", 'IF(AND(@pv_cost_ix>0,@cc_hy_ok,UPPER(@cost_currency)=book_currency,'
                           'COUNTIFS(bp_acct_ix,@pv_cost_ix,bp_start,"<="&@cost_start,bp_end,">="&@cost_end,bp_aligned,TRUE)>0),'
                           '@ck_amt,0)', n=ncost, fmt=MONEY_FMT),
        Col("pv_rev", "SUMIFS(pv_rev_amt,pv_rev_ix,@ck_ix)", n=nacc, fmt=MONEY_FMT),
        Col("pv_direct", "SUMIFS(pv_cost_amt,pv_cost_ix,@ck_ix)", n=nacc, fmt=MONEY_FMT),
        Col("pv_ok", "AND(ABS(@pv_rev-@ac_revenue)<=0.005,ABS(@pv_direct-@ac_direct_cost)<=0.005)", n=nacc),
    ]
    return cols


_STATED = ("chk_revenue_stated", "chk_provider_stated", "chk_cloud_stated")
CHK_MEMBERS = ([(n, f"{n}=TRUE") for n in ("book_recon_ok", "chk_revenue", "chk_cost", "chk_keymap", "chk_headline",
                                           "chk_capacity", "chk_idkeys", "self_f01_ok", "chk_pivot", "chk_units", "chk_credits")]
               + [(n, f'OR({n}="not_stated",{n}=TRUE)') for n in _STATED])


def check_cells():
    C = Cell
    return [
        C("ck_mapped_total", "SUMPRODUCT(ck_in_map*ck_amt)", MONEY_FMT),
        C("ck_mapped_placed", "SUM(bp_direct_cost)", MONEY_FMT),
        C("ck_mapped_not_placed", 'SUMPRODUCT(ck_in_map*(cc_class<>"in_customer_period")*ck_amt)', MONEY_FMT),
        C("chk_keymap_total", "ABS(ck_mapped_total-(ck_mapped_placed+ck_mapped_not_placed))<=0.005"),
        C("chk_keymap_dest", 'IF(NOT(decl_received),TRUE,SUMPRODUCT(ck_in_map*(cc_class="unallocated")*(1-ck_no_billing)*ck_amt)=0)'),
        C("chk_keymap", "AND(chk_keymap_total=TRUE,chk_keymap_dest=TRUE)"),
        C("chk_revenue", 'ABS(SUM(ck_rev)-SUMIFS(bp_revenue,bp_aligned,TRUE))<=0.005'),
        C("chk_cost", 'ABS(SUM(ck_cost)-SUMIFS(bp_attributed_cost,bp_aligned,TRUE))<=0.005'),
        C("chk_headline", "IF(NOT(decl_received),TRUE,AND(SUMPRODUCT(--ck_neg)=neg_count,SUMPRODUCT(ck_neg*(ck_cost-ck_rev))=neg_shortfall))"),
        C("chk_revenue_stated", 'IF(recon_revenue_stated="","not_stated",ABS(SUMIFS(bp_invoiced,bp_currency,book_currency,bp_billing_ok,TRUE)'
                                '-recon_revenue_stated)<=p_recon_tolerance*recon_revenue_stated)'),
        C("chk_provider_stated", 'IF(recon_provider_bill="","not_stated",ABS(SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,'
                                 'cost_category,"inference")-recon_provider_bill)<=p_recon_tolerance*recon_provider_bill)'),
        C("chk_cloud_stated", 'IF(recon_cloud_bill="","not_stated",ABS(SUMIFS(cc_amount,cc_hy_ok,TRUE,cc_cur,book_currency,'
                              'cost_category,"<>inference")-recon_cloud_bill)<=p_recon_tolerance*recon_cloud_bill)'),
        C("chk_capacity", "AND(ROWS(bp_id)=COUNTIF(rv_period_first,TRUE),ROWS(ac_idx)=COUNTIF(rv_acct_first,TRUE),"
                          "ROWS(pl_idx)>=MAX(1,COUNTIF(rv_plan_first,TRUE)),ROWS(cur_idx)>COUNTIF(bp_cur_first,TRUE))"),
        C("chk_idkeys", "COUNTIF(rv_key_bad,TRUE)=0"),
        C("chk_pivot", 'AND(COUNTIF(pv_ok,TRUE)=ROWS(pv_ok),ABS(SUM(pv_rev)-book_revenue)<=0.005,'
                       'ABS(SUM(pv_direct)-SUMIFS(ac_direct_cost,ac_periods,">0"))<=0.005)'),
        C("chk_units", "AND(COUNTIF(cc_unit_ok,TRUE)=ROWS(cc_unit_ok),COUNTIF(cu_dup,TRUE)=0)"),
        C("chk_credits", "ABS(SUM(oc_amount)+credits_unattributed-credits_total)<=0.005"),
        # Every member is written x=TRUE so a text or error value can never pass AND. IFERROR: a check that cannot be
        # computed counts as failed, never as an error in the send path.
        C("chk_all", "IFERROR(AND(" + ",".join(e for _, e in CHK_MEMBERS) + "),FALSE)"),
        C("chk_failed", 'TEXTJOIN(", ",TRUE,' + ",".join(f'IF(IFERROR({e},FALSE),"","{n}")' for n, e in CHK_MEMBERS) + ")"),
    ]


DISCLOSURE_COST = ["cost_missing_date", "cost_blank_amount", "cost_unparseable_amount", "cost_negative_amount",
                   "cost_conflict", "cost_duplicate_collapsed", "cost_currency_not_book",
                   "cost_straddles_periods", "cost_outside_billing_periods", "period_currency_mismatch"]
DISCLOSURE_UNALLOC = ["key_not_in_map", "shared_cost_no_confirmed_rule", "account_has_no_billing_rows", "pool_driver_missing"]
DISCLOSURE_PERIOD = ["period_billing_conflict", "revenue_blank", "invalid_money_value", "period_not_whole_months",
                     "period_outside_cost_coverage", "period_currency_mismatch", "period_no_cost_rows", "ok"]
F01_ROWS = [  # start, end, expected whole (spec F-01)
    ((1, 31), (2, 27), True), ((2, 28), (3, 30), True), ((3, 31), (4, 29), True), ((1, 29), (2, 27), True),
    ((1, 30), (2, 27), True), ((1, 1), (1, 31), True), ((1, 15), (2, 14), True), ((1, 1), (1, 30), False),
    ((1, 1), (1, 7), False), ((1, 1), (2, 27), False)]


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------

HEAD_FILL = PatternFill("solid", fgColor="DDE6F0")
INPUT_FILL = PatternFill("solid", fgColor="FFF7DB")


def _key_codes(account_id: str, nkey: int) -> tuple:
    """The sort key the workbook computes for an account code: one number per 7 character window."""
    codes = [ord(ch) for ch in account_id] + [0] * (7 * nkey)
    return tuple(sum(codes[7 * w + i] * 128 ** (6 - i) for i in range(7)) for w in range(nkey))


def key_windows(account_ids) -> int:
    """Number of 7 character key windows needed so the order is ascending by id for the longest id."""
    longest = max((len(a) for a in account_ids), default=0)
    return max(1, -(-longest // 7))


def check_account_ids(account_ids) -> int:
    """Build-time check of the tie-break key. Returns the window count; raises ValueError, naming the
    first offender, for a code point above 127 or for two distinct ids that produce identical keys."""
    ids = sorted({a for a in account_ids if a})
    for a in ids:
        bad = [ch for ch in a if ord(ch) > 127]
        if bad:
            raise ValueError(f"account id {a!r} has a code point above 127 ({bad[0]!r}); the tie-break key is ASCII only")
    nkey = key_windows(ids)
    seen: dict = {}
    for a in ids:
        k = _key_codes(a, nkey)
        if k in seen:
            raise ValueError(f"account ids {seen[k]!r} and {a!r} produce the same tie-break key")
        seen[k] = a
    return nkey


def _sizes(data: AuditData | None) -> dict:
    if data is None:
        return dict(nrev=24, ncost=24, nper=24, nacc=6, npool=2, nplan=2, ncur=4, nmonth=14, nstruct=1, nmap=5, nkey=3)
    periods, accts, plans, curs = set(), set(), set(), set()
    for r in data.revenue:
        a, s, e = r.get("account_id"), r.get("period_start"), r.get("period_end")
        if a:
            accts.add(a)
        if r.get("plan"):
            plans.add(r["plan"])
        if a and isinstance(s, date) and isinstance(e, date) and e >= s:
            periods.add((a, s, e))
            curs.add(str(r.get("currency") or "").upper())
    starts = [c["start"] for c in data.cost if isinstance(c.get("start"), date)]
    ends = [c["end"] for c in data.cost if isinstance(c.get("end"), date)]
    months = 14
    if starts and ends:
        lo, hi = min(starts), max(ends)
        months = (hi.year - lo.year) * 12 + hi.month - lo.month + 2
    return dict(nrev=max(1, len(data.revenue)), ncost=max(1, len(data.cost)), nper=max(1, len(periods)),
                nacc=max(1, len(accts)), npool=max(2, len(data.alloc_rules)), nplan=max(1, len(plans)),
                ncur=len(curs) + 2, nmonth=months, nstruct=max(1, len(data.structures)),
                nmap=max(2, len(data.keymap)), nkey=key_windows(accts))


def spec_form(formula: str) -> str:
    """A formula as the spec prints it: same text, `@@` shown as `@`, running ranges as RUN(name)."""
    return _RUN.sub(lambda m: f"RUN({m.group(1)})", formula.replace("@@", "@"))


def formula_index(fixes: Fixes = Fixes()) -> dict[str, tuple[str, bool]]:
    """name -> (formula as the spec prints it, is a single-cell array formula) for every column and
    cell the build writes with a formula. The spec's inline formula bodies are generated from this and a
    test checks that each one is present, so the spec cannot drift from the build."""
    out: dict[str, tuple[str, bool]] = {}
    for _name, _rows, cols in definition(fixes, 4, 4, 4, 4, 2, 2, 3, 14, 1):
        for c in cols:
            if c.formula is not None:
                out[c.name] = (spec_form(c.formula), c.arr)
    for c in check_cols(fixes, 2, 2, 2):
        if c.formula is not None:
            out[c.name] = (spec_form(c.formula), c.arr)
    for c in book_cells(1) + check_cells():
        out[c.name] = (spec_form(c.formula), c.arr)
    return out


def build_workbook(path: str | Path, data: AuditData | None = None, fixes: Fixes = Fixes(),
                   at: bool = False, nkey: int | None = None) -> Path:
    """nkey overrides the number of 7 character tie-break windows (tests only; the default is sized from the data)."""
    if data is not None:
        check_account_ids(r.get("account_id") for r in data.revenue)
    sz = _sizes(data)
    if nkey:
        sz["nkey"] = nkey
    nstruct = sz["nstruct"]
    sheets = definition(fixes, sz["nrev"], sz["ncost"], sz["nper"], sz["nacc"], sz["npool"], sz["nplan"],
                        sz["ncur"], sz["nmonth"], nstruct, sz["nkey"])
    reg = Registry(fixes, at)
    wb = Workbook()
    wb.remove(wb.active)
    order: list[str] = []

    # sheets with explicit capacities for the small tables
    caps = {"Inputs_Credits": 8, "Inputs_AccountMap": 4, "Inputs_Driver": 4, "Inputs_Customers": 4,
            "Inputs_Structure": nstruct, "KeyMap": sz["nmap"], "Inputs_Pilot": 4, "Inputs_CostUnits": 4}
    if data is not None:
        caps.update({"Inputs_Credits": max(2, len(data.credits)), "Inputs_AccountMap": max(2, len(data.account_map)),
                     "Inputs_Driver": max(2, len(data.driver)), "Inputs_Customers": max(2, len(data.customers)),
                     "Inputs_Structure": max(2, len(data.structures)),
                     "Inputs_Pilot": max(2, len(data.pilot)),
                     "Inputs_CostUnits": max(2, len(data.cost_units))})

    # README, Dictionary, Declaration, Params, Inputs_Recon first (front matter)
    ws_readme = wb.create_sheet("README")
    ws_dict = wb.create_sheet("Dictionary")
    ws_decl = wb.create_sheet("Declaration")
    ws_par = wb.create_sheet("Params")
    ws_rec = wb.create_sheet("Inputs_Recon")

    # first pass: create sheets, register named ranges
    layout: dict[str, tuple] = {}
    for name, rows, cols in sheets:
        ws = wb.create_sheet(name)
        rows = rows or caps.get(name, 1)
        layout[name] = (ws, rows, cols)
        for i, col in enumerate(cols, start=1):
            reg.add(col.name, name, i, 2, 1 + (col.n or rows))
    ws_book = wb.create_sheet(BOOK_CELL_SHEET)
    ws_check = wb.create_sheet("Check")
    ws_out = wb.create_sheet("Out_Disclosure")
    ws_tail = wb.create_sheet("Out_Tail")
    ws_self = wb.create_sheet("Selftest")

    # check columns sit on the Check sheet next to their cells
    chk = check_cols(fixes, sz["nacc"], sz["ncost"], sz["nrev"])
    layout["Check"] = (ws_check, 1, chk)
    for i, col in enumerate(chk, start=1):
        reg.add(col.name, "Check", i, 2, 1 + col.n)

    # single cells: Calc_Book
    cells = book_cells(nstruct)
    for i, c in enumerate(cells, start=1):
        reg.add(c.name, BOOK_CELL_SHEET, 2, i + 1, i + 1)
    ccells = check_cells()
    base = len(chk) + 2
    for i, c in enumerate(ccells, start=1):
        reg.add(c.name, "Check", base + 1, i + 1, i + 1)

    # front matter single cells
    decl = (data.declaration if data else {}) or {}
    ws_decl["A1"], ws_decl["B1"] = "Upload declaration (ADR-007)", "Value"
    ws_decl["A2"], ws_decl["B2"] = "decl_received (TRUE only when the written declaration is on file)", bool(decl.get("received", False))
    ws_decl["A3"], ws_decl["B3"] = "decl_date", decl.get("date")
    ws_decl["A4"], ws_decl["B4"] = "decl_role (role of the person, no name)", decl.get("role", "")
    ws_decl["A6"] = ("The cost file is declared_cost only through this declaration. Without it every "
                     "revenue-less-cost figure refuses and no account-level figure exists.")
    ws_decl["B3"].number_format = DATE_FMT
    ws_decl["A8"], ws_decl["B8"] = "audit_slug (the audit's slug only, no customer name; method log)", decl.get("slug", "")
    ws_decl["A9"], ws_decl["B9"] = "audit_date (method log)", decl.get("audit_date")
    ws_decl["B9"].number_format = DATE_FMT
    reg.add("audit_slug", "Declaration", 2, 8, 8)
    reg.add("audit_date", "Declaration", 2, 9, 9)
    reg.add("decl_received", "Declaration", 2, 2, 2)
    reg.add("decl_date", "Declaration", 2, 3, 3)
    reg.add("decl_role", "Declaration", 2, 4, 4)

    params = [("p_unalloc_cap", 0.20, "unallocated share of valid cost above which the readout is an upper bound (F12)"),
              ("p_alloc_caution", 0.30, "allocated share at or above which the caution prints"),
              ("p_min_accounts", 15, "accounts needed for any book percentage and any median"),
              ("p_min_accounts_p90", 20, "accounts needed for a 90th percentile"),
              ("p_breakeven_min_periods", 3, "aligned periods per account for break-even"),
              ("p_near_headroom", 1.25, "break-even usage over current usage below which a break-even account is near break-even"),
              ("p_band_thin_max", 0.30, "result as a share of revenue at or below which a non-negative account is thin"),
              ("p_recon_tolerance", 0.01, "tolerance for the customer's stated totals (F-10); set at Day 1"),
              ("p_top_n", 5, "accounts in the top-customer concentration figure (F-12); capped at the scored accounts")]
    ws_par["A1"], ws_par["B1"], ws_par["C1"] = "parameter", "value", "meaning"
    for i, (n, v, note) in enumerate(params, start=2):
        v = (data.params.get(n, v) if data else v)
        ws_par.cell(i, 1, n); ws_par.cell(i, 2, v); ws_par.cell(i, 3, note)
        reg.add(n, "Params", 2, i, i)

    rec = (data.recon if data else {}) or {}
    ws_rec["A1"], ws_rec["B1"] = "stated total", "value"
    for i, n in enumerate(["recon_revenue_stated", "recon_provider_bill", "recon_cloud_bill"], start=2):
        ws_rec.cell(i, 1, n); ws_rec.cell(i, 2, rec.get(n))
        reg.add(n, "Inputs_Recon", 2, i, i)

    # write the named ranges
    for name, ref in reg.names.items():
        wb.defined_names[name] = DefinedName(name, attr_text=ref)

    # second pass: write inputs and formulas
    for name, (ws, rows, cols) in layout.items():
        for i, col in enumerate(cols, start=1):
            h = ws.cell(1, i, col.head or col.name)
            h.font = Font(bold=True); h.fill = HEAD_FILL
            ws.column_dimensions[get_column_letter(i)].width = max(14, min(34, len(col.name) + 4))
            n = col.n or rows
            for r in range(2, n + 2):
                cell = ws.cell(r, i)
                if col.formula is not None:
                    text = "=" + reg.expand(col.formula, r, col.arr)
                    if col.arr:
                        ref = f"{get_column_letter(i)}{r}"
                        ws[ref] = ArrayFormula(ref, text)
                    else:
                        cell.value = text
                elif col.const is not None:
                    cell.value = col.const
                    cell.fill = INPUT_FILL
                if col.fmt:
                    cell.number_format = col.fmt
        ws.freeze_panes = "A2"
    if data is not None:
        _fill_inputs(layout, data)
    _fill_method_log(layout["Out_MethodLog"][0])

    for i, c in enumerate(cells, start=1):
        ws_book.cell(i + 1, 1, c.name).font = Font(bold=True)
        cell = ws_book.cell(i + 1, 2)
        cell.value = "=" + reg.expand(c.formula, i + 1, False)
        if c.fmt:
            cell.number_format = c.fmt
        ws_book.cell(i + 1, 3, c.note)
    ws_book.cell(1, 1, "figure"); ws_book.cell(1, 2, "value"); ws_book.cell(1, 3, "label")
    ws_book.column_dimensions["A"].width = 32; ws_book.column_dimensions["B"].width = 26

    # Check cells
    ws_check.cell(1, base, "check").font = Font(bold=True)
    ws_check.cell(1, base + 1, "value").font = Font(bold=True)
    for i, c in enumerate(ccells, start=1):
        ws_check.cell(i + 1, base, c.name)
        cell = ws_check.cell(i + 1, base + 1)
        cell.value = "=" + reg.expand(c.formula, i + 1, False)
        if c.fmt:
            cell.number_format = c.fmt
    ws_check.column_dimensions[get_column_letter(base)].width = 26

    _write_disclosure(ws_out, reg)
    _write_tail(ws_tail)
    _write_selftest(ws_self, reg)
    _write_front(ws_readme, ws_dict, fixes)

    for k, extra in enumerate(("Out_Credits", "Out_MethodLog"), start=1):    # the readout tables sit together after Out_Tail
        ws_extra = wb[extra]
        wb._sheets.remove(ws_extra)
        wb._sheets.insert(wb.sheetnames.index("Out_Tail") + k, ws_extra)
    wb.calculation.fullCalcOnLoad = True
    path = Path(path)
    wb.save(path)
    return path


def _fill_inputs(layout: dict, data: AuditData) -> None:
    def put(sheet: str, rows: list[dict], fields: list[str], text_cols: set[str] = frozenset()):
        ws = layout[sheet][0]
        for r, row in enumerate(rows, start=2):
            for c, f in enumerate(fields, start=1):
                v = row.get(f)
                if v is None or v == "":
                    continue
                cell = ws.cell(r, c, v)
                if isinstance(v, date):
                    cell.number_format = DATE_FMT
                if f in text_cols:
                    cell.number_format = "@"
    put("Inputs_Revenue", data.revenue, REV_FIELDS)
    put("Inputs_Cost", data.cost, COST_FIELDS, {"amount"})
    put("KeyMap", data.keymap, ["customer_key_type", "customer_key", "source_record_id"])
    put("AllocRules", data.alloc_rules, ["pool_id", "pool_category", "pool_vendor", "pool_line", "rule_id",
                                         "confirmed", "confirmed_role", "confirmed_on", "alt_rule_id", "alt_confirmed"])
    put("Inputs_Credits", data.credits, ["account_id", "date", "amount", "reason", "note_type"])
    put("Inputs_CostUnits", data.cost_units, ["vendor", "unit"])
    put("Inputs_AccountMap", data.account_map, ["account_id", "customer_code"])
    put("Inputs_Driver", data.driver, ["account_id", "month", "amount"])
    put("Inputs_Customers", data.customers, ["account_id", "pilot_ended", "pilot_converted"])
    put("Inputs_Pilot", data.pilot, ["account_id", "period_start", "class"])
    put("Inputs_Structure", data.structures, ["name", "platform_fee", "allowance", "overage_rate", "commit", "cap"])


def _fill_method_log(ws) -> None:
    """The method-log rows: one per spec formula and threshold. ml_formula prints the spec's body for each named
    formula (generated from the build); ml_sensitivity_pct and ml_date_slug are live formulas."""
    fidx = formula_index()
    cols = {c.name: i for i, c in enumerate(definition(Fixes(), 2, 2, 2, 2, 2, 2, 2, 2, 1)[-1][2], start=1)}
    for r, (ref, step, rule, keys, inputs, judgement, alternative, basis) in enumerate(METHOD_LOG, start=2):
        formula = "\n".join(f"{k} = {fidx[k][0]}" for k in keys) if keys else "(a parameter on the Params sheet, no formula)"
        for name, val in (("ml_id", f"ML-{r - 1:03d}"), ("ml_ref", ref), ("ml_step", step), ("ml_rule", rule),
                          ("ml_formula", formula), ("ml_inputs", inputs), ("ml_judgement", judgement),
                          ("ml_alternative", alternative), ("ml_basis_label", basis)):
            ws.cell(r, cols[name], val)
        ws.cell(r, cols["ml_formula"]).alignment = Alignment(wrap_text=True, vertical="top")


def _write_disclosure(ws, reg: Registry) -> None:
    ws["A1"], ws["B1"], ws["C1"] = "cost row reason", "rows", "dollars"
    r = 2
    for key in DISCLOSURE_COST:
        ws.cell(r, 1, key)
        ws.cell(r, 2, f'=COUNTIFS(cc_flag,A{r})')
        ws.cell(r, 3, f'=SUMIFS(cc_amount,cc_flag,A{r})')
        r += 1
    r += 1
    ws.cell(r, 1, "unallocated line, by reason"); ws.cell(r, 2, "rows"); ws.cell(r, 3, "dollars"); r += 1
    for key in DISCLOSURE_UNALLOC:
        ws.cell(r, 1, key)
        ws.cell(r, 2, f'=COUNTIFS(cc_unalloc_reason,A{r},cc_cur,book_currency)')
        ws.cell(r, 3, f'=SUMIFS(cc_amount,cc_unalloc_reason,A{r},cc_cur,book_currency)')
        r += 1
    ws.cell(r, 1, "pool_cost_period_not_monthly"); ws.cell(r, 3, "=book_unalloc_pool_longperiod"); r += 2
    ws.cell(r, 1, "billing period reason"); ws.cell(r, 2, "periods"); ws.cell(r, 3, "revenue (revenue-only)"); r += 1
    for key in DISCLOSURE_PERIOD:
        ws.cell(r, 1, key)
        ws.cell(r, 2, f'=COUNTIFS(bp_flag,A{r})')
        ws.cell(r, 3, f'=SUMIFS(bp_invoiced,bp_flag,A{r})')
        r += 1
    ws.column_dimensions["A"].width = 34


def _write_tail(ws) -> None:
    ws["A1"], ws["B1"], ws["C1"], ws["D1"] = "cost decile", "cost share", "revenue share", "cumulative cost share"
    for d in range(1, 11):
        r = d + 1
        ws.cell(r, 1, d)
        ws.cell(r, 2, f'=IF(SUMIFS(ac_attributed_cost,ac_periods,">0")=0,"not_provided",'
                      f'SUMIFS(ac_attributed_cost,ac_decile,A{r})/SUMIFS(ac_attributed_cost,ac_periods,">0"))')
        ws.cell(r, 3, f'=IFERROR(SUMIFS(ac_revenue,ac_decile,A{r})/SUMIFS(ac_revenue,ac_periods,">0"),"not_provided")')
        ws.cell(r, 4, f'=IFERROR(SUMIFS(ac_attributed_cost,ac_decile,"<="&A{r})/SUMIFS(ac_attributed_cost,ac_periods,">0"),"not_provided")')
    ws["A13"] = "Cost shares carry the label: " + LABEL_DECLARED_COST + ". Revenue shares are revenue-only."


def _write_selftest(ws, reg: Registry) -> None:
    """The ten F-01 rows, run through the same whole-month formula (explicit cell references)."""
    heads = ["start", "end", "expected", "nxt", "n", "eom_s", "eom_n", "whole", "pass"]
    for i, h in enumerate(heads, start=1):
        ws.cell(1, i, h).font = Font(bold=True)
    for k, ((sm, sd), (em, ed), exp) in enumerate(F01_ROWS):
        r = k + 2
        ws.cell(r, 1, date(2026, sm, sd)).number_format = DATE_FMT
        ws.cell(r, 2, date(2026, em, ed)).number_format = DATE_FMT
        ws.cell(r, 3, exp)
        ws.cell(r, 4, f"=B{r}+1").number_format = DATE_FMT
        ws.cell(r, 5, f"=(YEAR(D{r})-YEAR(A{r}))*12+MONTH(D{r})-MONTH(A{r})")
        ws.cell(r, 6, f"=DAY(EOMONTH(A{r},0))")
        ws.cell(r, 7, f"=DAY(EOMONTH(D{r},0))")
        ws.cell(r, 8, f"=AND(E{r}>=1,IF(DAY(A{r})<F{r},MIN(DAY(A{r}),G{r})=DAY(D{r}),IF(DAY(D{r})=G{r},TRUE,DAY(D{r})>=DAY(A{r}))))")
        ws.cell(r, 9, f"=(H{r}=C{r})")
    last = len(F01_ROWS) + 1
    ws.cell(last + 2, 1, "self_f01_ok")
    ws.cell(last + 2, 2, f"=AND(I2:I{last})")
    reg.add("self_f01_ok", "Selftest", 2, last + 2, last + 2)
    ws.column_dimensions["A"].width = 14
    # name added after the first defined_names pass: define now
    ws.parent.defined_names["self_f01_ok"] = DefinedName("self_f01_ok", attr_text=reg.names["self_f01_ok"])


def _write_front(ws_readme, ws_dict, fixes: Fixes) -> None:
    lines = [
        "AI pricing audit workbook (generated, do not edit by hand).",
        "Generated by tools/build_audit_workbook.py from gtm/ai-margin-audit-workbook-spec.md.",
        "Named ranges are sized to the data. Re-run the script with the customer's export to size every sheet;",
        "the file holds no cached values and is meaningful only after a spreadsheet engine recalculates it.",
        "Every revenue-less-cost figure carries the label: " + LABEL_DECLARED_COST + ".",
        "Unallocated cost is its own line and is in no account total.",
        "Matching is exact and case-sensitive: keys are opaque, and * ? ~ are ordinary characters.",
        "Pre-send checks: Check!chk_all must read TRUE (it includes the Selftest sheet, F-01, and the raw-row pivot chk_pivot).",
        "Calc_Book!readout_state reads checks_failed whenever chk_all is FALSE; nothing is sent in that state.",
        "Cost units: fill in Inputs_CostUnits, one row per vendor in the cost file, unit dollars or cents, from the customer's dictionary.",
        "Check!chk_units fails while a vendor has no declared unit. It cannot know that a declared unit is right: a wrong one shows only against stated totals.",
        "Check!chk_failed names every failing or erroring check.",
        "Account ids must be ASCII (code points up to 127); the build stops on anything else.",
        "Tested size: 360 revenue rows, 766 cost rows, 31 accounts, 359 periods, 2 allocation pools (718 allocation rows).",
        "Measured on the PK-118 build: a full recalculation took about 7 seconds in Excel for that size. PK-122 added columns (the raw-row pivot, readout outputs) and did not re-measure.",
        "ESTIMATE, not measured: the per-row SUMPRODUCT and EXACT scans make the cost grow roughly with the square of the row count,",
        "so about 10,000 cost rows is expected to take minutes. Re-run the known-answer test before relying on a larger book.",
        "Declaration: decl_received is FALSE until the customer's written declaration is entered. Until it is entered, the readout refuses.",
    ]
    for i, t in enumerate(lines, start=1):
        ws_readme.cell(i, 1, t)
    ws_readme.column_dimensions["A"].width = 110
    ws_dict["A1"], ws_dict["B1"] = "column or term", "meaning as stated by the customer"
    ws_dict["A2"], ws_dict["B2"] = "(Day 1)", "Fill from the customer's field dictionary. No names, emails, keys or free text."
    ws_dict.column_dimensions["A"].width = 30
    ws_dict.column_dimensions["B"].width = 90


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-o", "--out", default="gtm/ai-margin-audit-workbook.xlsx")
    ap.add_argument("--load-dir", help="folder with billing-cost-plus.csv, cost.csv, key-map.csv (synthetic layout)")
    ap.add_argument("--billing", default="billing-cost-plus.csv")
    ap.add_argument("--declared-on", help="YYYY-MM-DD the customer's written declaration was received (needs --declared-role)")
    ap.add_argument("--declared-role", help="role of the person who made the declaration, no name (needs --declared-on)")
    ap.add_argument("--cost", default="cost.csv")
    ap.add_argument("--cost-unit", action="append", default=[], metavar="VENDOR=dollars|cents",
                    help="the unit of one vendor's cost lines; repeat per vendor. A vendor left out is listed in "
                         "Inputs_CostUnits with no unit and Check!chk_units fails until the analyst fills it in")
    ap.add_argument("--audit-slug", help="the audit's slug only, no customer name (method log)")
    ap.add_argument("--audit-date", help="YYYY-MM-DD of the audit (method log)")
    ap.add_argument("--excel-at", action="store_true",
                    help="write same-row references as the Excel @ operator (_xlfn.SINGLE); Excel only")
    args = ap.parse_args(argv)
    decl = {}
    if args.declared_role is not None:
        args.declared_role = args.declared_role.strip()
        if not args.declared_role:
            ap.error("--declared-role is empty; give the role of the person who made the declaration, no name")
    if args.declared_on and args.declared_role:
        decl = {"received": True, "date": datetime.strptime(args.declared_on, "%Y-%m-%d").date(),
                "role": args.declared_role}
    elif args.declared_on or args.declared_role:
        ap.error("--declared-on and --declared-role must be given together; without both the declaration stays FALSE")
    data = (load_synthetic_export(Path(args.load_dir), args.billing, args.cost, declaration=decl)
            if args.load_dir else None)
    if data is not None and args.audit_slug:
        data.declaration["slug"] = args.audit_slug.strip()
    if data is not None and args.audit_date:
        data.declaration["audit_date"] = datetime.strptime(args.audit_date, "%Y-%m-%d").date()
    if data is not None:
        units = {}
        for spec_ in args.cost_unit:
            vendor, _, unit = spec_.rpartition("=")
            if not vendor or unit not in ("dollars", "cents"):
                ap.error(f"--cost-unit {spec_!r}: expected VENDOR=dollars or VENDOR=cents")
            if vendor in units:
                ap.error(f"--cost-unit given twice for vendor {vendor!r}; give each vendor once")
            units[vendor] = unit
        vendors = sorted({c["vendor"] for c in data.cost})
        unknown = sorted(set(units) - set(vendors))
        if unknown:
            ap.error(f"--cost-unit names vendors that are not in the cost export: {unknown}")
        data.cost_units = [{"vendor": v, "unit": units.get(v)} for v in vendors]
    out = build_workbook(args.out, data, at=args.excel_at)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

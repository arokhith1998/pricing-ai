"""PK-118: the generated audit workbook, recalculated by a real spreadsheet
engine, reproduces the planted answer key (data/synthetic/cost-export).

Engine: Microsoft Excel through PowerShell COM when present (Windows), else
LibreOffice headless (soffice). The values are read back with openpyxl from the
engine's own saved file. openpyxl never computes anything here. If neither
engine exists the module skips with the reason, and CI installs LibreOffice so
it does not skip there. Set PK118_ENGINE=excel|libreoffice to force one.

Mechanics rows (spec section 5, "Excel mechanics"): each planted row lives in
the test fixture, and a mutant build that restores the spec's original
construction (Fixes(c|d|k=False)) must FAIL the same planted checks."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_audit_workbook as B  # noqa: E402

EXPORT = ROOT / "data" / "synthetic" / "cost-export"
KEY = json.loads((EXPORT / "answer-key.json").read_text(encoding="utf-8"))
EXCEL = Path(r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE")

_PS = r"""
param([string]$In,[string]$Out)
$ErrorActionPreference='Stop'
$xl=$null
try{
 $xl=New-Object -ComObject Excel.Application
 $xl.Visible=$false; $xl.DisplayAlerts=$false
 $wb=$xl.Workbooks.Open($In)
 $ok=$false
 for($i=0;$i -lt 30 -and -not $ok;$i++){ try{ $xl.CalculateFullRebuild(); $ok=$true } catch { Start-Sleep -Seconds 2 } }
 if(-not $ok){ throw 'calculation was rejected' }
 while($xl.CalculationState -ne 0){ Start-Sleep -Milliseconds 500 }
 $wb.SaveAs($Out,51)
 $wb.Close($false)
} finally { if($xl){ $xl.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($xl) } }
"""


def _engine() -> str | None:
    forced = os.environ.get("PK118_ENGINE", "").lower()
    if forced in ("excel", "libreoffice"):
        return forced
    if sys.platform == "win32" and EXCEL.exists():
        return "excel"
    if shutil.which("soffice") or shutil.which("libreoffice"):
        return "libreoffice"
    return None


ENGINE = _engine()
pytestmark = pytest.mark.skipif(
    ENGINE is None, reason="no spreadsheet engine: needs Microsoft Excel (Windows) or LibreOffice (soffice)")


def recalc(src: Path, dst: Path) -> None:
    if ENGINE == "excel":
        ps = dst.parent / "recalc.ps1"
        ps.write_text(_PS, encoding="utf-8")
        for attempt in range(3):   # Excel COM sometimes rejects the first call right after a prior quit
            r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps),
                                "-In", str(src), "-Out", str(dst)], timeout=600, capture_output=True, text=True)
            if r.returncode == 0 and dst.exists():
                break
            time.sleep(5)
        else:
            raise RuntimeError(f"Excel recalculation failed: {r.stdout}{r.stderr}")
    else:
        exe = shutil.which("soffice") or shutil.which("libreoffice")
        out = dst.parent / "lo_out"
        out.mkdir(exist_ok=True)
        profile = dst.parent / "lo_profile"
        subprocess.run([exe, f"-env:UserInstallation={profile.as_uri()}", "--headless", "--calc",
                        "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(out), str(src)],
                       check=True, timeout=900)
        shutil.move(str(out / src.name), str(dst))


class Book:
    """Recalculated workbook: named ranges resolved to value lists."""

    def __init__(self, path: Path):
        self.vals = openpyxl.load_workbook(path, data_only=True)
        self.names = {n: d.attr_text for n, d in openpyxl.load_workbook(path).defined_names.items()}

    def col(self, name: str) -> list:
        m = re.match(r"'?([^'!]+)'?!\$([A-Z]+)\$(\d+)(?::\$([A-Z]+)\$(\d+))?", self.names[name])
        ws, c, r1 = self.vals[m.group(1)], m.group(2), int(m.group(3))
        r2 = int(m.group(5) or r1)
        return [ws[f"{c}{r}"].value for r in range(r1, r2 + 1)]

    def cell(self, name: str):
        return self.col(name)[0]


_cache: dict = {}


def run(tag: str, data: B.AuditData, fixes: B.Fixes = B.Fixes(), at: bool = False) -> Book:
    if tag not in _cache:
        work = Path(tempfile.mkdtemp(prefix=f"pk118_{tag}_"))
        src, dst = work / "in.xlsx", work / "out.xlsx"
        B.build_workbook(src, data, fixes, at=at)
        recalc(src, dst)
        _cache[tag] = Book(dst)
    return _cache[tag]


def num(x) -> float:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else float("nan")


def close(a, b, tol=0.005) -> bool:
    return isinstance(a, (int, float)) and not isinstance(a, bool) and abs(a - b) <= tol


# --- fixtures ---------------------------------------------------------------

POOL_RULE = {"pool_id": "shared_storage", "pool_category": "storage", "rule_id": "proportional_to_usage_units",
             "confirmed": True, "confirmed_role": "finance lead", "confirmed_on": date(2026, 12, 1)}


def base(billing="billing-cost-plus.csv", fill="cost_plus", pool=False) -> B.AuditData:
    d = B.load_synthetic_export(EXPORT, billing=billing)
    key = KEY["accounts"]
    scored_rev = sum(Decimal(v["revenue_total"]) for v in key.values() if v["status"] == "scored")
    scored_rev += sum(Decimal(f[fill]["revenue_total"]) for f in KEY["filler_accounts"].values())
    billing_ok_rev = scored_rev + Decimal(key["sub_nocost"]["revenue_total"])
    pools = KEY["attribution"]["pools"]
    cloud = Decimal(pools["shared_compute"]["amount"]) + Decimal(pools["shared_storage"]["amount"])
    d.recon = {"recon_revenue_stated": float(billing_ok_rev),
               "recon_provider_bill": float(Decimal(KEY["book_cost"]["amount"]) - cloud),
               "recon_cloud_bill": float(cloud)}
    if pool:
        d.alloc_rules = [dict(POOL_RULE)]
    return d


def _month(y, m, d1=None):
    from calendar import monthrange
    return date(y, m, 1), date(y, m, monthrange(y, m)[1])


def _rev(acct, months, units=100000.0):
    rows = []
    for m in months:
        s, e = _month(2026, m)
        rows.append({"account_id": acct, "period_start": s, "period_end": e, "currency": "USD",
                     "list_amount": 1000.0, "invoiced_amount": 1000.0, "discount_amount": 0.0,
                     "credit_amount": 0.0, "usage_units": units, "usage_amount": 0.0,
                     "plan": "standard", "line_type": "recurring"})
    return rows


def _cost(key, ktype, amount, month, line="claude-large"):
    s, e = _month(2026, month)
    return {"vendor": "anthropic", "category": "inference", "line": line, "customer_key": key,
            "customer_key_type": ktype, "start": s, "end": e, "currency": "USD", "amount": amount}


LONG = "L" * 260
# expected attributed cost per planted account (planted rows only)
PLANTED_COST = {"pk118_wa": 60.0, "pk118_w*": 400.0, "pk118_qa": 40.0, "pk118_q?": 400.0, "pk118~t": 200.0,
                "PK118_Case": 280.0, "pk118_case": 28.0, "pk118_tie_a": 100.0, "pk118_tie_b": 100.0}


def planted(pool=False) -> B.AuditData:
    d = base(pool=pool)
    # revenue: the plain account comes BEFORE its wildcard or case twin, so an
    # engine that matches wildcards or ignores case merges the twin into it
    for a in ["pk118_wa", "pk118_w*", "pk118_qa", "pk118_q?", "pk118~t", "PK118_Case", "pk118_case"]:
        d.revenue += _rev(a, [1, 2, 3, 4])
    for a in ["pk118_tie_a", "pk118_tie_b"]:
        d.revenue += _rev(a, [1, 2, 3])
    per_month = {"pk118_wa": 10, "pk118_w*": 100, "pk118_qa": 10, "pk118_q?": 100, "pk118~t": 50,
                 "PK118_Case": 70, "pk118_case": 7}
    for a, v in per_month.items():
        for m in [1, 2, 3, 4]:
            d.cost.append(_cost(a, "source_record_id", f"{v:.2f}", m))
    for a in ["pk118_tie_a", "pk118_tie_b"]:
        for m, v in zip([1, 2, 3], ["33.33", "33.33", "33.34"]):
            d.cost.append(_cost(a, "source_record_id", v, m))
    # (K) two cost lines whose identity differs only after character 255, and an exact copy of the first
    d.cost.append(_cost("pk118_wa", "source_record_id", "5.00", 1, line=LONG + "a"))
    d.cost.append(_cost("pk118_wa", "source_record_id", "6.00", 1, line=LONG + "b"))
    d.cost.append(_cost("pk118_wa", "source_record_id", "5.00", 1, line=LONG + "a"))
    # (K) a key that differs from a mapped key only by case is NOT mapped
    d.keymap.append({"customer_key_type": "api_key_id", "customer_key": "Key_C", "source_record_id": "PK118_Case"})
    d.cost.append(_cost("key_c", "api_key_id", "3.00", 1))
    # (D) last row of a long file, mapped by the LAST row of a short key map
    d.keymap.append({"customer_key_type": "api_key_id", "customer_key": "pk118_last_key", "source_record_id": "pk118_wa"})
    d.cost.append(_cost("pk118_last_key", "api_key_id", "9.00", 2))
    if pool:
        # (C) a ten million dollar pool split 4:1:1. The three remainders are mathematically equal
        # (.6667 of a cent) but carry float noise near 3e-8, so only an exact tie-break by id is right:
        # the 4 share and the first 1 share get the two leftover cents.
        for a, drv in (("pk118_al_a", 4), ("pk118_al_b", 1), ("pk118_al_c", 1)):
            d.revenue += _rev(a, [1])
            d.cost.append(_cost(a, "source_record_id", "10.00", 1))
            d.driver.append({"account_id": a, "month": date(2026, 1, 1), "amount": float(drv)})
        s1, e1 = _month(2026, 1)
        d.cost.append({"vendor": "aws", "category": "other", "line": "pk118-pool", "customer_key": "",
                       "customer_key_type": "", "start": s1, "end": e1, "currency": "USD", "amount": "10000000.00"})
        d.alloc_rules.append({"pool_id": "pk118_pool", "pool_category": "other",
                              "rule_id": "proportional_to_customer_driver", "confirmed": True,
                              "confirmed_role": "finance lead", "confirmed_on": date(2026, 12, 1)})
    return d


def planted_failures(bk: Book, pool: bool) -> list[str]:
    """Checks specific to the planted rows. Empty list means every mechanic held."""
    bad: list[str] = []
    ids, cost, rev = bk.col("ac_id"), bk.col("ac_attributed_cost"), bk.col("ac_revenue")
    if not pool:
        got = {i: (c, r) for i, c, r in zip(ids, cost, rev)}
        for a, exp in PLANTED_COST.items():
            c, r = got.get(a, (None, None))
            if not close(c, exp):
                bad.append(f"K/C cost {a}: {c} != {exp}")
            if not close(r, 3000.0 if "tie" in a else 4000.0):
                bad.append(f"K revenue {a}: {r}")
        # the 255-character rows are two distinct lines and one collapsed copy
        flags = bk.col("cc_flag")
        if flags.count("cost_duplicate_collapsed") != 8:
            bad.append(f"K duplicate_collapsed {flags.count('cost_duplicate_collapsed')} != 8")
        keys, why = bk.col("customer_key"), bk.col("cc_unalloc_reason")
        i = keys.index("key_c")
        if why[i] != "key_not_in_map":
            bad.append(f"K case-sensitive key: {why[i]}")
        # (C) cost rank is a pure function of the per-month cost, ties share a rank
        pm = {a: round(p, 6) for a, p, n in zip(ids, bk.col("ac_cost_pm"), bk.col("ac_periods"))
              if isinstance(p, (int, float)) and n and n > 0}
        ranks = dict(zip(ids, bk.col("ac_cost_rank")))
        for a, p in pm.items():
            exp = 1 + sum(1 for q in pm.values() if q > p)
            if ranks.get(a) != exp:
                bad.append(f"C rank {a}: {ranks.get(a)} != {exp}")
    else:
        pool_total = Decimal(KEY["attribution"]["pools"]["shared_storage"]["amount"]) + Decimal("10000000.00")
        if not close(bk.cell("book_placed_alloc") + bk.cell("book_unalloc_pool_longperiod"), float(pool_total)):
            bad.append(f"D allocated {bk.cell('book_placed_alloc')} != {pool_total}")
        if bk.cell("book_recon_ok") is not True:
            bad.append("D book_recon_ok")
        # (C) equal drivers split to the cent, the leftover cent goes to the lower id
        acc, mon, amt = bk.col("al_account"), bk.col("al_month"), bk.col("al_amount")
        per = defaultdict(dict)
        for a, m, x, pl in zip(acc, mon, amt, bk.col("al_pool")):
            if isinstance(x, (int, float)) and x:
                per[m][(pl, a)] = round(x * 100)
        pm_totals = defaultdict(int)
        for k, v in zip(bk.col("cc_month"), zip(bk.col("cost_category"), bk.col("cc_hy_ok"), bk.col("cc_amount"))):
            if v[0] in ("storage", "other") and v[1] is True:
                pm_totals[k] += round(v[2] * 100)
        for m, shares in per.items():
            if sum(shares.values()) != pm_totals[m]:
                bad.append(f"C pool-month {m}: {sum(shares.values())} != {pm_totals[m]}")
        # the planted 4:1:1 pool, read by pool name
        planted_pool = {a: round(x * 100) for a, p_, x in zip(acc, bk.col("al_pool"), amt)
                        if p_ == "pk118_pool" and isinstance(x, (int, float)) and x}
        if planted_pool != {"pk118_al_a": 666666667, "pk118_al_b": 166666667, "pk118_al_c": 166666666}:
            bad.append(f"C tie-break {planted_pool}")
    return bad


# --- known answer: shared export -------------------------------------------

@pytest.mark.parametrize("billing,fill", [("billing-cost-plus.csv", "cost_plus"), ("billing-held.csv", "held")])
def test_known_answer_per_account_and_period(billing, fill):
    bk = run(f"base_{fill}", base(billing, fill))
    assert bk.cell("book_currency") == "USD"
    assert bk.cell("book_periods") == 359 and bk.cell("book_billing_rows") == 360
    assert bk.cell("book_cost_rows") == 766 and bk.cell("book_cost_valid_rows") == 751
    assert len(bk.col("ac_id")) == 31
    ids = bk.col("ac_id")
    by = {i: k for k, i in enumerate(ids)}
    g = lambda n, a: bk.col(n)[by[a]]
    # per period, for every scored named account
    per = defaultdict(list)
    for a, s, al, rn, pct in zip(bk.col("bp_account"), bk.col("bp_start"), bk.col("bp_aligned"),
                                 bk.col("bp_result_num"), bk.col("bp_result_pct")):
        if al is True:
            per[a].append((s, rn, pct))
    for sid, v in KEY["accounts"].items():
        if v["status"] == "scored":
            assert close(g("ac_revenue", sid), float(v["revenue_total"])), sid
            assert close(g("ac_attributed_cost", sid), float(v["cost_total"])), sid
            assert close(g("ac_result", sid), float(v["result_total"])), sid
            assert g("ac_periods", sid) == v["scored_periods"], sid
            assert g("ac_neg", sid) is v["negative"] and g("ac_persistent", sid) is v["persistent"], sid
            assert g("ac_neg_periods", sid) == v["negative_periods"], sid
            rows = sorted(per[sid])
            assert [round(r[1], 2) for r in rows] == [float(x) for x in v["result_by_period"]], sid
            for r, pct in zip(rows, v["result_pct_by_period"]):
                assert (r[2] == "zero_revenue") if pct is None else close(r[2], float(pct), 0.00005), sid
        else:
            assert g("ac_periods", sid) == 0 and g("ac_band", sid) == "not_scored", sid
    for sid, f in KEY["filler_accounts"].items():
        k = f[fill]
        assert close(g("ac_revenue", sid), float(k["revenue_total"])), sid
        assert close(g("ac_attributed_cost", sid), float(k["cost_total"])), sid
        assert close(g("ac_result", sid), float(k["result_total"])), sid
    # the two planted negative accounts, nothing else
    neg = [a for a, n in zip(ids, bk.col("ac_neg")) if n is True]
    assert sorted(neg) == sorted(KEY["negative_accounts"]) and bk.cell("neg_count") == 2
    # break-even per customer (MA-01, MA-02, near-break-even MA-04)
    for sid in ("sub_heavy_1", "sub_heavy_2", "sub_near"):
        v = KEY["accounts"][sid]
        assert round(g("ac_be_usage", sid)) == v["break_even_units"], sid
        assert close(g("ac_headroom", sid), float(v["headroom"]), 0.00005), sid
        assert close(g("ac_c", sid), float(v["cost_per_unit"]), 0.00005), sid


def test_known_answer_book_totals_exclusions_and_checks():
    bk = run("base_cost_plus", base())
    a = KEY["attribution"]
    assert close(bk.cell("book_valid_cost"), float(KEY["book_cost"]["amount"]))      # 425,398.50
    assert close(bk.cell("book_unalloc_cost"), float(a["not_attributable"]["amount"]))  # 124,446.26
    direct = bk.cell("book_placed_direct") + bk.cell("book_excluded_cost")
    assert close(direct, float(a["direct"]["amount"]))                               # 300,952.24
    assert close(bk.cell("book_unalloc_share"), float(a["not_attributable"]["share"]), 0.00005)
    assert bk.cell("readout_state") == "upper_bound" and a["upper_bound"] is True
    ids = bk.col("ac_id")
    rv = dict(zip(ids, bk.col("ac_revenue")))
    assert close(rv["sub_heavy_1"], 36000) and close(rv["sub_heavy_2"], 60000)
    # reconciliation checks, all TRUE
    for name in ("book_recon_ok", "chk_revenue", "chk_cost", "chk_keymap", "chk_keymap_total", "chk_keymap_dest",
                 "chk_headline", "chk_revenue_stated", "chk_provider_stated", "chk_cloud_stated",
                 "chk_capacity", "self_f01_ok", "chk_all"):
        assert bk.cell(name) is True, name
    assert bk.cell("book_recon_gap") == pytest.approx(0, abs=1e-6)
    # cost-row exclusions by reason (key counts rows of the accounts that are not the currency-mismatch account)
    flags, amt, acct = bk.col("cc_flag"), bk.col("cc_amount"), bk.col("cc_account")
    for reason, exp in KEY["exclusions"]["cost_rows"].items():
        rows = [i for i, f in enumerate(flags) if f == reason and acct[i] != "sub_eur"]
        assert len(rows) == exp["count"], reason
        if exp["amount"] is not None:
            assert close(sum(amt[i] for i in rows), float(exp["amount"])), reason
    eur = [i for i, a in enumerate(acct) if a == "sub_eur"]
    assert close(sum(amt[i] for i in eur), float(KEY["accounts"]["sub_eur"]["cost_total"]))
    assert all(flags[i] == "cost_outside_billing_periods" for i in eur)
    # lowercase currency row is read as USD, not excluded as another currency
    assert "cost_currency_not_book" not in flags
    # period exclusions by reason, with revenue
    rep = {r[0]: (r[1], r[2]) for r in bk.vals["Out_Disclosure"].iter_rows(min_row=1, values_only=True) if r[0]}
    ex = KEY["exclusions"]
    assert rep["period_billing_conflict"][0] == ex["account_periods"]["period_billing_conflict"]["count"]
    assert rep["period_currency_mismatch"] == (12, 12000)
    assert rep["period_not_whole_months"] == (8, 2000)
    assert rep["period_no_cost_rows"] == (12, float(ex["accounts"]["cost_not_in_file"]["revenue"]))
    # unallocated line, by reason: shared cost (compute 14,400 + storage) and the unmapped project
    pools = a["pools"]
    assert rep["key_not_in_map"] == (pools["unmapped_project"]["rows"], float(pools["unmapped_project"]["amount"]))
    assert close(rep["shared_cost_no_confirmed_rule"][1],
                 float(pools["shared_compute"]["amount"]) + float(pools["shared_storage"]["amount"]))
    # storage share by month matches the planted trend
    st = {m.strftime("%Y-%m"): s for m, s, c in zip(bk.col("st_month"), bk.col("st_share"), bk.col("st_complete"))
          if c is True and isinstance(s, (int, float)) and s > 0}
    for m in KEY["storage_trend"]["months"]:
        assert close(st[m["month"]], float(m["realized_share"]), 0.00005), m["month"]


def test_known_answer_allocation_variant_to_the_cent():
    bk = run("variant", base(pool=True))
    got = defaultdict(dict)
    for a, m, x in zip(bk.col("al_account"), bk.col("al_month"), bk.col("al_amount")):
        if isinstance(x, (int, float)) and x:
            got[m.strftime("%Y-%m")][a] = round(x * 100)
    for m in KEY["allocation_variant"]["months"]:
        exp = {k: v for k, v in m["allocated_cents"].items() if v}
        assert got[m["month"]] == exp, m["month"]
        assert sum(got[m["month"]].values()) == m["pool_cents"]
    assert bk.cell("book_recon_ok") is True and bk.cell("chk_all") is True
    assert close(bk.cell("book_valid_cost"), float(KEY["book_cost"]["amount"]))


@pytest.mark.skipif(ENGINE != "excel", reason="the @ operator (_xlfn.SINGLE) is an Excel feature; LibreOffice has none")
def test_excel_at_operator_build_gives_the_same_answers():
    bk = run("base_at", base(), at=True)
    assert close(bk.cell("book_valid_cost"), float(KEY["book_cost"]["amount"]))
    assert bk.cell("chk_all") is True and bk.cell("neg_count") == 2


def test_f01_whole_month_rows_pass_in_the_sheet():
    bk = run("base_cost_plus", base())
    ws = bk.vals["Selftest"]
    rows = [(ws.cell(r, 3).value, ws.cell(r, 8).value) for r in range(2, 12)]
    assert len(rows) == 10 and all(e == g for e, g in rows)
    assert bk.cell("self_f01_ok") is True


def test_without_declaration_no_account_figure_exists():
    d = base()
    d.declaration = {"received": False}
    bk = run("nodecl", d)
    assert bk.cell("readout_state") == "cost_basis_not_declared"
    assert bk.cell("book_scored") == 0 and bk.cell("neg_count") == "refused"
    assert all(p == 0 for p in bk.col("ac_periods"))
    assert bk.cell("book_placed_direct") == 0


# --- planted mechanics rows, each with a mutant that must fail ------------------

def test_planted_mechanics_hold_with_all_fixes():
    assert planted_failures(run("p1", planted()), pool=False) == []
    bk = run("p2", planted(pool=True))
    assert planted_failures(bk, pool=True) == []
    for name in ("book_recon_ok", "chk_revenue", "chk_cost", "chk_keymap"):
        assert bk.cell(name) is True, name


def test_planted_k_fails_without_exact_matching():
    """(K) wildcards * ? ~, case, and the 255 character criterion limit."""
    bk = run("p1_nok", planted(), B.Fixes(k=False))
    assert planted_failures(bk, pool=False), "the unfixed text-criteria construction must fail a planted K row"


def test_planted_c_fails_without_rounded_numeric_ranks():
    """(C) COUNTIFS with a number-to-text criterion compares at 15 significant digits."""
    bk = run("p1_noc", planted(), B.Fixes(c=False))
    bk2 = run("p2_noc", planted(pool=True), B.Fixes(c=False))
    fails = planted_failures(bk2, pool=True)
    assert [m for m in fails if m.startswith("C ")], "the unfixed COUNTIFS rank must break the planted 4:1:1 tie"


def test_planted_d_fails_without_explicit_at():
    """(D) mixed-length arrays: key map and pool table are shorter than the cost table."""
    bk = run("p2_nod", planted(pool=True), B.Fixes(d=False))
    assert planted_failures(bk, pool=True), "the unfixed array construction must fail the planted D rows"


# --- the template ------------------------------------------------------------

def test_template_is_generated_without_cached_values_and_names_match_spec():
    path = Path(tempfile.mkdtemp(prefix="pk118_tpl_")) / "t.xlsx"
    B.build_workbook(path)
    wb = openpyxl.load_workbook(path, data_only=True)
    assert all(c.value is None for c in wb["Calc_Book"]["B"][1:6])      # no cached results
    spec = (ROOT / "gtm" / "ai-margin-audit-workbook-spec.md").read_text(encoding="utf-8")
    names = openpyxl.load_workbook(path).defined_names
    for n in ("bp_whole", "cc_hy_flag", "al_rank", "book_recon_ok", "chk_keymap", "ac_cost_rank", "readout_state"):
        assert n in names and f"`{n}`" in spec
    committed = ROOT / "gtm" / "ai-margin-audit-workbook.xlsx"
    assert committed.exists()
    a, b = openpyxl.load_workbook(committed), openpyxl.load_workbook(path)
    assert a.sheetnames == b.sheetnames
    for name in a.sheetnames:
        ra = [[getattr(c.value, "text", c.value) for c in row] for row in a[name].iter_rows()]
        rb = [[getattr(c.value, "text", c.value) for c in row] for row in b[name].iter_rows()]
        assert ra == rb, f"{name} differs from the generator output; rerun tools/build_audit_workbook.py"

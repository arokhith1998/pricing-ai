"""PK-118: the generated audit workbook, recalculated by a real spreadsheet
engine, reproduces the planted answer key (data/synthetic/cost-export).

Engine: Microsoft Excel through PowerShell COM, or LibreOffice headless
(soffice). Values are read back with openpyxl from the engine's own saved file;
openpyxl never computes anything here.

The engine tests are opt-in locally so a plain `pytest -q` stays fast. Set
PK118_ENGINE=excel or PK118_ENGINE=libreoffice to run them. CI sets
PK118_ENGINE=libreoffice in the `workbook` job, so a missing soffice fails there
instead of skipping. The tests that need no engine (template, declaration
default) always run.

Mechanics rows (spec section 5, "Excel mechanics"): each planted row lives in
the test fixture, and a mutant build that restores the spec's original
construction (Fixes(c|d|k=False)) must FAIL that row's own assertion."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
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
param([string]$In,[string]$Out,[string]$PidFile)
$ErrorActionPreference='Stop'
$before=@(Get-Process EXCEL -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
$xl=$null
try{
 $xl=New-Object -ComObject Excel.Application
 # PID of the instance THIS script created: the owner of its main window (Hwnd), which is exact even when
 # another Excel starts at the same moment. If Hwnd is not readable, fall back to the before/after process
 # diff, which can pick another Excel that started in the same instant (the only race left).
 Add-Type -Namespace PK -Name Win -MemberDefinition '[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);'
 $owner=0
 for($i=0;$i -lt 10 -and $owner -eq 0;$i++){
  try{ $p=[uint32]0; [void][PK.Win]::GetWindowThreadProcessId([IntPtr]$xl.Hwnd,[ref]$p); $owner=[int]$p } catch { Start-Sleep -Milliseconds 300 }
 }
 if($owner -eq 0){
  $new=@(Get-Process EXCEL -ErrorAction SilentlyContinue | ForEach-Object { $_.Id } | Where-Object { $before -notcontains $_ })
  if($new.Count -ge 1){ $owner=$new[0] }
 }
 if($owner -ne 0){ Set-Content -Path $PidFile -Value $owner }
 $xl.Visible=$false; $xl.DisplayAlerts=$false
 $wb=$xl.Workbooks.Open($In)
 $ok=$false
 for($i=0;$i -lt 30 -and -not $ok;$i++){ try{ $xl.CalculateFullRebuild(); $ok=$true } catch { Start-Sleep -Seconds 2 } }
 if(-not $ok){ throw 'calculation was rejected' }
 $n=0
 while($xl.CalculationState -ne 0){ Start-Sleep -Milliseconds 500; $n++; if($n -gt 600){ throw 'calculation did not finish in 300 s' } }
 $wb.SaveAs($Out,51)
 $wb.Close($false)
} finally { if($xl){ $xl.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($xl) } }
"""


def _engine() -> str | None:
    forced = os.environ.get("PK118_ENGINE", "").lower()
    if forced in ("excel", "libreoffice"):
        return forced
    if os.environ.get("CI"):          # CI autodetects when it did not force an engine
        if shutil.which("soffice") or shutil.which("libreoffice"):
            return "libreoffice"
    return None


ENGINE = _engine()
needs_engine = pytest.mark.skipif(
    ENGINE is None,
    reason="spreadsheet-engine tests are opt-in locally: set PK118_ENGINE=excel or libreoffice (CI forces libreoffice)")


def _kill_excel(pid_file: Path) -> None:
    """Kill only the Excel process this run started (its PID was recorded), never any other Excel."""
    try:
        pid = int(pid_file.read_text().strip())
    except (OSError, ValueError):
        return
    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)


def recalc(src: Path, dst: Path) -> None:
    if ENGINE == "excel":
        ps = dst.parent / "recalc.ps1"
        pid_file = dst.parent / "excel.pid"
        ps.write_text(_PS, encoding="utf-8")
        last = ""
        for _ in range(3):   # Excel COM sometimes rejects the first call right after a prior quit
            pid_file.unlink(missing_ok=True)
            proc = subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps),
                                     "-In", str(src), "-Out", str(dst), "-PidFile", str(pid_file)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                out, err = proc.communicate(timeout=420)
            except subprocess.TimeoutExpired:
                proc.kill()
                _kill_excel(pid_file)
                raise
            except BaseException:
                proc.kill()
                _kill_excel(pid_file)
                raise
            if proc.returncode == 0 and dst.exists():
                return
            _kill_excel(pid_file)
            last = f"{out}{err}"
            time.sleep(5)
        raise RuntimeError(f"Excel recalculation failed: {last}")
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    out_dir = dst.parent / "lo_out"
    out_dir.mkdir(exist_ok=True)
    profile = dst.parent / "lo_profile"
    subprocess.run([exe, f"-env:UserInstallation={profile.as_uri()}", "--headless", "--calc",
                    "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(out_dir), str(src)],
                   check=True, timeout=900)
    shutil.move(str(out_dir / src.name), str(dst))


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

    def grid(self, sheet: str) -> list[list]:
        return [list(row) for row in self.vals[sheet].iter_rows(values_only=True)]


_cache: dict = {}


def run_file(tag: str, src: Path) -> Book:
    if tag not in _cache:
        dst = src.parent / f"{src.stem}_calc.xlsx"
        recalc(src, dst)
        _cache[tag] = Book(dst)
    return _cache[tag]


def run(tag: str, data: B.AuditData, fixes: B.Fixes = B.Fixes(), at: bool = False, nkey: int | None = None) -> Book:
    if tag not in _cache:
        work = Path(tempfile.mkdtemp(prefix=f"pk118_{tag}_"))
        src = work / "in.xlsx"
        B.build_workbook(src, data, fixes, at=at, nkey=nkey)
        run_file(tag, src)
    return _cache[tag]


def close(a, b, tol=0.005) -> bool:
    return isinstance(a, (int, float)) and not isinstance(a, bool) and abs(a - b) <= tol


# --- fixtures ---------------------------------------------------------------

DECLARATION = {"received": True, "date": date(2026, 12, 1), "role": "finance lead"}
POOL_RULE = {"pool_id": "shared_storage", "pool_category": "storage", "rule_id": "proportional_to_usage_units",
             "confirmed": True, "confirmed_role": "finance lead", "confirmed_on": date(2026, 12, 1)}


VENDORS = ("anthropic", "aws", "openai")      # the vendors in the synthetic cost export


def unit_table(unit="dollars", **per_vendor) -> list[dict]:
    """The cost-unit table: one row per vendor, `unit` for all, overridden per vendor (for example openai="cents")."""
    return [{"vendor": v, "unit": per_vendor.get(v, unit)} for v in VENDORS]


def base(billing="billing-cost-plus.csv", fill="cost_plus", pool=False, cost="cost.csv", units=None) -> B.AuditData:
    d = B.load_synthetic_export(EXPORT, billing=billing, cost=cost, declaration=DECLARATION)
    assert sorted({c["vendor"] for c in d.cost}) == sorted(VENDORS)
    d.cost_units = units if units is not None else unit_table("dollars")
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


def _month(y, m):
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
# Only the twins carry the K-wild tag. The plain accounts also carry the 255 character rows (pk118_wa) and the
# last-row key (D), so a mismatch there says nothing specific about wildcards.
WILDCARD_ACCOUNTS = ("pk118_w*", "pk118_q?", "pk118~t")
PLAIN_ACCOUNTS = ("pk118_wa", "pk118_qa")
CASE_ACCOUNTS = ("PK118_Case", "pk118_case")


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
    # vendor credits (negative rows, left out of cost): one on the plain account, one on its wildcard twin, one on a
    # key that is not in the key map. Each must stay on its own account, and the last is not attributed to an account.
    d.cost.append(_cost("pk118_wa", "source_record_id", "-4.00", 1, line="vendor-credit"))
    d.cost.append(_cost("pk118_w*", "source_record_id", "-3.00", 1, line="vendor-credit"))
    d.cost.append(_cost("key_orphan", "api_key_id", "-2.00", 1, line="vendor-credit"))
    eur = _cost("pk118_qa", "source_record_id", "-1.00", 1, line="vendor-credit")
    eur["currency"] = "EUR"                      # a credit in a currency that is not the book currency
    d.cost.append(eur)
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
    """Checks specific to the planted rows. Each message starts with its tag: K-wild, K-case, K-long,
    D-last, C-tie, C-pool, D-pool. An empty list means every mechanic held."""
    bad: list[str] = []
    ids, cost, rev = bk.col("ac_id"), bk.col("ac_attributed_cost"), bk.col("ac_revenue")
    if not pool:
        got = {i: (c, r) for i, c, r in zip(ids, cost, rev)}
        for a, exp in PLANTED_COST.items():
            c, r = got.get(a, (None, None))
            tag = ("K-wild" if a in WILDCARD_ACCOUNTS else "K-case" if a in CASE_ACCOUNTS
                   else "K-plain" if a in PLAIN_ACCOUNTS else "C-tie")
            if not close(c, exp):
                bad.append(f"{tag} cost {a}: {c} != {exp}")
            if not close(r, 3000.0 if "tie" in a else 4000.0):
                bad.append(f"{tag} revenue {a}: {r}")
        flags, keys = bk.col("cc_flag"), bk.col("customer_key")
        # the 255-character rows: two distinct lines and one collapsed copy
        if flags.count("cost_duplicate_collapsed") != 8:
            bad.append(f"K-long duplicate_collapsed {flags.count('cost_duplicate_collapsed')} != 8")
        lines = bk.col("cost_line")
        long_rows = [i for i, ln in enumerate(lines) if isinstance(ln, str) and ln.startswith(LONG)]
        if sorted(flags[i] for i in long_rows) != ["cost_duplicate_collapsed", "ok", "ok"]:
            bad.append(f"K-long flags {[flags[i] for i in long_rows]}")
        # a key that differs only by case is a different key
        why = bk.col("cc_unalloc_reason")
        if why[keys.index("key_c")] != "key_not_in_map":
            bad.append(f"K-case key_c {why[keys.index('key_c')]}")
        # (D) the last row of the cost table is attributed through the last row of the key map
        acct = bk.col("cc_account")
        if acct[keys.index("pk118_last_key")] != "pk118_wa":
            bad.append(f"D-last pk118_last_key attributed to {acct[keys.index('pk118_last_key')]!r}")
        # per-account cost rank is a pure function of the per-month cost; ties share a rank
        pm = {a: round(p, 6) for a, p, n in zip(ids, bk.col("ac_cost_pm"), bk.col("ac_periods"))
              if isinstance(p, (int, float)) and n and n > 0}
        ranks = dict(zip(ids, bk.col("ac_cost_rank")))
        for a, p in pm.items():
            exp = 1 + sum(1 for q in pm.values() if q > p)
            if ranks.get(a) != exp:
                bad.append(f"C-rank {a}: {ranks.get(a)} != {exp}")
    else:
        pool_total = Decimal(KEY["attribution"]["pools"]["shared_storage"]["amount"]) + Decimal("10000000.00")
        if not close(bk.cell("book_placed_alloc") + bk.cell("book_unalloc_pool_longperiod"), float(pool_total)):
            bad.append(f"D-pool allocated {bk.cell('book_placed_alloc')} != {pool_total}")
        if bk.cell("book_recon_ok") is not True:
            bad.append("D-pool book_recon_ok")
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
                bad.append(f"C-pool pool-month {m}: {sum(shares.values())} != {pm_totals[m]}")
        planted_pool = {a: round(x * 100) for a, p_, x in zip(acc, bk.col("al_pool"), amt)
                        if p_ == "pk118_pool" and isinstance(x, (int, float)) and x}
        if planted_pool != {"pk118_al_a": 666666667, "pk118_al_b": 166666667, "pk118_al_c": 166666666}:
            bad.append(f"C-tie tie-break {planted_pool}")
    return bad


def tags(msgs: list[str]) -> set[str]:
    return {m.split(" ", 1)[0] for m in msgs}


def disclosure(bk: Book) -> dict:
    out: dict = {"cost": {}, "unalloc": {}, "period": {}}
    sec = None
    for r in bk.vals["Out_Disclosure"].iter_rows(values_only=True):
        if not r[0]:
            continue
        if r[0] == "cost row reason":
            sec = "cost"
        elif str(r[0]).startswith("unallocated line"):
            sec = "unalloc"
        elif r[0] == "billing period reason":
            sec = "period"
        elif sec:
            out[sec][r[0]] = (r[1], r[2])
    return out


# --- no engine needed ---------------------------------------------------------

def test_load_dir_without_declaration_args_leaves_the_declaration_false(tmp_path):
    out = tmp_path / "w.xlsx"
    assert B.main(["--load-dir", str(EXPORT), "-o", str(out)]) == 0
    assert openpyxl.load_workbook(out)["Declaration"]["B2"].value is False
    with pytest.raises(SystemExit):
        B.main(["--load-dir", str(EXPORT), "-o", str(tmp_path / "x.xlsx"), "--declared-on", "2026-12-01"])
    out2 = tmp_path / "w2.xlsx"
    B.main(["--load-dir", str(EXPORT), "-o", str(out2), "--declared-on", "2026-12-01", "--declared-role", "finance lead"])
    ws = openpyxl.load_workbook(out2)["Declaration"]
    assert ws["B2"].value is True and ws["B4"].value == "finance lead"


@needs_engine
def test_load_dir_without_declaration_args_takes_the_refusal_branch(tmp_path):
    out = tmp_path / "w.xlsx"
    B.main(["--load-dir", str(EXPORT), "--cost-unit", "anthropic=dollars", "--cost-unit", "aws=dollars", "--cost-unit", "openai=dollars", "-o", str(out)])
    bk = run_file("cli_nodecl", out)
    assert bk.cell("decl_received") is False
    assert bk.cell("readout_state") == "cost_basis_not_declared"
    assert bk.cell("book_scored") == 0 and bk.cell("neg_count") == "refused"
    assert all(p == 0 for p in bk.col("ac_periods"))
    assert bk.cell("book_placed_direct") == 0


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
    assert {n: d.attr_text for n, d in a.defined_names.items()} == {n: d.attr_text for n, d in b.defined_names.items()}
    for name in a.sheetnames:
        ra = [[getattr(c.value, "text", c.value) for c in row] for row in a[name].iter_rows()]
        rb = [[getattr(c.value, "text", c.value) for c in row] for row in b[name].iter_rows()]
        assert ra == rb, f"{name} differs from the generator output; rerun tools/build_audit_workbook.py"


def test_spec_carries_every_formula_the_build_writes_and_every_name():
    """The spec is the reference: each formula body the build writes is printed inline in the spec."""
    spec = (ROOT / "gtm" / "ai-margin-audit-workbook-spec.md").read_text(encoding="utf-8")
    squeeze = lambda t: re.sub(r"\s+", "", t)
    flat = squeeze(spec)
    missing = [n for n, (f, _) in B.formula_index().items() if squeeze(f"{n} = {f}") not in flat]
    assert missing == [], f"spec formula body differs from the build for: {missing[:10]}"
    path = Path(tempfile.mkdtemp(prefix="pk118_names_")) / "t.xlsx"
    B.build_workbook(path)
    ticks = set(re.findall(r"`([a-z_0-9]+)`", spec))
    unnamed = [n for n in openpyxl.load_workbook(path).defined_names if n not in ticks]
    assert unnamed == [], f"named ranges missing from the spec: {unnamed[:10]}"


SLOT_ROW = re.compile(r"^\| `\{\{([a-z_0-9]+)\}\}` \| `([a-z_0-9]+)`", re.M)
ML_COLUMNS = ["ml_id", "ml_date_slug", "ml_step", "ml_rule", "ml_formula", "ml_inputs", "ml_judgement",
              "ml_alternative", "ml_sensitivity_pct", "ml_basis_label"]
TEMPLATE = ROOT / "gtm" / "ai-margin-audit-delivery-template.md"


def _template_names() -> set[str]:
    path = Path(tempfile.mkdtemp(prefix="pk122_names_")) / "t.xlsx"
    B.build_workbook(path)
    return set(openpyxl.load_workbook(path).defined_names)


def test_readout_slots_map_in_the_spec_to_generated_named_ranges():
    """AC1: the spec's slot table says which named range feeds each template slot; every slot is in the template and
    every named range is in the generated workbook."""
    spec = (ROOT / "gtm" / "ai-margin-audit-workbook-spec.md").read_text(encoding="utf-8")
    tpl = TEMPLATE.read_text(encoding="utf-8")
    slots = dict(SLOT_ROW.findall(spec))
    names = _template_names()
    wanted = ["credits_by_account", "top_n", "top_share", "decl_date", "decl_role", "keymap_entries", "pool_id", "rule_id",
              "confirmed_role", "confirmed_date", "band_thin_max"] + ML_COLUMNS
    for slot in wanted:
        assert slot in slots, f"{slot} is not mapped in the spec's slot table"
        assert "{{" + slot + "}}" in tpl, f"{slot} is not a placeholder in the delivery template"
    assert slots["credits_by_account"] == "credits_by_account" and slots["top_share"] == "top_n_share"
    missing = {s_: n for s_, n in slots.items() if n not in names}
    assert missing == {}, f"mapped named ranges the workbook does not define: {missing}"


def test_method_log_has_an_entry_per_spec_formula_and_threshold_and_no_banned_wording():
    spec = (ROOT / "gtm" / "ai-margin-audit-workbook-spec.md").read_text(encoding="utf-8")
    headings = set(re.findall(r"^### (F-\d\d) ", spec, re.M)) - {"F-17"}       # F-17 is the re-measure, outside the workbook
    refs = [e[0] for e in B.METHOD_LOG]
    assert headings <= set(refs) and len(set(refs)) == len(refs)
    names, fidx = _template_names(), B.formula_index()
    for ref, step, rule, keys, inputs, judgement, alternative, basis in B.METHOD_LOG:
        assert all(k in fidx for k in keys), ref
        assert all(t.strip() in names for t in inputs.split(",")), (ref, inputs)
        assert basis in ("declared_cost", "revenue-only")
        for text in (step, rule, inputs, judgement, alternative):
            assert "\u2014" not in text and "margin" not in text.replace(B.LABEL_DECLARED_COST, ""), (ref, text)
    path = Path(tempfile.mkdtemp(prefix="pk122_ml_")) / "t.xlsx"
    B.build_workbook(path)
    wb = openpyxl.load_workbook(path)
    header = [c.value for c in wb["Out_MethodLog"][1]]
    assert [h for h in header if h != "ml_ref"] == ML_COLUMNS
    assert wb.sheetnames[wb.sheetnames.index("Out_Tail") + 1:][:2] == ["Out_Credits", "Out_MethodLog"]
    assert wb["Out_MethodLog"].max_row == len(B.METHOD_LOG) + 1
    f11 = next(r for r in wb["Out_MethodLog"].iter_rows(min_row=2, values_only=True) if r[1] == "F-11")
    assert "sens_pct = " in f11[5] and f11[9].startswith("=IF(OR(")


def test_every_text_cell_in_the_template_is_free_of_em_dashes_and_bare_margin():
    path = Path(tempfile.mkdtemp(prefix="pk122_txt_")) / "t.xlsx"
    B.build_workbook(path)
    for ws in openpyxl.load_workbook(path):
        for row in ws.iter_rows(values_only=True):
            for v in row:
                text = getattr(v, "text", v)
                if isinstance(text, str) and not text.startswith("="):
                    assert "\u2014" not in text, (ws.title, text)
                    # the verbatim label is the only use of the word; file names such as ai-margin-audit-... are paths
                    bare = text.replace(B.LABEL_DECLARED_COST, "").replace("ai-margin-audit", "")
                    assert "margin" not in bare, (ws.title, text)


def test_cost_units_and_slug_reach_the_workbook_from_the_command_line(tmp_path):
    out = tmp_path / "w.xlsx"
    assert B.main(["--load-dir", str(EXPORT), "--cost", "cost-anthropic-cents.csv", "--cost-unit", "anthropic=cents",
                   "--cost-unit", "openai=cents", "--audit-slug", "audit-test-01", "--audit-date", "2026-12-02",
                   "-o", str(out)]) == 0
    wb = openpyxl.load_workbook(out)
    table = [(r[0].value, r[1].value) for r in wb["Inputs_CostUnits"].iter_rows(min_row=2)]
    # every vendor in the export is listed; aws was not given, so its unit is blank for the analyst to fill in
    assert table[:3] == [("anthropic", "cents"), ("aws", None), ("openai", "cents")]
    par = {r[0].value: r[1].value for r in wb["Params"].iter_rows(min_row=2)}
    assert par["p_top_n"] == 5 and "p_cost_unit_scale" not in par
    assert wb["Declaration"]["B8"].value == "audit-test-01" and wb["Declaration"]["B9"].value.date() == date(2026, 12, 2)
    for bad in (["--cost-unit", "anthropic=euros"], ["--cost-unit", "nobody=cents"], ["--cost-unit", "cents"],
                ["--cost-unit", "aws=cents", "--cost-unit", "aws=dollars"]):          # a repeated vendor is an error
        with pytest.raises(SystemExit):
            B.main(["--load-dir", str(EXPORT), *bad, "-o", str(tmp_path / "x.xlsx")])
    empty = tmp_path / "e.xlsx"
    B.build_workbook(empty)
    assert "Inputs_CostUnits" in openpyxl.load_workbook(empty).sheetnames


# --- known answer: shared export -------------------------------------------

def assert_known_answer(bk: Book, fill: str) -> None:
    """Per account and per period, against the answer key, to the cent."""
    assert bk.cell("book_currency") == "USD"
    assert bk.cell("book_periods") == 359 and bk.cell("book_billing_rows") == 360
    assert bk.cell("book_cost_rows") == 766 and bk.cell("book_cost_valid_rows") == 751
    assert len(bk.col("ac_id")) == 31
    ids = bk.col("ac_id")
    by = {i: k for k, i in enumerate(ids)}
    g = lambda n, a: bk.col(n)[by[a]]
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
    neg = [a for a, n in zip(ids, bk.col("ac_neg")) if n is True]
    assert sorted(neg) == sorted(KEY["negative_accounts"]) and bk.cell("neg_count") == 2
    # excluded and not-provided accounts: revenue is billed and disclosed, nothing is scored
    inv = defaultdict(float)
    for a, x in zip(bk.col("bp_account"), bk.col("bp_invoiced")):
        inv[a] += x
    assert close(inv["sub_weekly"], float(KEY["accounts"]["sub_weekly"]["revenue_total"]))
    assert close(inv["sub_nocost"], float(KEY["accounts"]["sub_nocost"]["revenue_total"]))
    assert close(inv["sub_eur"], float(KEY["accounts"]["sub_eur"]["revenue_total"]))
    # break-even per customer: units, headroom, cost and price per unit
    for sid, v in KEY["accounts"].items():
        if v.get("break_even_units"):
            assert round(g("ac_be_usage", sid)) == v["break_even_units"], sid
            assert close(g("ac_headroom", sid), float(v["headroom"]), 0.00005), sid
            assert g("ac_be_shape", sid) == "break_even", sid
        if v.get("price_per_unit") is not None:
            assert close(g("ac_p", sid), float(v["price_per_unit"]), 0.00005), sid
        if v.get("cost_per_unit") not in (None, "not_given"):
            assert close(g("ac_c", sid), float(v["cost_per_unit"]), 0.00005), sid
    assert g("ac_be_shape", "sub_hybrid_ok") == "price_above_cost" and KEY["accounts"]["sub_hybrid_ok"]["price_above_cost"]
    z = KEY["accounts"]["sub_zero_usage"]
    assert z["break_even_reason"] == "zero_usage_units" and z["break_even_status"] == "insufficient_data"
    assert g("ac_be_shape", "sub_zero_usage") == z["break_even_reason"]
    assert g("ac_cpu", "sub_zero_usage") == "zero_usage_units"          # key: cost_per_unit not_given
    # near break-even: headroom between 1 and 1.25 on a break-even shape
    near = sorted(a for a in ids if g("ac_be_shape", a) == "break_even"
                  and isinstance(g("ac_headroom", a), (int, float)) and 1 <= g("ac_headroom", a) < 1.25)
    assert near == sorted(KEY["near_break_even_accounts"])
    flagged = sorted(a for a, n in zip(ids, bk.col("ac_near")) if n is True)      # the workbook's own column
    assert flagged == near
    assert all(n in (True, False) for n in bk.col("ac_near"))


@needs_engine
@pytest.mark.parametrize("billing,fill", [("billing-cost-plus.csv", "cost_plus"), ("billing-held.csv", "held")])
def test_known_answer_per_account_and_period(billing, fill):
    assert_known_answer(run(f"base_{fill}", base(billing, fill)), fill)


def assert_book_totals(bk: Book) -> None:
    """Book totals, exclusions, checks, storage trend and the readout outputs, against the answer key."""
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
    for name in ("book_recon_ok", "chk_revenue", "chk_cost", "chk_keymap", "chk_keymap_total", "chk_keymap_dest",
                 "chk_headline", "chk_revenue_stated", "chk_provider_stated", "chk_cloud_stated",
                 "chk_capacity", "chk_idkeys", "chk_pivot", "chk_units", "chk_credits", "self_f01_ok", "chk_all"):
        assert bk.cell(name) is True, name
    assert (bk.cell("chk_failed") or "") == ""
    assert bk.cell("book_recon_gap") == pytest.approx(0, abs=1e-6)
    # pilot figures are not provided when nothing is classified
    assert bk.cell("pilot_share") == "not_provided" and bk.cell("arr_restated") == "not_provided"
    # cost-row exclusions by reason, straight from Out_Disclosure, no account filter
    dis = disclosure(bk)
    for reason, exp in KEY["exclusions"]["cost_rows"].items():
        assert dis["cost"][reason][0] == exp["count"], reason
        if exp["amount"] is not None:
            assert close(dis["cost"][reason][1], float(exp["amount"])), reason
    mism = KEY["exclusions"]["account_periods"]["period_currency_mismatch"]
    assert dis["cost"]["period_currency_mismatch"] == (mism["count"], float(mism["cost"]))   # 12 rows, 3,600.00
    assert dis["cost"]["cost_outside_billing_periods"] == (4, 650)
    assert dis["cost"]["cost_currency_not_book"][0] == 0                  # lowercase usd is read as USD
    ex = KEY["exclusions"]
    assert dis["period"]["period_billing_conflict"][0] == ex["account_periods"]["period_billing_conflict"]["count"]
    assert dis["period"]["period_currency_mismatch"] == (12, float(mism["revenue"]))
    assert dis["period"]["period_not_whole_months"] == (8, float(ex["account_periods"]["period_not_whole_months"]["revenue"]))
    assert dis["period"]["period_no_cost_rows"] == (12, float(ex["accounts"]["cost_not_in_file"]["revenue"]))
    pools = a["pools"]
    assert dis["unalloc"]["key_not_in_map"] == (pools["unmapped_project"]["rows"], float(pools["unmapped_project"]["amount"]))
    assert close(dis["unalloc"]["shared_cost_no_confirmed_rule"][1],
                 float(pools["shared_compute"]["amount"]) + float(pools["shared_storage"]["amount"]))
    # storage: coverage is the billing window, so there is no empty month; shares match the planted trend
    months = KEY["storage_trend"]["months"]
    st = [(m, s) for m, s, c in zip(bk.col("st_month"), bk.col("st_share"), bk.col("st_complete")) if c is True]
    assert [m.strftime("%Y-%m") for m, _ in st] == [m["month"] for m in months]
    for (_, s), m in zip(st, months):
        assert close(s, float(m["realized_share"]), 0.00005), m["month"]
    tr = KEY["storage_trend"]
    assert close(st[0][1], float(tr["first_share"]), 0.00005) and close(st[-1][1], float(tr["last_share"]), 0.00005)

    def share(ms):
        sto = sum(m["storage_cents"] for m in ms)
        return sto / (sto + sum(m["non_storage_cents"] for m in ms))
    assert bk.cell("st_n") == 12
    assert close(bk.cell("first3_share"), share(months[:3]), 0.0001)
    assert close(bk.cell("last3_share"), share(months[-3:]), 0.0001)
    assert bk.cell("storage_shift") > 0 and tr["direction"] == "up"
    assert_readout_outputs(bk)
    # the method log: sensitivity is live on the F-11 and F-14 rows (no alternative rule is confirmed in this book)
    sens = dict(zip(bk.col("ml_ref"), bk.col("ml_sensitivity_pct")))
    assert bk.cell("sens_pct") == "not_provided"
    assert sens["F-11"] == "not_provided" and sens["F-14"] == "not_provided" and sens["F-12"] == "not_applicable"
    assert sum(1 for v in bk.col("ml_sensitivity_pct") if v == "not_provided") == 2


def _top_n_expected(fill="cost_plus", n=5):
    """The key has no top-N value. Derived from the key's per-account cost totals (scored accounts and the filler
    accounts), the same inputs the key's own totals use: the n largest over their sum."""
    costs = [Decimal(v["cost_total"]) for v in KEY["accounts"].values() if v["status"] == "scored"]
    costs += [Decimal(f[fill]["cost_total"]) for f in KEY["filler_accounts"].values()]
    costs.sort(reverse=True)
    return float(sum(costs[:n]) / sum(costs)), float(sum(costs))


def assert_readout_outputs(bk: Book, fill="cost_plus") -> None:
    """Out_Credits, credits_by_account, top_n and top_n_share. The key has the vendor credit in its exclusions (one row,
    -75.00, key proj_ok) and the key map says proj_ok belongs to sub_hybrid_ok. The top-N share is derived from the
    key's per-account costs (see _top_n_expected)."""
    credit = KEY["exclusions"]["cost_rows"]["cost_negative_amount"]
    acct = next(m["source_record_id"] for m in KEY["key_map"] if m["customer_key"] == "proj_ok")
    assert close(bk.cell("credits_total"), float(credit["amount"])) and bk.cell("credits_rows") == credit["count"]
    assert bk.cell("credits_unattributed") == 0
    assert bk.cell("credits_by_account") == f"{acct}: {Decimal(credit['amount']):,.2f}"
    rows = [(a, x, n) for a, x, n in zip(bk.col("oc_account"), bk.col("oc_amount"), bk.col("oc_rows")) if a]
    assert len(rows) == 1 and rows[0][0] == acct and close(rows[0][1], float(credit["amount"])) and rows[0][2] == 1
    share, total = _top_n_expected(fill)
    assert bk.cell("top_n") == 5
    assert close(bk.cell("book_attributed_cost"), total) and close(bk.cell("top_n_share"), share, 1e-9)


@needs_engine
def test_known_answer_book_totals_exclusions_and_checks():
    assert_book_totals(run("base_cost_plus", base()))


# --- (AC2) a cost file in cents, read through the cost unit scale -------------------

def _cents(text: str) -> str:
    """A dollar amount as the cents text a cents export would hold; text that is not a number stays as it is."""
    try:
        return str((Decimal(text) * 100).to_integral_value())
    except Exception:
        return text


@needs_engine
def test_cents_file_with_the_right_table_reproduces_the_key_to_the_cent():
    """cost-anthropic-cents.csv holds every amount, for every vendor, in cents (the key's unit_scale: factor 100).
    With every vendor declared as cents the whole known answer holds, and every parsed row equals the dollar file's."""
    us = KEY["unit_scale"]
    assert us["cents_file"] == "cost-anthropic-cents.csv" and us["scale"] == "0.01"
    bk = run("cents", base(cost=us["cents_file"], units=unit_table("cents")))
    assert_known_answer(bk, "cost_plus")
    assert_book_totals(bk)
    dollars = run("base_cost_plus", base())
    assert len(bk.col("cc_amount")) == 766
    assert all(abs(c - d) <= 1e-9 for c, d in zip(bk.col("cc_amount"), dollars.col("cc_amount")))
    assert close(sum(bk.col("cc_amount")), float(us["parseable_amount_total_dollars"]))
    assert sum(1 for v in bk.col("cc_parses") if v is True) == us["parseable_rows"]


@needs_engine
def test_mixed_export_anthropic_in_cents_other_vendors_in_dollars_reproduces_the_key():
    """A file where one vendor is in cents and the others in dollars, which one scale per file could not read."""
    d = base(units=unit_table("dollars", anthropic="cents"))
    for c in d.cost:
        if c["vendor"] == "anthropic":
            c["amount"] = _cents(c["amount"])
    assert any(c["vendor"] == "aws" and "." in c["amount"] for c in d.cost)       # the others really are dollars
    bk = run("mixed_units", d)
    assert_known_answer(bk, "cost_plus")
    assert_book_totals(bk)
    assert bk.cell("chk_units") is True


@needs_engine
def test_a_vendor_with_no_declared_unit_fails_the_unit_check_and_the_send_path():
    d = base(units=[u for u in unit_table("dollars") if u["vendor"] != "aws"])
    bk = run("missing_vendor", d)
    assert bk.cell("chk_units") is False
    assert bk.cell("chk_all") is False and bk.cell("readout_state") == "checks_failed"
    assert "chk_units" in bk.cell("chk_failed")
    aws = [a for v, a in zip(bk.col("cost_vendor"), bk.col("cc_amount")) if v == "aws"]
    assert aws and all(a == 0 for a in aws)             # an undeclared vendor is read as 0, never at a guessed unit


@needs_engine
def test_a_unit_declared_twice_fails_the_unit_check():
    d = base(units=unit_table("dollars") + [{"vendor": "aws", "unit": "cents"}])
    bk = run("dup_vendor", d)
    assert bk.cell("chk_units") is False and "chk_units" in bk.cell("chk_failed")


@needs_engine
def test_a_wrong_unit_is_caught_only_by_the_customers_stated_totals():
    """What the workbook can and cannot catch. The cents file declared as dollars is a complete, well-formed table, so
    chk_units cannot know it is wrong. With the customer's stated provider and cloud totals the stated checks fail;
    without them nothing in the workbook fails (this is the limit, not a bug)."""
    us = KEY["unit_scale"]
    stated = run("cents_wrong_stated", base(cost=us["cents_file"], units=unit_table("dollars")))
    assert stated.cell("chk_units") is True
    assert close(stated.cell("book_valid_cost"), 100 * float(KEY["book_cost"]["amount"]))
    assert stated.cell("chk_provider_stated") is False and stated.cell("chk_cloud_stated") is False
    assert stated.cell("chk_all") is False and stated.cell("readout_state") == "checks_failed"
    assert "chk_provider_stated" in stated.cell("chk_failed")
    d = base(cost=us["cents_file"], units=unit_table("dollars"))
    d.recon = {}
    unstated = run("cents_wrong_unstated", d)
    assert close(unstated.cell("book_valid_cost"), 100 * float(KEY["book_cost"]["amount"]))      # wrong by 100
    assert unstated.cell("chk_provider_stated") == "not_stated" and unstated.cell("chk_units") is True
    assert unstated.cell("chk_all") is True                                                        # and not caught


@needs_engine
def test_cents_file_with_the_table_ignored_fails_the_key():
    """Mutant: the build ignores the cost-unit table (Fixes(u=False)). Every cost reads 100 times too large: the
    known answer fails, the stated provider and cloud totals disagree, and the readout state is checks_failed."""
    us = KEY["unit_scale"]
    bk = run("cents_noscale", base(cost=us["cents_file"], units=unit_table("cents")), B.Fixes(u=False))
    assert close(bk.cell("book_valid_cost"), 100 * float(KEY["book_cost"]["amount"]))
    with pytest.raises(AssertionError):
        assert_known_answer(bk, "cost_plus")
    assert bk.cell("chk_provider_stated") is False and bk.cell("chk_cloud_stated") is False
    assert bk.cell("chk_all") is False and bk.cell("readout_state") == "checks_failed"
    assert "chk_provider_stated" in bk.cell("chk_failed") and "chk_cloud_stated" in bk.cell("chk_failed")


@needs_engine
def test_known_answer_allocation_variant_to_the_cent():
    bk = run("variant", base(pool=True))
    got = defaultdict(dict)
    for a, m, x in zip(bk.col("al_account"), bk.col("al_month"), bk.col("al_amount")):
        if isinstance(x, (int, float)) and x:
            got[m.strftime("%Y-%m")][a] = round(x * 100)
    key_months = {m["month"] for m in KEY["allocation_variant"]["months"]}
    assert set(got) == key_months                                      # no month beyond the key
    for m in KEY["allocation_variant"]["months"]:
        exp = {k: v for k, v in m["allocated_cents"].items() if v}
        assert got[m["month"]] == exp, m["month"]
        assert sum(got[m["month"]].values()) == m["pool_cents"]
    assert bk.cell("book_recon_ok") is True and bk.cell("chk_all") is True
    assert close(bk.cell("book_valid_cost"), float(KEY["book_cost"]["amount"]))


@needs_engine
def test_f01_whole_month_rows_pass_in_the_sheet():
    bk = run("base_cost_plus", base())
    ws = bk.vals["Selftest"]
    rows = [(ws.cell(r, 3).value, ws.cell(r, 8).value) for r in range(2, 12)]
    assert len(rows) == 10 and all(e == g for e, g in rows)
    assert bk.cell("self_f01_ok") is True


@needs_engine
def test_without_declaration_no_account_figure_exists():
    d = base()
    d.declaration = {}
    bk = run("nodecl", d)
    assert bk.cell("readout_state") == "cost_basis_not_declared"
    assert bk.cell("book_scored") == 0 and bk.cell("neg_count") == "refused"
    assert all(p == 0 for p in bk.col("ac_periods"))
    assert bk.cell("book_placed_direct") == 0
    # no account-level figure exists, so the credit is in no account and the top-N share refuses
    assert bk.cell("top_n_share") == "refused"
    assert bk.cell("credits_by_account") == "not attributed to an account: -75.00" and bk.cell("chk_credits") is True
    # B1: the cost-side checks do not apply without the declaration, so the refusal readout can pass the gate
    assert bk.cell("chk_keymap_dest") is True and bk.cell("chk_headline") is True
    assert bk.cell("chk_all") is True and (bk.cell("chk_failed") or "") == ""


@needs_engine
def test_without_declaration_a_revenue_side_failure_is_still_checks_failed():
    """B1: the state tests chk_all first, so a failure the declaration cannot excuse is not hidden by the refusal."""
    d = prefix_tie()
    d.declaration = {}
    bk = run("nodecl_tie3", d, nkey=3)                      # ids share a 24 character prefix, windows forced to 21
    assert bk.cell("decl_received") is False
    assert bk.cell("chk_idkeys") is False and bk.cell("chk_all") is False
    assert bk.cell("readout_state") == "checks_failed"
    assert "chk_idkeys" in bk.cell("chk_failed")


@needs_engine
def test_pilot_input_table_drives_pilot_share_and_restated_arr():
    d = base()
    d.declaration.update({"slug": "audit-test-01", "audit_date": date(2026, 12, 2)})
    for m in (1, 2, 3):
        d.pilot.append({"account_id": "sub_heavy_1", "period_start": date(2026, m, 1), "class": "pilot"})
    for m in range(1, 13):
        d.pilot.append({"account_id": "sub_thin", "period_start": date(2026, m, 1), "class": "recurring"})
    bk = run("pilot", d)
    assert close(bk.cell("pilot_share"), 9000 / d.recon["recon_revenue_stated"], 1e-9)
    assert close(bk.cell("arr_restated"), 12 * 1000.0)        # one classified recurring account, December fee
    dec = sum(r["invoiced_amount"] for r in d.revenue
              if r["period_start"] == date(2026, 12, 1) and r["currency"] == "USD")
    assert close(bk.cell("arr_reported"), 12 * dec)
    # the method log carries the slug and date entered on the Declaration sheet
    assert set(bk.col("ml_date_slug")) == {"2026-12-02 audit-test-01"}


@needs_engine
def test_excel_at_operator_build_gives_the_same_answers_as_the_default_build():
    if ENGINE != "excel":
        pytest.skip("the @ operator (_xlfn.SINGLE) is an Excel feature; LibreOffice has none")
    a = run("base_cost_plus", base())
    b = run("base_at", base(), at=True)
    for sheet in ("Calc_Revenue", "Calc_Cost", "Calc_Period", "Calc_Account", "Calc_Alloc", "Calc_Plan",
                  "Calc_Storage", "Calc_Book", "Check", "Out_Disclosure", "Out_Tail"):
        assert a.grid(sheet) == b.grid(sheet), sheet


# --- planted mechanics rows, each with a mutant that must fail its own row ------

@needs_engine
def test_planted_mechanics_hold_with_all_fixes():
    p1 = run("p1", planted())
    assert planted_failures(p1, pool=False) == []
    # vendor credits by account, in account order, then the part no account owns (AC1)
    assert p1.cell("credits_by_account") == ("sub_hybrid_ok: -75.00; pk118_wa: -4.00; pk118_w*: -3.00; "
                                             "not attributed to an account: -2.00; vendor credit rows in another currency, not summed: 1")
    assert p1.cell("credits_other_rows") == 1
    assert close(p1.cell("credits_total"), -84.0) and close(p1.cell("credits_unattributed"), -2.0)
    assert p1.cell("chk_credits") is True and p1.cell("chk_pivot") is True and p1.cell("book_recon_ok") is True
    # top-N ranks are a permutation of 1..scored, a tie goes to the ascending id (pk118_tie_a before pk118_tie_b)
    ranks = {a: r for a, r, n in zip(p1.col("ac_id"), p1.col("ac_top_rank"), p1.col("ac_periods")) if n and n > 0}
    assert sorted(ranks.values()) == list(range(1, len(ranks) + 1))
    assert ranks["pk118_tie_a"] + 1 == ranks["pk118_tie_b"]
    bk = run("p2", planted(pool=True))
    assert planted_failures(bk, pool=True) == []
    for name in ("book_recon_ok", "chk_revenue", "chk_cost", "chk_keymap", "chk_pivot"):
        assert bk.cell(name) is True, name


@needs_engine
@pytest.mark.parametrize("tag", ["K-wild", "K-case", "K-long"])
def test_planted_k_rows_each_fail_without_exact_matching(tag):
    """(K) wildcards * ? ~ (K-wild), case (K-case), the 255 character criterion limit (K-long)."""
    if tag == "K-long" and ENGINE != "excel":
        pytest.skip("the 255 character criterion limit is an Excel behavior; LibreOffice has no such limit")
    bk = run("p1_nok", planted(), B.Fixes(k=False))
    assert tag in tags(planted_failures(bk, pool=False)), f"the unfixed text-criteria construction must fail {tag}"


@needs_engine
def test_raw_row_pivot_catches_the_wildcard_mutant_and_the_send_path_refuses():
    """(AC3, AC4) With wildcard matching the account index merges the twins, so the per-account totals are wrong.
    The raw-row pivot finds each account from the raw text with EXACT, so it disagrees and chk_pivot is FALSE; the
    book is not sendable (checks_failed)."""
    bk = run("p1_nok", planted(), B.Fixes(k=False))
    assert bk.cell("chk_pivot") is False
    assert bk.cell("chk_all") is False and bk.cell("readout_state") == "checks_failed"
    assert "chk_pivot" in bk.cell("chk_failed")


def small_book() -> B.AuditData:
    """Two accounts, three months each (pv_a months 1 to 3, pv_b months 3 to 5), revenue 1000 a month, direct cost 100 a
    month (pv_a) and 300 a month (pv_b)."""
    d = B.AuditData(declaration=dict(DECLARATION), cost_units=[{"vendor": "anthropic", "unit": "dollars"}])
    for a, c, months in (("pv_a", "100.00", (1, 2, 3)), ("pv_b", "300.00", (3, 4, 5))):    # only month 3 overlaps
        d.revenue += _rev(a, list(months))
        d.cost += [_cost(a, "source_record_id", c, m) for m in months]
    return d


@needs_engine
def test_pivot_alone_catches_cost_placed_in_another_accounts_period():
    """(S3) A mutant that is not about key matching: cc_period_id ignores the account (Fixes(pid=False)). Only month 3 is
    shared by the two accounts, so only pv_a's month 3 cost (100) lands in pv_b's period; pv_a's months 1 and 2 stay
    aligned (revenue 2,000, cost 200, not negative), pv_b carries 1,000 where its own raw rows hold 900, and every
    total still reconciles (cost 1,200 = 1,200, revenue 5,000 = 5,000). Only the per-account tie of chk_pivot fails."""
    good = run("small_ok", small_book())
    assert good.cell("chk_all") is True and good.cell("chk_pivot") is True
    ids = good.col("ac_id")
    assert close(good.col("ac_direct_cost")[ids.index("pv_a")], 300.0) and close(good.col("ac_direct_cost")[ids.index("pv_b")], 900.0)
    bad = run("small_pid", small_book(), B.Fixes(pid=False))
    ids = bad.col("ac_id")
    assert close(bad.col("ac_direct_cost")[ids.index("pv_b")], 1000.0)         # the main path is wrong (900 own rows)
    assert bad.cell("chk_pivot") is False
    assert close(bad.col("ac_revenue")[ids.index("pv_a")], 2000.0)             # pv_a keeps its first two months
    assert close(bad.col("ac_direct_cost")[ids.index("pv_a")], 200.0)
    for name, _ in B.CHK_MEMBERS:
        if name != "chk_pivot" and not name.endswith("_stated"):
            assert bad.cell(name) is True, name                                # every other member sees nothing wrong
    assert bad.cell("chk_headline") is True
    assert bad.cell("chk_failed") == "chk_pivot" and bad.cell("readout_state") == "checks_failed"


@needs_engine
def test_planted_c_tie_fails_without_noise_tolerant_numeric_ranks():
    """(C) COUNTIFS with a number-to-text criterion on the noisy remainders of a ten million dollar pool."""
    bk = run("p2_noc", planted(pool=True), B.Fixes(c=False))
    assert "C-tie" in tags(planted_failures(bk, pool=True)), "the unfixed COUNTIFS rank must break the 4:1:1 tie"


@needs_engine
def test_planted_d_last_row_fails_without_explicit_single_row_reference():
    """(D) the last cost row, mapped by the last key-map row, with arrays of different lengths."""
    bk = run("p1_nod", planted(), B.Fixes(d=False))
    assert "D-last" in tags(planted_failures(bk, pool=False))
    bk2 = run("p2_nod", planted(pool=True), B.Fixes(d=False))
    assert "D-pool" in tags(planted_failures(bk2, pool=True))


# --- (S1) anniversary billing: cost coverage is overlap, not containment -----------

def _cost_span(key, s, e, amount, category="inference", line="claude-large", vendor="anthropic", ktype="source_record_id"):
    return {"vendor": vendor, "category": category, "line": line, "customer_key": key, "customer_key_type": ktype,
            "start": s, "end": e, "currency": "USD", "amount": amount}


def anniversary_book(cut: bool = True) -> B.AuditData:
    """A book where EVERY account is billed on the 15th (periods Jan 15 to Feb 14, ...) and the cost export is by
    calendar month. anniv_a also has a cost row cut to each billing period; anniv_b has calendar rows only. A stray
    December 2025 row overlaps no period. Nothing here comes from the shared synthetic export."""
    d = B.AuditData(declaration=dict(DECLARATION), cost_units=unit_table("dollars"))
    for a in ("anniv_a", "anniv_b"):
        for m in range(1, 9):
            ny, nm = (2026, m + 1)
            d.revenue.append({"account_id": a, "period_start": date(2026, m, 15), "period_end": date(ny, nm, 14),
                              "currency": "USD", "list_amount": 1000.0, "invoiced_amount": 1000.0,
                              "discount_amount": 0.0, "credit_amount": 0.0, "usage_units": 1000.0,
                              "usage_amount": 0.0, "plan": "standard", "line_type": "recurring"})
            d.cost.append(_cost_span(a, *_month(2026, m), "10.00"))
        d.cost.append(_cost_span(a, *_month(2026, 9), "10.00"))
    for m in range(1, 9):
        if cut:
            d.cost.append(_cost_span("anniv_a", date(2026, m, 15), date(2026, m + 1, 14), "100.00"))
    for m in range(1, 10):
        d.cost.append(_cost_span("", *_month(2026, m), "5.00", category="storage", line="shared-store", vendor="aws", ktype=""))
    d.cost.append(_cost_span("anniv_a", date(2025, 12, 1), date(2025, 12, 31), "7.00"))      # stray, overlaps no period
    return d


def _day(v):
    return v.date() if hasattr(v, "date") else v


def check_anniversary(bk: Book) -> list[str]:
    bad = []
    if _day(bk.cell("cost_cov_start")) != date(2026, 1, 1):
        bad.append(f"cost_cov_start {bk.cell('cost_cov_start')}")           # the stray 2025-12 row stays out
    if _day(bk.cell("cost_cov_end")) != date(2026, 9, 30):
        bad.append(f"cost_cov_end {bk.cell('cost_cov_end')}")
    pre = Counter(bk.col("bp_pre_flag")[:16])
    if pre != Counter({"ok": 16}):
        bad.append(f"bp_pre_flag {dict(pre)}")
    flag = {(a, _day(s)): f for a, s, f in zip(bk.col("bp_account"), bk.col("bp_start"), bk.col("bp_flag"))
            if a in ("anniv_a", "anniv_b")}
    for m in range(1, 9):
        if flag.get(("anniv_a", date(2026, m, 15))) != "ok":
            bad.append(f"anniv_a period {m}: {flag.get(('anniv_a', date(2026, m, 15)))}")
        if flag.get(("anniv_b", date(2026, m, 15))) != "period_no_cost_rows":
            bad.append(f"anniv_b period {m}: {flag.get(('anniv_b', date(2026, m, 15)))}")
    dis = disclosure(bk)
    if dis["period"].get("period_outside_cost_coverage", (None,))[0] != 0:
        bad.append(f"outside coverage {dis['period'].get('period_outside_cost_coverage')}")
    if dis["period"].get("period_no_cost_rows") != (8, 8000.0):
        bad.append(f"no_cost_rows {dis['period'].get('period_no_cost_rows')}")
    if dis["period"].get("ok") != (8, 8000.0):
        bad.append(f"ok {dis['period'].get('ok')}")
    if dis["cost"].get("cost_straddles_periods") != (18, 180.0):
        bad.append(f"straddles {dis['cost'].get('cost_straddles_periods')}")
    if dis["cost"].get("cost_outside_billing_periods") != (1, 7.0):
        bad.append(f"stray {dis['cost'].get('cost_outside_billing_periods')}")
    ids = bk.col("ac_id")
    g = lambda n, a: bk.col(n)[ids.index(a)]
    if (g("ac_periods", "anniv_a"), g("ac_revenue", "anniv_a"), g("ac_attributed_cost", "anniv_a")) != (8, 8000.0, 800.0):
        bad.append("anniv_a figures")
    if g("ac_periods", "anniv_b") != 0:
        bad.append("anniv_b scored")
    # storage months: Jan to Sep 2026, no December 2025, totals from the data
    sm = [(_day(m), t, st_, c) for m, t, st_, c in zip(bk.col("st_month"), bk.col("st_total"), bk.col("st_storage"),
                                                       bk.col("st_complete")) if m not in (None, "")]
    complete = [(m, t, st_) for m, t, st_, c in sm if c is True]
    if [m for m, _, _ in complete] != [date(2026, k, 1) for k in range(1, 10)]:
        bad.append(f"storage months {[m for m, _, _ in complete]}")
    else:
        exp_total = {k: 20 + 5 + (100 if k <= 8 else 0) for k in range(1, 10)}
        if any(abs(t - exp_total[m.month]) > 0.005 or abs(st_ - 5) > 0.005 for m, t, st_ in complete):
            bad.append(f"storage totals {[(m.month, t, st_) for m, t, st_ in complete]}")
    if bk.cell("st_n") != 9:
        bad.append(f"st_n {bk.cell('st_n')}")
    if not close(bk.cell("first3_share"), 15 / 375, 1e-9) or not close(bk.cell("last3_share"), 15 / 275, 1e-9):
        bad.append(f"first3/last3 {bk.cell('first3_share')} {bk.cell('last3_share')}")
    if not close(bk.cell("storage_shift"), 15 / 275 - 15 / 375, 1e-9):
        bad.append(f"storage_shift {bk.cell('storage_shift')}")
    return bad


@needs_engine
def test_anniversary_billed_book_keeps_coverage_disclosure_and_storage_months():
    assert check_anniversary(run("anniv", anniversary_book())) == []


def check_anniversary_total_loss(bk: Book) -> list[str]:
    """Anniversary book with no cost row cut to a billing period: no row is contained in any period, every cost row
    straddles. Overlap keeps the coverage, so nothing is outside it and every period is period_no_cost_rows."""
    bad = []
    if _day(bk.cell("cost_cov_start")) != date(2026, 1, 1) or _day(bk.cell("cost_cov_end")) != date(2026, 9, 30):
        bad.append(f"coverage {bk.cell('cost_cov_start')} {bk.cell('cost_cov_end')}")
    dis = disclosure(bk)
    if dis["period"].get("period_outside_cost_coverage", (None,))[0] != 0:
        bad.append(f"outside coverage {dis['period'].get('period_outside_cost_coverage')}")
    if dis["period"].get("period_no_cost_rows") != (16, 16000.0) or dis["period"].get("ok") != (0, 0.0):
        bad.append(f"no_cost_rows {dis['period'].get('period_no_cost_rows')} ok {dis['period'].get('ok')}")
    if dis["cost"].get("cost_straddles_periods") != (18, 180.0) or dis["cost"].get("cost_outside_billing_periods") != (1, 7.0):
        bad.append(f"straddles {dis['cost'].get('cost_straddles_periods')} stray {dis['cost'].get('cost_outside_billing_periods')}")
    if bk.cell("book_scored") != 0:
        bad.append(f"scored {bk.cell('book_scored')}")
    # storage: nine complete months, 10 + 10 + 5 each, storage share 5/25 throughout, so no shift
    if bk.cell("st_n") != 9 or not close(bk.cell("first3_share"), 0.2, 1e-9) or not close(bk.cell("storage_shift"), 0.0, 1e-9):
        bad.append(f"storage {bk.cell('st_n')} {bk.cell('first3_share')} {bk.cell('storage_shift')}")
    return bad


@needs_engine
def test_anniversary_book_with_no_contained_cost_row_keeps_coverage():
    bk = run("anniv_tl", anniversary_book(cut=False))
    assert check_anniversary_total_loss(bk) == []
    assert bk.cell("top_n_share") == "not_provided"          # no scored account, below the account minimum


@needs_engine
def test_anniversary_total_loss_book_fails_with_the_earlier_containment_test():
    bad = check_anniversary_total_loss(run("anniv_tl_cont", anniversary_book(cut=False), B.Fixes(ov=False)))
    assert any(b.startswith(("coverage", "outside coverage", "storage")) for b in bad), bad
    assert any(b.startswith("outside coverage") for b in bad), bad     # every period reads period_outside_cost_coverage


@needs_engine
def test_anniversary_book_fails_with_the_earlier_containment_test():
    bad = check_anniversary(run("anniv_cont", anniversary_book(), B.Fixes(ov=False)))
    assert any(b.startswith(("cost_cov_end", "bp_pre_flag", "outside coverage", "st_n", "storage months")) for b in bad), bad


# --- (S2) tie-break key: windows sized from the longest id --------------------------

PREFIX = "pk118_tie_shared_prefix_"          # 24 characters, shared by the two ids below
ID_LO, ID_HI = PREFIX + "a", PREFIX + "b"
TIE_POOL = "pk118_tie_pool"


def prefix_tie(pool=True) -> B.AuditData:
    """Two ids that agree on their first 24 characters, listed in reverse order (b first), inside an exact
    allocation tie: a one cent pool split by two equal drivers (0.5 of a cent each)."""
    d = base(pool=True)
    for a in (ID_HI, ID_LO):
        d.revenue += _rev(a, [2])
        d.cost.append(_cost(a, "source_record_id", "1.00", 2))
        d.driver.append({"account_id": a, "month": date(2026, 2, 1), "amount": 1.0})
    s, e = _month(2026, 2)
    d.cost.append({"vendor": "aws", "category": "support", "line": "pk118-tie-pool", "customer_key": "",
                   "customer_key_type": "", "start": s, "end": e, "currency": "USD", "amount": "0.01"})
    d.alloc_rules.append({"pool_id": TIE_POOL, "pool_category": "support", "rule_id": "proportional_to_customer_driver",
                          "confirmed": True, "confirmed_role": "finance lead", "confirmed_on": date(2026, 12, 1)})
    return d


def tie_cents(bk: Book) -> dict:
    return {a: round(x * 100) for a, p_, x in zip(bk.col("al_account"), bk.col("al_pool"), bk.col("al_amount"))
            if p_ == TIE_POOL and isinstance(x, (int, float)) and x}


def test_key_windows_are_sized_from_the_longest_id():
    assert [B.key_windows(["x" * n]) for n in (0, 1, 7, 8, 14, 15, 21, 22, 28, 29)] == [1, 1, 1, 2, 2, 3, 3, 4, 4, 5]
    assert B.check_account_ids([ID_LO, ID_HI]) == 4
    ka, kb = B._key_codes(ID_LO, 4), B._key_codes(ID_HI, 4)
    assert ka < kb and ka[:3] == kb[:3]            # the difference is only in the fourth window
    assert (B._key_codes("ab", 1) < B._key_codes("abc", 1)) == ("ab" < "abc")     # a prefix sorts first


def test_build_time_check_rejects_non_ascii_and_identical_keys(tmp_path):
    with pytest.raises(ValueError, match="above 127"):
        B.check_account_ids(["acct_ok", "acct_café"])
    with pytest.raises(ValueError, match="same tie-break key"):
        B.check_account_ids(["ab", "ab\x00"])                 # a NUL pads like a missing character
    d = B.AuditData(revenue=_rev("café", [1]))
    with pytest.raises(ValueError, match="above 127"):
        B.build_workbook(tmp_path / "x.xlsx", d)


def test_workbook_carries_the_windows_and_the_check(tmp_path):
    path = tmp_path / "w.xlsx"
    B.build_workbook(path, B.AuditData(revenue=_rev(ID_LO, [2]) + _rev(ID_HI, [2])))
    names = openpyxl.load_workbook(path).defined_names
    assert {"rv_k1", "rv_k2", "rv_k3", "rv_k4", "rv_key_bad", "chk_idkeys"} <= set(names) and "rv_k5" not in names
    short = tmp_path / "s.xlsx"
    B.build_workbook(short, B.AuditData(revenue=_rev("acct", [1])))
    assert "rv_k2" not in openpyxl.load_workbook(short).defined_names


@needs_engine
def test_leftover_cent_goes_to_the_ascending_id_when_ids_share_a_long_prefix():
    bk = run("prefix_tie", prefix_tie())
    assert tie_cents(bk) == {ID_LO: 1}, tie_cents(bk)       # b is listed first, a is ascending
    assert bk.cell("chk_idkeys") is True and not any(v is True for v in bk.col("rv_key_bad"))


@needs_engine
def test_too_few_windows_misplace_the_cent_and_the_workbook_check_says_so():
    bk = run("prefix_tie_3", prefix_tie(), nkey=3)          # 21 characters: the two keys are equal
    assert tie_cents(bk) == {ID_HI: 1}, tie_cents(bk)       # falls back to first appearance
    assert bk.cell("chk_idkeys") is False and bk.cell("chk_all") is False
    assert bk.cell("readout_state") == "checks_failed"      # AC4: one failing check is enough, no circular reference
    assert "chk_idkeys" in bk.cell("chk_failed")            # S4: the cell names the failing check
    assert [a for a, v in zip(bk.col("rev_account_id"), bk.col("rv_key_bad")) if v is True]


def test_declared_role_is_stripped_and_an_empty_one_is_rejected(tmp_path):
    args = ["--load-dir", str(EXPORT), "--declared-on", "2026-12-01"]
    for bad in ("", "   "):
        with pytest.raises(SystemExit):
            B.main(args + ["--declared-role", bad, "-o", str(tmp_path / "e.xlsx")])
    out = tmp_path / "s.xlsx"
    B.main(args + ["--declared-role", "  finance lead  ", "-o", str(out)])
    ws = openpyxl.load_workbook(out)["Declaration"]
    assert ws["B2"].value is True and ws["B4"].value == "finance lead"

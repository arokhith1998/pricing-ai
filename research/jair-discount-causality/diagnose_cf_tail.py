"""Task A1: why did the leniency correction look near-oracle in experiment 2b
and heavy-tailed in experiments 3 and 5, with a valid instrument in both?

Runs ONE implementation of the correction (run_spline_experiment.SplineWinModel)
on fresh books built both ways:
  separate  train = make_book(20000, seed), test = make_book(1000, 10000+seed)
            (experiment 2b)
  split     one book of 21,000 deals, first 20,000 train, last 1,000 test
            (experiments 3 and 5)
and records the regret together with per-book descriptors.

Run:  python research/jair-discount-causality/diagnose_cf_tail.py
Writes results/cf_tail_diagnosis.csv.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")
GRID = np.round(np.arange(0.0, 0.4001, 0.01), 4)


def run(spec):
    warnings.filterwarnings("ignore")
    import leniency_cf as lc
    from confounded_book import make_book, true_revenue
    from run_spline_experiment import SplineWinModel
    kind, seed, rho = spec
    if kind == "split":
        book = make_book(21_000, seed, rho)
        train = book.iloc[:20_000].reset_index(drop=True)
        test = book.iloc[20_000:].reset_index(drop=True)
    else:
        train, test = make_book(20_000, seed, rho), make_book(1_000, 10_000 + seed, rho)
    fs = lc.first_stage(train)
    rev = true_revenue(test["base_logit"].to_numpy(), GRID)
    w = test["list_acv"].to_numpy()
    best = rev.max(axis=1)

    def regret(p):
        j = (p * (1 - GRID)[None, :]).argmax(axis=1)
        return (100 * (w * (best - rev[np.arange(len(j)), j])).sum() / (w * best).sum(),
                GRID[j].mean())

    cf, cf_rec = regret(SplineWinModel(train, fs.resid).curve(test, GRID, lc.spread(fs.resid, 41)))
    naive, naive_rec = regret(SplineWinModel(train).curve(test, GRID))
    rep_mean = pd.Series(fs.leniency).groupby(train["rep_id"].to_numpy()).mean()
    return {"kind": kind, "seed": seed, "rho": rho, "cf_regret": cf, "cf_rec": cf_rec,
            "naive_regret": naive, "naive_rec": naive_rec,
            "rep_spread": rep_mean.std(), "rep_range": rep_mean.max() - rep_mean.min(),
            "top_rep_gap": np.sort(rep_mean.to_numpy())[-1] - np.sort(rep_mean.to_numpy())[-2],
            "share_above_25": float((train["discount_pct"] > 0.25).mean()),
            "max_discount": float(train["discount_pct"].max())}


if __name__ == "__main__":
    todo = [(k, s, r) for k in ("split", "separate") for s in range(30, 90)
            for r in (-0.6, 0.0, 0.6)]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as pool:
        t = pd.DataFrame(list(pool.map(run, todo, chunksize=4)))
    (HERE / "results").mkdir(exist_ok=True)
    t.to_csv(HERE / "results" / "cf_tail_diagnosis.csv", index=False)
    pd.set_option("display.width", 220)
    print(t.groupby("kind").cf_regret.agg(
        mean="mean", median="median", max="max",
        above5=lambda x: (x > 5).mean()).round(2).to_string())
    bad = t[t.cf_regret > 5]
    print(f"\n{len(bad)} books above 5% regret:")
    print(bad.sort_values("cf_regret", ascending=False).round(3).to_string())
    print("\ncorrelation of cf_regret with descriptors:")
    print(t[["cf_regret", "rep_spread", "rep_range", "top_rep_gap", "share_above_25",
             "max_discount"]].corr(method="spearman")["cf_regret"].round(2).to_string())

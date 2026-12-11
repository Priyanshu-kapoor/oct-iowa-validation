r"""
Reproduce the headline numbers from a clean clone, without OCTA-500 or OCTExplorer.

Part 1 (30-image study): re-scores every committed outline pair (outlines/<eye>_<bscan>/gt.npy and iowa.npy, the ground-truth
and IOWA boundaries of the scored B-scan) with the project's own scoring code (scripts/w2tables.py), checks every RMSE and Dice
value against tables/scores_per_eye.csv, and prints the normal-looking vs diseased-looking summary.

Part 2 (78 full volumes): recomputes the per-eye summary of week 3 from week3/tables/pairwise_per_eye.csv (one row per eye and
boundary pair) and checks it against week3/tables/pairwise_median_iqr.csv.

    python demo/reproduce_scores.py            # exits with code 1 if any value does not match
"""
import csv
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import w2common as W  # noqa: E402
import w2tables as T  # noqa: E402

TOL = 1e-3   # tables are saved with 4 decimals
ok = True


def read(path):
    with open(REPO / path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(label, got, want):
    global ok
    if abs(float(got) - float(want)) > TOL:
        ok = False
        print(f"  MISMATCH {label}: recomputed {float(got):.4f}, saved {float(want):.4f}")


# ---------------------------------------------------------------- part 1: 30 B-scans from 30 eyes
print("Part 1: 30 B-scans (one per eye), IOWA vs OCTA-500 ground truth")
saved = {(r["eye"], r["a"], r["config"]): r for r in read("tables/scores_per_eye.csv")}
per_eye = []
for s in read("tables/image_selection.csv"):
    d = REPO / "outlines" / f"{s['eye']}_{s['bscan']}"
    gt, io = np.load(d / "gt.npy").astype(float), np.load(d / "iowa.npy").astype(float)   # (6 boundaries, 1 B-scan, 304)
    run = dict(eye=s["eye"], group=s["group"], config="default", image_mode=1, a=int(s["bscan"]), b=int(s["bscan"]),
               vol_a=int(s["a"]), vol_b=int(s["b"]), variant="original", gt=gt, iowa=io, um=W.UM_DEPTH,
               n_undefined=0, nudge=False)
    _, e = T.score_run(run)
    ref = saved[(s["eye"], s["bscan"], "default")]
    for k, v in e.items():
        if k.startswith(("rmse_", "dice_")):
            check(f"{s['eye']} {k}", v, ref[k])
    per_eye.append(e)
print(f"  re-scored {len(per_eye)} images; every RMSE and Dice value checked against tables/scores_per_eye.csv")

cols = [f"rmse_{b}" for b in W.GT_BOUNDARIES] + ["rmse_ALL"]
print("\n  Boundary RMSE (um), median across eyes [min-max]")
print("  " + f"{'group':<10}{'n':>3}  " + "".join(f"{c[5:]:>17}" for c in cols))
for g in ("normal", "diseased"):
    rows = [e for e in per_eye if e["group"] == g]
    cells = []
    for c in cols:
        v = np.array([e[c] for e in rows])
        cells.append(f"{np.median(v):6.1f} [{v.min():4.1f}-{v.max():5.1f}]")
    print("  " + f"{g:<10}{len(rows):>3}  " + "".join(f"{x:>17}" for x in cells))

# ---------------------------------------------------------------- part 2: 78 full volumes (week 3)
print("\nPart 2: 78 normal eyes, full 304-B-scan volumes (23,712 B-scans)")
pe = read("week3/tables/pairwise_per_eye.csv")
summ = {r["pair"]: r for r in read("week3/tables/pairwise_median_iqr.csv")}
for pair, ref in summ.items():
    v = np.array([float(r["rmse_um"]) for r in pe if r["pair"] == pair])
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    check(f"{pair} n", len(v), ref["n_eyes"])
    check(f"{pair} median", med, ref["rmse_median_um"])
    check(f"{pair} q1", q1, ref["rmse_q1_um"])
    check(f"{pair} q3", q3, ref["rmse_q3_um"])
    check(f"{pair} >20um", (v > 20).sum(), ref["n_eyes_rmse_over_20um"])
whole = summ["ILM-OB_RPE"]
eyes = {r["eye"] for r in pe}
bmeis = {r["eye"] for r in pe if r["pair"] in ("OPL/HFL-BMEIS", "BMEIS-IB_RPE") and float(r["rmse_um"]) > 20}
print(f"  {len(eyes)} eyes; per-eye medians checked against week3/tables/pairwise_median_iqr.csv")
print(f"  Whole-retina thickness RMSE: median {float(whole['rmse_median_um']):.2f} um "
      f"[IQR {float(whole['rmse_q1_um']):.2f}-{float(whole['rmse_q3_um']):.2f}]")
print(f"  Eyes with a layer touching BMEIS off by > 20 um RMSE: {len(bmeis)} of {len(eyes)}")

print("\nAll values match the saved tables." if ok else "\nSome values do NOT match the saved tables (see above).")
sys.exit(0 if ok else 1)

"""Render the submission photos into assets/. Usage: python assets/make_photos.py . assets"""
import sys
from pathlib import Path

sys.argv = [sys.argv[0], sys.argv[1], "unused.mp4"] + sys.argv[2:]
import make_video as V  # noqa: E402  (same data, palette and fonts as the video)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Circle  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
BG, INK, MUTED, ACC, BAD, GOOD = V.BG, V.INK, V.MUTED, V.ACC, V.BAD, V.GOOD


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor=BG); plt.close(fig); print("wrote", name)


def footer(ax):
    ax.text(1800, 1045, "github.com/Priyanshu-kapoor/oct-iowa-validation", ha="right", color=MUTED, fontsize=16)
    ax.text(120, 1045, "Priyanshu Kapoor, IIT Delhi  ·  Built with Claude Code", color=MUTED, fontsize=16)


# 1: the failure, on a real scan
fig = V.new_fig(); V.s_bad(fig, 6.0, 8)
for tx in fig.axes[0].texts:
    if tx.get_text().startswith("5  "):
        tx.set_text("RESULT  ·  78 NORMAL EYES, FULL VOLUMES")
save(fig, "photo1_bmeis_failure.png")

# 2: method
fig = V.new_fig(); ax = V.bg_ax(fig)
ax.text(120, 95, "HOW IT WORKS", color=ACC, fontsize=22, fontweight="bold")
ax.text(120, 175, "Checking the Iowa layer segmenter against OCTA-500 ground truth", color=INK, fontsize=38, fontweight="bold")
steps = [("1", "OCTA-500 scans", "Public 3 mm OCT scans,\n304 B-scans per eye,\nwith hand-corrected\nlayer boundaries"),
         ("2", "Volume files", "Scans written as volumes\nOCTExplorer can open,\nwith the correct\nvoxel size"),
         ("3", "OCTExplorer", "Iowa Reference\nAlgorithms, default\nsettings, no edits.\nA Python script clicks\nthrough its window"),
         ("4", "Scoring", "IOWA vs ground truth\nat every A-scan:\nboundary error, layer\noverlap, thickness error"),
         ("5", "Checkable results", "Every number saved\nin a CSV table.\nOne script re-checks\nthem from a clean clone")]
bw, gap, x0, y0, bh = 300, 45, 120, 300, 420
for i, (n, title, body) in enumerate(steps):
    x = x0 + i * (bw + gap)
    ax.add_patch(FancyBboxPatch((x, y0), bw, bh, boxstyle="round,pad=0,rounding_size=22", fc="#16213a", ec="#2b3858", lw=2))
    ax.add_patch(Circle((x + 50, y0 + 55), 28, fc=ACC, ec="none"))
    ax.text(x + 50, y0 + 57, n, ha="center", va="center", color=BG, fontsize=22, fontweight="bold")
    ax.text(x + 24, y0 + 140, title, color=INK, fontsize=22, fontweight="bold", va="center")
    ax.text(x + 24, y0 + 190, body, color=MUTED, fontsize=16, va="top", linespacing=1.5)
    if i < len(steps) - 1:
        ax.annotate("", xy=(x + bw + gap - 6, y0 + bh / 2), xytext=(x + bw + 6, y0 + bh / 2),
                    arrowprops=dict(arrowstyle="-|>", color=ACC, lw=3, mutation_scale=22))
for j, (k, v) in enumerate([("Week 2", "30 B-scans from 30 eyes: 21 normal-looking, 9 with cysts or swelling"),
                            ("Week 3", "78 normal eyes as full volumes: 23,712 B-scans, 7,208,448 A-scans, about 5 minutes per eye")]):
    ax.text(120, 820 + j * 60, k, color=ACC, fontsize=22, fontweight="bold")
    ax.text(270, 820 + j * 60, v, color=INK, fontsize=22)
footer(ax); save(fig, "photo2_method.png")

# 3: results
fig = V.new_fig(); ax = V.bg_ax(fig)
ax.text(120, 95, "RESULTS  ·  78 NORMAL EYES, FULL VOLUMES", color=ACC, fontsize=22, fontweight="bold")
ax.text(120, 175, "Total thickness is right. One inner boundary often is not.", color=INK, fontsize=38, fontweight="bold")
p = fig.add_axes([0.07, 0.26, 0.46, 0.5]); p.set_facecolor(BG)
vals = np.array([v for _, v in V.whole])
p.bar(np.arange(78), vals, color=[BAD if v > 10 else ACC for v in vals], width=0.75)
p.axhline(V.med, color=GOOD, lw=3, ls="--"); p.axhline(3.125, color=MUTED, lw=1.5, ls=":")
p.text(0, V.med + 0.6, f"median eye: {V.med:.2f} µm", color=GOOD, fontsize=20, fontweight="bold")
p.text(40, 3.125 + 0.45, "one pixel = 3.125 µm", color=MUTED, fontsize=16, ha="center")
p.text(76, 13.2, "1 outlier eye", color=BAD, fontsize=16, ha="right", va="center")
p.set_ylim(0, 14.5); p.set_xlim(-1, 78); p.set_xticks([])
p.set_ylabel("Whole-retina thickness error (µm)", color=MUTED, fontsize=17)
p.set_xlabel("78 eyes, best to worst", color=MUTED, fontsize=17)
p.tick_params(colors=MUTED, labelsize=14)
for s in ("top", "right"): p.spines[s].set_visible(False)
for s in ("left", "bottom"): p.spines[s].set_color("#2b3858")
ax.text(1150, 290, "Layers next to BMEIS (photoreceptors)", color=INK, fontsize=22, fontweight="bold")
for i, e in enumerate(V.eyes):
    cx, cy = 1170 + (i % 13) * 46, 360 + (i // 13) * 46
    ax.add_patch(Circle((cx, cy), 17, fc=BAD if e in V.bmeis_bad else "#2b3858", ec="none"))
ax.text(1150, 690, "32 of 78", color=BAD, fontsize=52, fontweight="bold", va="center")
ax.text(1450, 690, "eyes have a layer next to BMEIS\noff by more than 20 µm", color=INK, fontsize=20, va="center", linespacing=1.4)
ax.text(120, 950, "Whole-retina thickness only uses the top and bottom boundaries, so it cannot see a misplaced inner boundary.",
        color=MUTED, fontsize=21)
footer(ax); save(fig, "photo3_results.png")

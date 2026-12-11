"""Render the explainer video frames. Usage: python assets/make_video.py . out.mp4 [--durations d1,...,d8]. Narration: assets/narration.txt, Kokoro TTS voice af_heart (Apache-2.0), mixed in with ffmpeg."""
import csv
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Ellipse, FancyBboxPatch, Circle, FancyArrowPatch
import numpy as np

REPO = Path(sys.argv[1]); OUT = sys.argv[2]
STILLS = Path(sys.argv[sys.argv.index("--stills") + 1]) if "--stills" in sys.argv else None
FPS, W, H = 24, 1920, 1080

for f in font_manager.findSystemFonts():
    if "/inter/" in f.lower():
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"

BG, INK, MUTED, ACC, BAD, GOOD = "#0f1729", "#f4f6fb", "#9aa6bf", "#5aa9ff", "#ff7a59", "#5fd39a"
BCOL = ["#e15759", "#f28e2b", "#59a14f", "#4e9bd6", "#b07aa1", "#c49a6c"]
BNAMES = ["ILM", "IPL-INL", "OPL-HFL", "BMEIS", "IB_RPE", "OB_RPE"]

# ---------------------------------------------------------------- data (all from the repository)
gt = np.load(REPO / "outlines/10372_143/gt.npy")[:, 0, :]          # 6 x 304 depth px, eye 10372, B-scan 143
whole = [(r["eye"], float(r["whole_retina_thickness_rmse_um"]))
         for r in csv.DictReader(open(REPO / "week3/tables/whole_retina_rmse_per_eye.csv"))]
whole.sort(key=lambda t: t[1])
pe = list(csv.DictReader(open(REPO / "week3/tables/pairwise_per_eye.csv")))
eyes = sorted({r["eye"] for r in pe})
bmeis_bad = {r["eye"] for r in pe if r["pair"] in ("OPL/HFL-BMEIS", "BMEIS-IB_RPE") and float(r["rmse_um"]) > 20}
nums = {r["quantity"]: r["value"] for r in csv.DictReader(open(REPO / "week3/tables/ppt_numbers.csv"))}
med = float(np.median([v for _, v in whole]))
assert len(eyes) == 78 and len(bmeis_bad) == 32 and abs(med - 2.8925) < 1e-3
assert nums["bscans_scored"] == "23712" and nums["ascans_scored"] == "7208448"
overlay = plt.imread(REPO / "week3/figures/ppt/rep_bmeis_10372_overlay.png")


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a))


def new_fig():
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=BG)
    return fig


def bg_ax(fig):
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1920); ax.set_ylim(1080, 0); ax.axis("off")
    ax.set_facecolor(BG)
    return ax


def caption(ax, text, alpha, y=985, size=30):
    ax.text(960, y, text, ha="center", va="center", color=INK, fontsize=size, alpha=alpha, wrap=True)


def kicker(ax, text, alpha):
    ax.text(120, 95, text.upper(), color=ACC, fontsize=22, fontweight="bold", alpha=alpha)


# ---------------------------------------------------------------- scenes: (duration s, draw(fig, t, d))
def s_title(fig, t, d):
    ax = bg_ax(fig)
    a = ramp(t, 0.2, 1.2) * (1 - ramp(t, d - 0.5, d))
    ax.text(960, 400, "Does a standard retina tool", ha="center", color=INK, fontsize=64, fontweight="bold", alpha=a)
    ax.text(960, 490, "measure every layer correctly?", ha="center", color=INK, fontsize=64, fontweight="bold", alpha=a)
    b = ramp(t, 1.2, 2.2) * (1 - ramp(t, d - 0.5, d))
    ax.text(960, 610, "An independent check of the Iowa layer segmenter (OCTExplorer)", ha="center", color=MUTED, fontsize=32, alpha=b)
    ax.text(960, 665, "on 78 full OCT scans from the public OCTA-500 dataset", ha="center", color=MUTED, fontsize=32, alpha=b)


def s_layers(fig, t, d):
    ax = bg_ax(fig)
    fo = 1 - ramp(t, d - 0.5, d)
    kicker(ax, "1  What is being measured", ramp(t, 0, 0.6) * fo)
    p = fig.add_axes([0.07, 0.2, 0.52, 0.64]); p.set_facecolor("#16213a")
    xs = np.arange(304) * 3000 / 304 / 1000
    k = int(304 * ramp(t, 0.6, 3.6))
    for g in range(6):
        if k > 1:
            p.plot(xs[:k], gt[g, :k], color=BCOL[g], lw=3, alpha=fo)
    p.set_xlim(0, 3); p.set_ylim(gt.max() + 25, gt.min() - 25)
    p.set_xlabel("Position across the scan (mm)", color=MUTED, fontsize=18); p.set_ylabel("Depth", color=MUTED, fontsize=18)
    p.tick_params(colors=MUTED, labelsize=14); p.set_yticks([])
    for s in p.spines.values(): s.set_color("#2b3858")
    la = ramp(t, 3.4, 4.4) * fo
    ly = gt[:, -1].copy()
    for g in range(1, 6):
        ly[g] = max(ly[g], ly[g - 1] + 9)
    for g in range(6):
        p.text(3.04, ly[g], BNAMES[g], color=BCOL[g], fontsize=20, va="center", fontweight="bold", alpha=la, clip_on=False)
    ax.text(1310, 330, "An OCT scan is a cross-section\nof the back of the eye.", color=INK, fontsize=26, va="top", alpha=ramp(t, 0.8, 1.6) * fo, linespacing=1.4)
    ax.text(1310, 480, "Six boundaries split the retina\ninto layers. Doctors track\nhow thick each layer is.", color=INK, fontsize=26, va="top", alpha=ramp(t, 2.6, 3.4) * fo, linespacing=1.4)
    ax.text(1310, 690, "Shown: ground-truth boundaries\nof one normal eye (10372)", color=MUTED, fontsize=20, va="top", alpha=ramp(t, 3.4, 4.4) * fo, linespacing=1.4)


def s_compare(fig, t, d):
    ax = bg_ax(fig)
    fo = 1 - ramp(t, d - 0.5, d)
    kicker(ax, "2  The question", ramp(t, 0, 0.6) * fo)
    ax.text(120, 190, "OCTExplorer finds these boundaries automatically.", color=INK, fontsize=36, fontweight="bold", alpha=ramp(t, 0.2, 1.0) * fo)
    ax.text(120, 250, "How close are its lines to the hand-corrected ground truth?", color=INK, fontsize=36, alpha=ramp(t, 0.8, 1.6) * fo)
    x = np.linspace(200, 1720, 400)
    y_gt = 560 + 60 * np.sin((x - 200) / 1520 * np.pi * 1.5)
    y_io = y_gt - np.where(x > 1100, 70 * ease_arr((x - 1100) / 250), 0) + 6 * np.sin(x / 40)
    a = ramp(t, 1.6, 2.4) * fo
    ax.plot(x, y_gt, color=GOOD, lw=4, alpha=a)
    ax.plot(x, y_io, color=BAD, lw=4, ls=(0, (6, 4)), alpha=ramp(t, 2.2, 3.0) * fo)
    ax.text(200, 470, "Ground truth (OCTA-500)", color=GOOD, fontsize=24, alpha=a)
    ax.text(200, 730, "OCTExplorer", color=BAD, fontsize=24, alpha=ramp(t, 2.2, 3.0) * fo)
    b = ramp(t, 3.2, 4.0) * fo
    for xi in (1300, 1550):
        i = np.argmin(abs(x - xi))
        ax.annotate("", xy=(x[i], y_io[i]), xytext=(x[i], y_gt[i]),
                    arrowprops=dict(arrowstyle="<->", color=INK, lw=2, alpha=b, shrinkA=0, shrinkB=0))
    ax.text(1650, 820, "Illustration", color=MUTED, fontsize=18, ha="right", alpha=a)
    caption(ax, "At every point of every scan, measure the gap between the two lines (in micrometres, µm).", b)


def ease_arr(z):
    z = np.clip(z, 0, 1)
    return z * z * (3 - 2 * z)


def s_scale(fig, t, d):
    ax = bg_ax(fig)
    fo = 1 - ramp(t, d - 0.5, d)
    kicker(ax, "3  How it was done", ramp(t, 0, 0.6) * fo)
    ax.text(120, 190, "OCTExplorer is used through its window, one click at a time.", color=INK, fontsize=32, fontweight="bold", alpha=ramp(t, 0.2, 1.0) * fo)
    ax.text(120, 250, "So a Python script, written with Claude Code, operated it the way a person would.", color=INK, fontsize=30, alpha=ramp(t, 0.8, 1.6) * fo)
    stats = [("78", 78, "normal eyes,\nfull scans"), ("23,712", 23712, "B-scans\n(cross-sections)"),
             ("7,208,448", 7208448, "A-scans\n(depth lines) compared"), ("~5 min", None, "per eye\n(median 300 s)")]
    for i, (txt, n, lab) in enumerate(stats):
        cx = 300 + i * 440
        a = ramp(t, 1.8 + 0.5 * i, 2.6 + 0.5 * i) * fo
        box = FancyBboxPatch((cx - 190, 380), 380, 330, boxstyle="round,pad=0,rounding_size=24", fc="#16213a", ec="#2b3858", lw=2, alpha=a)
        ax.add_patch(box)
        if n is not None:
            v = int(round(n * ramp(t, 2.0 + 0.5 * i, 4.5 + 0.5 * i)))
            val = f"{v:,}"
        else:
            val = txt
        ax.text(cx, 520, val, ha="center", va="center", color=ACC, fontsize=46 if len(txt) > 6 else 64, fontweight="bold", alpha=a)
        ax.text(cx, 630, lab, ha="center", va="center", color=MUTED, fontsize=24, alpha=a, linespacing=1.3)
    caption(ax, "Every point was scored against the ground truth, and every number is saved in a table.", ramp(t, 4.6, 5.4) * fo)


def s_good(fig, t, d):
    ax = bg_ax(fig)
    fo = 1 - ramp(t, d - 0.5, d)
    kicker(ax, "4  Result: total thickness", ramp(t, 0, 0.6) * fo)
    ax.text(120, 190, "Whole-retina thickness is almost exactly right.", color=INK, fontsize=38, fontweight="bold", alpha=ramp(t, 0.2, 1.0) * fo)
    p = fig.add_axes([0.08, 0.2, 0.84, 0.58]); p.set_facecolor(BG)
    vals = np.array([v for _, v in whole])
    g = ramp(t, 0.8, 3.0)
    p.bar(np.arange(78), vals * g, color=[BAD if v > 10 else ACC for v in vals], width=0.75, alpha=fo)
    p.set_ylim(0, 14.5); p.set_xlim(-1, 78)
    m = ramp(t, 3.0, 3.8) * fo
    p.axhline(med, color=GOOD, lw=3, ls="--", alpha=m)
    p.text(-0.5, med + 0.55, f"median eye: {med:.2f} µm", color=GOOD, fontsize=22, fontweight="bold", alpha=m)
    p.axhline(3.125, color=MUTED, lw=1.5, ls=":", alpha=m)
    p.text(40, 3.125 + 0.45, "one pixel of the scan = 3.125 µm", color=MUTED, fontsize=18, ha="center", alpha=m)
    p.text(76, 13.2, "1 outlier eye", color=BAD, fontsize=18, ha="right", va="center", alpha=m)
    p.set_ylabel("Thickness error per eye (µm)", color=MUTED, fontsize=18); p.set_xticks([])
    p.set_xlabel("78 eyes, sorted from best to worst", color=MUTED, fontsize=18)
    p.tick_params(colors=MUTED, labelsize=14)
    for s in ("top", "right"): p.spines[s].set_visible(False)
    for s in ("left", "bottom"): p.spines[s].set_color("#2b3858")
    caption(ax, "For the median eye the error is smaller than a single pixel of the scan.", ramp(t, 3.6, 4.4) * fo)


def s_bad(fig, t, d):
    ax = bg_ax(fig)
    fo = 1 - ramp(t, d - 0.5, d)
    kicker(ax, "5  Result: layer by layer", ramp(t, 0, 0.6) * fo)
    ax.text(120, 175, "But one inner boundary, BMEIS (in the photoreceptors), often goes wrong.", color=INK, fontsize=34, fontweight="bold", alpha=ramp(t, 0.2, 1.0) * fo)
    a = ramp(t, 0.6, 1.4) * fo
    im = fig.add_axes([0.18, 0.16, 0.64, 0.62]); im.imshow(overlay, alpha=a); im.axis("off")
    # jump region of IOWA's BMEIS line: about 1.9-3.0 mm across, depth 305-350 px (image pixels measured on the figure)
    e = ramp(t, 2.0, 2.8) * fo
    im.add_patch(Ellipse((1150, 485), 540, 180, fill=False, ec="#ffd166", lw=5, alpha=e))
    caption(ax, "Eye 10372. Solid lines: ground truth. Dashed: OCTExplorer. The blue dashed line climbs into the wrong layer.", ramp(t, 2.4, 3.2) * fo, size=26)


def s_count(fig, t, d):
    ax = bg_ax(fig)
    fo = 1 - ramp(t, d - 0.5, d)
    kicker(ax, "5  Result: layer by layer", fo)
    ax.text(120, 190, "This is not a one-off.", color=INK, fontsize=38, fontweight="bold", alpha=ramp(t, 0.2, 1.0) * fo)
    cols, r = 13, 30
    for i, e in enumerate(eyes):
        cx, cy = 330 + (i % cols) * 80, 340 + (i // cols) * 80
        bad = e in bmeis_bad
        a = ramp(t, 0.6 + i * 0.012, 1.2 + i * 0.012) * fo
        col = BAD if (bad and t > 2.2) else "#2b3858"
        ax.add_patch(Circle((cx, cy), r, fc=col, ec="none", alpha=a))
    k = ramp(t, 2.2, 3.0) * fo
    ax.text(1440, 480, "32 of 78", color=BAD, fontsize=72, fontweight="bold", alpha=k, va="center")
    ax.text(1440, 580, "normal eyes have a layer\nnext to BMEIS that is off\nby more than 20 µm", color=INK, fontsize=26, alpha=k, va="top", linespacing=1.4)
    caption(ax, "Each dot is one eye. Total thickness hides this, because it only uses the top and bottom boundaries.", ramp(t, 3.2, 4.0) * fo, size=27)


def s_end(fig, t, d):
    ax = bg_ax(fig)
    a = ramp(t, 0.2, 1.0)
    ax.text(960, 330, "Total thickness looks fine.", ha="center", color=INK, fontsize=56, fontweight="bold", alpha=a)
    ax.text(960, 420, "Layer by layer, check before you trust.", ha="center", color=BAD, fontsize=56, fontweight="bold", alpha=ramp(t, 1.0, 1.8))
    b = ramp(t, 2.0, 2.8)
    ax.text(960, 590, "Re-check every number in 30 seconds:  python demo/reproduce_scores.py", ha="center", color=MUTED, fontsize=26, alpha=b, family="DejaVu Sans Mono")
    ax.text(960, 660, "github.com/Priyanshu-kapoor/oct-iowa-validation", ha="center", color=ACC, fontsize=32, alpha=b)
    ax.text(960, 800, "Research direction: Priyanshu Kapoor, IIT Delhi   ·   Built with Claude Code", ha="center", color=INK, fontsize=26, alpha=ramp(t, 2.8, 3.6))
    ax.text(960, 860, "Data: OCTA-500 (Li et al.). Software: Iowa Reference Algorithms, University of Iowa Research Foundation.", ha="center", color=MUTED, fontsize=18, alpha=ramp(t, 2.8, 3.6))


SCENES = [(5, s_title), (8, s_layers), (8, s_compare), (9, s_scale), (8, s_good), (8, s_bad), (7, s_count), (7, s_end)]
if "--durations" in sys.argv:   # stretch scenes to fit the narration
    _d = [float(x) for x in sys.argv[sys.argv.index("--durations") + 1].split(",")]
    SCENES = [(max(d0, d1), fn) for (d0, fn), d1 in zip(SCENES, _d)]

if __name__ == "__main__":
    total = sum(d for d, _ in SCENES)
    print("duration", total, "s")
    ff = None if STILLS else subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for si, (d, fn) in enumerate(SCENES):
        times = [d * 0.75] if STILLS else [i / FPS for i in range(int(round(d * FPS)))]
        for t in times:
            fig = new_fig(); fn(fig, t, d)
            fig.canvas.draw()
            buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]
            if STILLS:
                STILLS.mkdir(parents=True, exist_ok=True); plt.imsave(STILLS / f"scene{si + 1}.png", buf)
            else:
                ff.stdin.write(np.ascontiguousarray(buf).tobytes())
            plt.close(fig)
    if ff:
        ff.stdin.close(); ff.wait(); print("wrote", OUT)

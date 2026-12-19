"""Figures of the report, drawn from gateway/output (run gateway/prepare_data.py and evaluate.py first).

Run from the project root:  .venv\\Scripts\\python.exe report\\graphics\\scripts\\make_figures.py
Writes PDF files into report/graphics/{theory,sys-design,eval}/ and prints the numbers quoted in the text.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, Circle
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "gateway"))
from bayes import GROUNDTRUTH, NODES, desk_cells, desk_positions, fingerprints, probabilities  # noqa: E402
import evaluate as ev  # noqa: E402

G = ROOT / "report" / "graphics"
OUT = ROOT / "gateway" / "output"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]          # categorical slots 1-4, fixed order
INK, MUTE, GRID = "#191919", "#666666", "#d9d9d9"
BLUES = LinearSegmentedColormap.from_list("blues", ["#f2f7fe", "#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#0f4a96", "#0e3d7e"])
CELL, SIZE = GROUNDTRUTH["cell_m"], GROUNDTRUTH["cells"] * GROUNDTRUTH["cell_m"]
SIGMA = json.loads((OUT / "eval" / "results.json").read_text(encoding="utf-8"))["sigma_db"]
SHORT = {"401_1 -> 401_2": "401: 18 Nov\n-> 28 Nov", "401_2 -> 401_1": "401: 28 Nov\n-> 18 Nov",
         "401_1 + 401_2 -> 302": "two 401 sets\n-> 302", "302 + 401_2 -> 401_1": "302 + 401 (28)\n-> 401 (18)",
         "302 + 401_1 -> 401_2": "302 + 401 (18)\n-> 401 (28)"}
LABEL = {"302": "302 (28 Nov)", "401_1": "401 (18 Nov)", "401_2": "401 (28 Nov)"}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 10, "axes.edgecolor": MUTE, "axes.labelcolor": INK, "xtick.color": MUTE, "ytick.color": MUTE,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "grid.color": GRID,
    "grid.linewidth": 0.6, "legend.frameon": False, "lines.linewidth": 2, "savefig.bbox": "tight",
})


def save(fig, folder, name):
    path = G / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path.relative_to(ROOT))


def room(ax, key, values=None, vmax=None, labels=None, truth=None, cmap=BLUES, show_nodes=True):
    """Draw the 9 x 9 m room: grid, podium, desks (optionally coloured), nodes."""
    for k in range(GROUNDTRUTH["cells"] + 1):
        ax.plot([k * CELL] * 2, [0, SIZE], color=GRID, lw=0.4, zorder=0)
        ax.plot([0, SIZE], [k * CELL] * 2, color=GRID, lw=0.4, zorder=0)
    ax.add_patch(Rectangle((0, 0), SIZE, SIZE, fill=False, ec=INK, lw=1.2))
    ax.add_patch(Rectangle((3.0, SIZE + 0.15), 3.0, 0.45, fc="#e9e9e9", ec=MUTE, lw=0.8, clip_on=False))
    ax.text(4.5, SIZE + 0.38, "Podium", ha="center", va="center", fontsize=8, color=INK)
    r = GROUNDTRUTH["rooms"][key]
    centres = desk_positions(r)
    for zone, (c0, c1, r0, r1) in desk_cells(r).items():
        v = None if values is None else values.get(zone)
        fc = "white" if v is None else cmap(min(v / vmax, 1))
        ax.add_patch(Rectangle(((c0 - 1) * CELL + 0.04, (r0 - 1) * CELL + 0.04), (c1 - c0 + 1) * CELL - 0.08,
                               (r1 - r0 + 1) * CELL - 0.08, fc=fc, ec=INK, lw=2.2 if zone == truth else 0.7, zorder=2))
        dark = v is not None and v / vmax > 0.55
        text = zone if labels is None else labels.get(zone, zone)
        ax.text(*centres[zone], text, ha="center", va="center", fontsize=7, color="white" if dark else INK, zorder=3)
    if show_nodes:
        for node, (x, y) in GROUNDTRUTH["nodes"].items():
            ax.add_patch(Rectangle((x - 0.17, y - 0.17), 0.34, 0.34, fc=INK, zorder=4, clip_on=False))
            ax.text(x + (0.3 if x == 0 else -0.3), y + (0.5 if y else -0.35), node, fontsize=8, color=INK,
                    ha="left" if x == 0 else "right", va="center")
    ax.set(xlim=(-0.4, SIZE + 0.4), ylim=(SIZE + 0.8, -0.8), aspect="equal")
    ax.set_xticks([0, 3, 6, 9]); ax.set_yticks([0, 3, 6, 9])
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")


windows = pd.DataFrame(json.loads((OUT / "windows.json").read_text(encoding="utf-8")))
frames = pd.DataFrame(json.loads((OUT / "frames.json").read_text(encoding="utf-8")))
fp = {k: json.loads((OUT / f"fingerprint_{k}.json").read_text(encoding="utf-8"))["desks"] for k in GROUNDTRUTH["rooms"]}

# ---------- Theory: path loss with the measured fingerprints ----------
pts = []
for key, desks in fp.items():
    for d in desks:
        for node, v in zip(NODES, d["fingerprint"]):
            nx, ny = GROUNDTRUTH["nodes"][node]
            pts.append((np.hypot(d["x_m"] - nx, d["y_m"] - ny), v))
pts = np.array(pts)
slope, icpt = np.polyfit(np.log10(pts[:, 0]), pts[:, 1], 1)
pred = slope * np.log10(pts[:, 0]) + icpt
r2 = 1 - ((pts[:, 1] - pred) ** 2).sum() / ((pts[:, 1] - pts[:, 1].mean()) ** 2).sum()
print(f"path loss fit on {len(pts)} fingerprint values: n = {-slope / 10:.2f}, P(1 m) = {icpt:.1f} dBm, R2 = {r2:.2f}")
fig, ax = plt.subplots(figsize=(6, 3.6))
d = np.linspace(0.5, 12, 200)
ax.scatter(pts[:, 0], pts[:, 1], s=10, color="#9c9c9c", lw=0, label="Measured fingerprints (300 values)", zorder=1)
for n, c in zip([2, 3, 4], SERIES):
    ax.plot(d, -40 - 10 * n * np.log10(d), color=c, label=f"Model, $n = {n}$, $P_0 = -40$ dBm")
ax.set(xlabel="Horizontal distance to the node (m)", ylabel="RSSI (dBm)", xlim=(0, 12), ylim=(-90, -25))
ax.grid(axis="y")
ax.legend(fontsize=8, loc="upper right")
save(fig, "theory", "pathloss.pdf")

# ---------- Theory: multipath sketch ----------
fig, ax = plt.subplots(figsize=(5.4, 3.2))
ax.add_patch(Rectangle((0, 0), 9, 5, fill=False, ec=INK, lw=1.5))
tx, rx = np.array([2.0, 3.2]), np.array([7.6, 1.6])
ax.add_patch(Rectangle((2.9, 3.9), 1.4, 0.5, fc="#e9d8c4", ec=MUTE))
ax.text(3.6, 4.15, "desk", ha="center", va="center", fontsize=8)
ax.add_patch(Circle((5.9, 2.15), 0.32, fc="#9c9c9c", ec=MUTE))
ax.text(5.9, 1.55, "person", ha="center", fontsize=8)
ax.plot(*zip(tx, rx), color=SERIES[0], lw=2, label="Direct path (blocked)")
for wall in [np.array([4.6, 5.0]), np.array([5.2, 0.0])]:
    ax.plot(*zip(tx, wall, rx), color=SERIES[1], lw=1.5, ls="--")
ax.plot([], [], color=SERIES[1], ls="--", label="Reflections from walls")
ax.plot(*tx, "o", color=INK, ms=8); ax.text(tx[0], tx[1] + 0.35, "phone (Tx)", ha="center", fontsize=9)
ax.plot(*rx, "s", color=INK, ms=8); ax.text(rx[0], rx[1] - 0.45, "node (Rx)", ha="center", fontsize=9)
ax.set(xlim=(-0.2, 9.2), ylim=(5.2, -0.6), aspect="equal", xticks=[], yticks=[])
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(fontsize=8, loc="lower left", bbox_to_anchor=(0, -0.22), ncol=2)
save(fig, "theory", "multipath.pdf")

# ---------- Theory: multilateration with noisy distances (illustration) ----------
fig, ax = plt.subplots(figsize=(3.8, 3.8))
true = np.array([5.4, 3.6])
rng = np.random.default_rng(3)
for (node, (x, y)), c in zip(GROUNDTRUTH["nodes"].items(), SERIES):
    r = np.hypot(*(true - [x, y])) * rng.uniform(0.8, 1.25)
    ax.add_patch(Circle((x, y), r, fill=False, ec=c, lw=1.5))
    ax.plot(x, y, "s", color=c, ms=7, clip_on=False)
    ax.text(x + (0.3 if x == 0 else -0.3), y + (0.55 if y else -0.35), f"{node}, $d_{node[-1]}$", fontsize=8,
            ha="left" if x == 0 else "right")
ax.plot(*true, "o", color=INK, ms=7, label="True position")
ax.plot(5.0, 4.1, "x", color=INK, ms=9, mew=2, label="Least-squares estimate")
ax.add_patch(Rectangle((0, 0), 9, 9, fill=False, ec=INK))
ax.set(xlim=(-0.5, 9.5), ylim=(9.8, -0.8), aspect="equal", xlabel="x (m)", ylabel="y (m)")
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
save(fig, "theory", "multilateration.pdf")


def bars(ax, groups, series, values, colors=SERIES, width=0.8, fmt="{:.0f}", fontsize=7):
    """Grouped vertical bars with the value written above each bar."""
    n = len(series)
    w = width / n
    for j, name in enumerate(series):
        x = np.arange(len(groups)) + (j - (n - 1) / 2) * w
        b = ax.bar(x, values[j], w * 0.92, color=colors[j], label=name)
        for xi, v in zip(x, values[j]):
            ax.text(xi, v + (abs(v) * 0.01 if v >= 0 else 0), fmt.format(v), ha="center", va="bottom",
                    fontsize=fontsize, color=INK)
    ax.set_xticks(range(len(groups)), groups)
    ax.grid(axis="y")


# ---------- Worked example (real): fingerprints of 401_1, window of Z12_run01 in 401_2 ----------
names, table = fingerprints(*(lambda w: (w.zone, w[NODES].to_numpy()))(windows[windows.dataset == "401_1"]))
w0 = windows[(windows.dataset == "401_2") & (windows.run == "Z12_run01") & (windows.window == 0)].iloc[0]
r = w0[NODES].to_numpy(float)
p = probabilities(r, table, SIGMA)
d2 = ((r - table) ** 2).sum(axis=1)
order = np.argsort(-p)
print("worked example r =", r.round(2).tolist())
for i in order[:5]:
    print(f"  {names[i]}: F = {table[i].round(2).tolist()}  D2 = {d2[i]:.1f}  p = {100 * p[i]:.1f} %")
xy = np.array([desk_positions(GROUNDTRUTH['rooms']['401_2'])[z] for z in names])
print("  expected position", (p @ xy).round(2).tolist(), "true", desk_positions(GROUNDTRUTH['rooms']['401_2'])['Z12'])
fig, ax = plt.subplots(figsize=(6.4, 3.0))
top = order[:10]
cols = [SERIES[1] if names[i] == "Z12" else SERIES[0] for i in top]
ax.bar(range(10), 100 * p[top], 0.7, color=cols)
for k, i in enumerate(top):
    ax.text(k, 100 * p[i] + 0.3, f"{100 * p[i]:.1f}", ha="center", va="bottom", fontsize=8, color=INK)
ax.set_xticks(range(10), [names[i] for i in top])
ax.bar([0], [0], color=SERIES[1], label="True desk (Z12)")
ax.bar([0], [0], color=SERIES[0], label="Other desks")
ax.set(ylabel="Probability (%)", ylim=(0, 23))
ax.grid(axis="y")
ax.legend(fontsize=8)
save(fig, "theory", "posterior_example.pdf")

# ---------- System design: desk layout of the rooms ----------
# Each desk Zk is a two-seat desk; the phone was placed at the desk centre (marker).
# The gaps between neighbouring desk centres are written along the top and the right edge.
fig, axes = plt.subplots(1, 2, figsize=(7.6, 4.5))
for ax, key, title in zip(axes, ["302", "401_2"], ["Room 302-C4", "Room 401-C4"]):
    room(ax, key)
    ax.set_title(title, fontsize=10, pad=4)
    ax.set_ylim(SIZE + 0.8, -1.5)
    r = GROUNDTRUTH["rooms"][key]
    pos = desk_positions(r)
    for zone, (x, y) in pos.items():
        ax.add_patch(Rectangle((x - 0.06, y + 0.08), 0.12, 0.19, fc=SERIES[1], ec=INK, lw=0.4, zorder=5))
    xs = sorted({round(x, 2) for x, _ in pos.values()})
    ys = sorted({round(y, 2) for _, y in pos.values()})
    for a, b in zip(xs, xs[1:]):
        ax.annotate("", (a, -1.0), (b, -1.0), arrowprops=dict(arrowstyle="<->", color=MUTE, lw=0.7), annotation_clip=False)
        ax.text((a + b) / 2, -1.12, f"{b - a:.1f}", ha="center", va="bottom", fontsize=6.5, color=INK)
    for a, b in zip(ys, ys[1:]):
        ax.annotate("", (SIZE + 0.45, a), (SIZE + 0.45, b), arrowprops=dict(arrowstyle="<->", color=MUTE, lw=0.7), annotation_clip=False)
        ax.text(SIZE + 0.55, (a + b) / 2, f"{b - a:.1f}", ha="left", va="center", fontsize=6.5, color=INK)
axes[1].set_ylabel("")
fig.text(0.5, -0.02, "Orange mark: phone position at the centre of the desk.   Arrows: distance between neighbouring desk centres (m).",
         ha="center", fontsize=7.5, color=INK)
save(fig, "sys-design", "layout_rooms.pdf")

# ---------- Evaluation: frames per second per node ----------
f = frames.assign(second=(frames.t // 1).astype(int))
rate = f.groupby(["dataset", "run", "second"])[NODES].count().groupby(["dataset", "run"]).mean()
keys = list(GROUNDTRUTH["rooms"])
med = [[float(np.median(rate.loc[k, n])) for k in keys] for n in NODES]
low = [[float(rate.loc[k, n].min()) for k in keys] for n in NODES]
for n, m, l in zip(NODES, med, low):
    print(n, "median", np.round(m, 1), "lowest run", np.round(l, 1))
fig, ax = plt.subplots(figsize=(6.4, 3.0))
bars(ax, [LABEL[k] for k in keys], NODES, med, fmt="{:.1f}")
ax.set(ylabel="Frames per second\n(median over the runs)", ylim=(0, 25))
ax.legend(ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.15))
save(fig, "eval", "frames_per_node.pdf")

near = {}
for key, ds in fp.items():
    n = 0
    for d in ds:
        dist = [np.hypot(d["x_m"] - x, d["y_m"] - y) for x, y in GROUNDTRUTH["nodes"].values()]
        n += int(np.argmax(d["fingerprint"]) == np.argmin(dist))
    near[key] = n
print("desks strongest at the nearest node:", near)

# ---------- Evaluation: fingerprint table of room 401 on both days ----------
a = {d["zone"]: d["fingerprint"] for d in fp["401_1"]}
b = {d["zone"]: d["fingerprint"] for d in fp["401_2"]}
lines = [r"\begin{tabular}{l rrrr rrrr r}", r"\toprule",
         r" & \multicolumn{4}{c}{18 November (dBm)} & \multicolumn{4}{c}{28 November (dBm)} & Change \\",
         r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
         r"Desk & ESP01 & ESP02 & ESP03 & ESP04 & ESP01 & ESP02 & ESP03 & ESP04 & RMS (dB) \\", r"\midrule"]
fmt = lambda v: f"${v:.1f}$".replace("-", "-")
for z in ev.ZONES:
    rms = np.sqrt(np.mean((np.array(b[z]) - np.array(a[z])) ** 2))
    lines.append(f"{z} & " + " & ".join(fmt(v) for v in a[z] + b[z]) + f" & {rms:.1f} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(G / "eval" / "fingerprint_table.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote report/graphics/eval/fingerprint_table.tex")

# ---------- Evaluation: three sizes of RSSI change ----------
diffs = np.concatenate([np.array([b[z][j] - a[z][j] for z in ev.ZONES]) for j in range(4)])
same = windows.groupby(["dataset", "zone"])[NODES].std().stack()
nb = []
for key, ds in fp.items():
    pos = np.array([[d["x_m"], d["y_m"]] for d in ds]); F = np.array([d["fingerprint"] for d in ds])
    for i in range(len(ds)):
        dist = np.hypot(*(pos - pos[i]).T); dist[i] = np.inf
        nb.append(F[np.argmin(dist)] - F[i])
nb = np.concatenate(nb)
rms = lambda v: float(np.sqrt(np.mean(np.square(v))))
sizes = [rms(same), rms(diffs), rms(nb)]
print(f"same-day spread {sizes[0]:.1f} dB, day-to-day change {sizes[1]:.1f} dB (mean |diff| {np.abs(diffs).mean():.1f}, "
      f"max {np.abs(diffs).max():.1f}), neighbouring desks {sizes[2]:.1f} dB (RMS)")
fig, ax = plt.subplots(figsize=(5.6, 2.8))
labels = ["Same desk, same day\n(windows around\ntheir fingerprint)", "Same desk, two days\n(room 401,\n18 vs 28 Nov)",
          "Neighbouring desks,\nsame day"]
ax.bar(range(3), sizes, 0.55, color=[SERIES[0], SERIES[1], SERIES[2]])
for k, v in enumerate(sizes):
    ax.text(k, v + 0.1, f"{v:.1f} dB", ha="center", va="bottom", fontsize=9, color=INK)
ax.set_xticks(range(3), labels, fontsize=8)
ax.set(ylabel="RMS difference (dB)", ylim=(0, 9))
ax.grid(axis="y")
save(fig, "eval", "rssi_change.pdf")

# ---------- Evaluation: sigma sweep on the cross-day tests ----------
sweep = pd.DataFrame(json.loads((OUT / "eval" / "sigma_sweep.json").read_text(encoding="utf-8"))["sweep"])
cross = sweep[sweep.kind == "cross day"].groupby("sigma_db")[["top1", "top3", "mean_m", "log_loss"]].mean()
fig, axes = plt.subplots(1, 2, figsize=(9, 2.8))
xl = [f"{s:g}" for s in cross.index]
for ax, col, lab, fm in zip(axes, ["log_loss", "mean_m"], ["Log-loss", "Mean error (m)"], ["{:.1f}", "{:.2f}"]):
    cols = [SERIES[1] if s == SIGMA else SERIES[0] for s in cross.index]
    ax.bar(range(len(xl)), cross[col], 0.65, color=cols)
    for k, v in enumerate(cross[col]):
        ax.text(k, v, fm.format(v), ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(range(len(xl)), xl)
    ax.set(xlabel=r"$\sigma$ (dB)", ylabel=lab)
    ax.grid(axis="y")
axes[1].set_ylim(0, 3)
save(fig, "eval", "sigma_sweep.pdf")
print(cross.round(3).to_string())

# ---------- Evaluation: methods on every split ----------
res = pd.DataFrame(json.loads((OUT / "eval" / "results.json").read_text(encoding="utf-8"))["results"])
methods = list(dict.fromkeys(res.method))
splits = [s for s in dict.fromkeys(res.split) if not s.startswith("same")]
fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for ax, metric, base in zip(axes, ["top1", "top3"], [4, 12]):
    vals = [[res[(res.split == s) & (res.method == m)][metric].iloc[0] for s in splits] for m in methods]
    bars(ax, [SHORT[s] for s in splits], [m.replace("Bayes sigma=8", r"Bayes ($\sigma$ = 8 dB)") for m in methods],
         vals, fontsize=6)
    ax.axhline(base, color=INK, ls=":", lw=1.2, label="Random guess")
    ax.tick_params(axis="x", labelsize=7.5)
    ax.set_title("Top-1" if metric == "top1" else "Top-3", fontsize=10)
axes[0].set_ylabel("Windows (%)")
axes[0].legend(ncol=5, fontsize=8, loc="upper left", bbox_to_anchor=(0, 1.25))
save(fig, "eval", "compare_methods.pdf")

# ---------- Evaluation: rank of the true desk and error bands (cross day) ----------
cross_splits = [s for s in ev.splits(windows) if s[1] == "cross day"]
errs, ranks = {}, {}
for name, kind, train, test in cross_splits:
    b_ = ev.bayes_probs(train, test, SIGMA)
    probs = {"Bayes": b_, "MLP": ev.model_probs(ev.mlp(), train, test), "kNN": ev.model_probs(ev.knn(), train, test)}
    for label, pr in probs.items():
        s = ev.scores(pr, test)
        errs.setdefault(label, []).append(s["errors"])
    truth = np.array([ev.ZONES.index(z) for z in test.zone])
    rank = (b_ > b_[np.arange(len(truth)), truth][:, None]).sum(axis=1) + 1
    ranks[name] = rank
bands = [(1, 1, "1"), (2, 2, "2"), (3, 3, "3"), (4, 5, "4-5"), (6, 10, "6-10"), (11, 25, "11-25")]
vals = [[100 * ((rk >= lo) & (rk <= hi)).mean() for lo, hi, _ in bands] for rk in ranks.values()]
for name, v in zip(ranks, vals):
    print("rank of true desk", name, np.round(v, 1))
fig, ax = plt.subplots(figsize=(6.4, 3.0))
bars(ax, [b[2] for b in bands], ["401: 18 Nov -> 28 Nov", "401: 28 Nov -> 18 Nov"], vals, colors=SERIES[:2])
ax.set(xlabel="Rank of the true desk in the Bayes list", ylabel="Windows (%)", ylim=(0, 35))
ax.legend(fontsize=8)
save(fig, "eval", "rank_true_desk.pdf")

limits = [1, 2, 3, 4]
vals = [[100 * (np.concatenate(e) <= m).mean() for m in limits] for e in errs.values()]
for label, v in zip(errs, vals):
    print("cross-day", label, "within 1/2/3/4 m:", np.round(v, 0))
fig, ax = plt.subplots(figsize=(6.4, 3.0))
bars(ax, [f"$\\leq$ {m} m" for m in limits], list(errs), vals)
ax.set(xlabel="Error of the expected position", ylabel="Windows (%)", ylim=(0, 105))
ax.legend(fontsize=8, loc="upper left")
save(fig, "eval", "error_bands.pdf")

# ---------- Evaluation: drift of one desk measured twice in one session ----------
z = frames[(frames.dataset == "302") & (frames.zone == "Z1")].assign(second=lambda d: (d.t // 1).astype(int))
mean = z.groupby(["run", "second"])[NODES].median().groupby(level=0).mean()
starts = {}
for text in pd.read_csv(ROOT / "database" / "302c4_02_runs.csv")["details_json"]:
    j = json.loads(text)
    starts[j["run_label"]] = pd.to_datetime(j["start_ms"], unit="ms", utc=True).tz_convert("Asia/Ho_Chi_Minh")
fig, ax = plt.subplots(figsize=(6.0, 2.8))
runs = list(mean.index)
vals = [[-mean.loc[run, n] for n in NODES] for run in runs]
bars(ax, NODES, [f"{run}, {starts[run]:%H:%M}" for run in runs], vals, colors=SERIES[:2], fmt="-{:.1f}")
ax.set(ylabel="Mean RSSI (dBm)", ylim=(0, 80))
ax.set_yticks([0, 20, 40, 60, 80], ["0", "-20", "-40", "-60", "-80"])
ax.legend(fontsize=8, loc="upper left")
save(fig, "eval", "drift_302_z1.pdf")
print("302 Z1 run means:", mean.round(1).to_dict("index"))

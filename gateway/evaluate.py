"""Evaluation for chapter 4: Bayes fingerprint against an MLP classifier and kNN.

Run gateway/prepare_data.py first, then:  .venv\\Scripts\\python.exe gateway\\evaluate.py
Every prediction is a probability per desk; the system shows the top 3.

Splits (train -> test):
    same run   first 20 s of the first kept run of each desk -> its last 10 s (upper bound, leakage)
    cross day  401_1 -> 401_2 and 401_2 -> 401_1 (same room, different day)
    leave one  two datasets -> the third (fingerprints of the same desk label are averaged)
Metrics: top-1, top-3, error of the expected position sum(p * xy) to the true desk centre.
Outputs in gateway/output/eval/.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from bayes import GROUNDTRUTH, NODES, desk_positions, fingerprints, probabilities

OUT = Path(__file__).with_name("output")
EVAL = OUT / "eval"
SEED = 42
SIGMAS = [0.5, 1, 1.5, 2, 3, 4, 6, 8, 10]
ALPHAS = [1.0, 0.5, 0.3, 0.2, 0.1]          # 1.0 = no smoothing
ZONES = [f"Z{i}" for i in range(1, 26)]
DESKS = {key: desk_positions(room) for key, room in GROUNDTRUTH["rooms"].items()}


def splits(windows):
    """(name, kind, train windows, test windows)."""
    out = []
    for key in DESKS:
        room = windows[windows.dataset == key]
        first = room.groupby("zone")["run"].transform(
            lambda runs: min(runs, key=lambda r: int(r.split("run")[1])))
        room = room[room.run == first]
        out.append((f"same run {key}", "same run", room[room.window < 2], room[room.window == 2]))
    for a, b in [("401_1", "401_2"), ("401_2", "401_1")]:
        out.append((f"{a} -> {b}", "cross day", windows[windows.dataset == a], windows[windows.dataset == b]))
    for test in DESKS:
        train = [k for k in DESKS if k != test]
        out.append((f"{' + '.join(train)} -> {test}", "leave one",
                    windows[windows.dataset.isin(train)], windows[windows.dataset == test]))
    return out


def bayes_probs(train, test, sigma):
    zones, table = fingerprints(train.zone, train[NODES].to_numpy())
    assert zones == ZONES
    return np.array([probabilities(r, table, sigma) for r in test[NODES].to_numpy()])


def model_probs(model, train, test):
    model.fit(train[NODES].to_numpy(), train.zone)
    probs = pd.DataFrame(model.predict_proba(test[NODES].to_numpy()), columns=model.classes_)
    return probs.reindex(columns=ZONES, fill_value=0).to_numpy()


def mlp():
    return make_pipeline(StandardScaler(), MLPClassifier((32,), max_iter=5000, random_state=SEED))


def knn():
    return make_pipeline(StandardScaler(), KNeighborsClassifier(5, weights="distance"))


def scores(probs, test):
    """Metrics of a probability matrix (test rows x 25 desks); positions use the test room."""
    truth = np.array([ZONES.index(z) for z in test.zone])
    order = np.argsort(-probs, axis=1)
    xy = np.array([[DESKS[d][z] for z in ZONES] for d in test.dataset])      # rows x desks x 2
    estimate = (probs[:, :, None] * xy).sum(axis=1)
    error = np.hypot(*(estimate - test[["x_m", "y_m"]].to_numpy()).T)
    random_error = np.hypot(*(xy - test[["x_m", "y_m"]].to_numpy()[:, None, :]).transpose(2, 0, 1)).mean()
    return {"n": len(test), "top1": 100 * (order[:, 0] == truth).mean(),
            "top3": 100 * (order[:, :3] == truth[:, None]).any(axis=1).mean(),
            "mean_m": error.mean(), "median_m": np.median(error), "p90_m": np.percentile(error, 90),
            "log_loss": -np.log(np.clip(probs[np.arange(len(truth)), truth], 1e-12, None)).mean(),
            "random_mean_m": random_error, "errors": error, "predicted": order[:, 0], "truth": truth}


def seconds(frames, dataset):
    """Median of each node in each second: what the gateway receives once per epoch."""
    f = frames[frames.dataset == dataset].assign(second=lambda d: (d.t // 1).astype(int))
    return f.groupby(["dataset", "run", "zone", "x_m", "y_m", "second"])[NODES].median().reset_index()


def smoothing(frames, windows, sigma):
    """Top-1/top-3 per second on cross-day tests with p = a * p_new + (1 - a) * p_previous."""
    rows = []
    for a, b in [("401_1", "401_2"), ("401_2", "401_1")]:
        train = windows[windows.dataset == a]
        test = seconds(frames, b)
        test = test[test[NODES].notna().sum(axis=1) >= 3].reset_index(drop=True)
        raw = bayes_probs(train, test, sigma)
        for alpha in ALPHAS:
            smooth = raw.copy()
            for i in range(1, len(test)):
                if test.run[i] == test.run[i - 1]:
                    smooth[i] = alpha * raw[i] + (1 - alpha) * smooth[i - 1]
            s = scores(smooth, test)
            rows.append({"split": f"{a} -> {b}", "alpha": alpha, "n_seconds": s["n"],
                         "top1": round(s["top1"], 1), "top3": round(s["top3"], 1), "mean_m": round(s["mean_m"], 2)})
    return rows


def latex(table):
    lines = [r"\begin{tabular}{llrrrrrr}", r"\hline",
             r"Split & Method & $n$ & Top-1 (\%) & Top-3 (\%) & Mean (m) & Median (m) & P90 (m) \\", r"\hline"]
    for r in table:
        lines.append(f"{r['split']} & {r['method']} & {r['n']} & {r['top1']:.1f} & {r['top3']:.1f} & "
                     f"{r['mean_m']:.2f} & {r['median_m']:.2f} & {r['p90_m']:.2f} \\\\".replace("->", r"$\rightarrow$"))
    lines += [r"\hline", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def main():
    EVAL.mkdir(parents=True, exist_ok=True)
    windows = pd.DataFrame(json.loads((OUT / "windows.json").read_text(encoding="utf-8")))
    frames = pd.DataFrame(json.loads((OUT / "frames.json").read_text(encoding="utf-8")))
    all_splits = splits(windows)

    sweep = []
    for name, kind, train, test in all_splits:
        for sigma in SIGMAS:
            s = scores(bayes_probs(train, test, sigma), test)
            sweep.append({"split": name, "kind": kind, "sigma_db": sigma, "top1": round(s["top1"], 1),
                          "top3": round(s["top3"], 1), "mean_m": round(s["mean_m"], 2),
                          "log_loss": round(s["log_loss"], 3)})
    sweep_df = pd.DataFrame(sweep)
    best = {}
    for name, g in sweep_df.groupby("split", sort=False):
        top = g.sort_values(["top1", "top3"], ascending=False).iloc[0]
        best[name] = {"kind": g.kind.iloc[0], "best_sigma_top1": top.sigma_db,
                      "best_sigma_log_loss": g.loc[g.log_loss.idxmin(), "sigma_db"]}
    # With all four nodes the desk ranking depends only on D2, so top-1/top-3 do not change
    # with sigma; sigma sets how trustworthy the shown % are, chosen by cross-day log-loss.
    cross = sweep_df[sweep_df.kind == "cross day"].groupby("sigma_db")[["top1", "top3", "mean_m", "log_loss"]].mean()
    sigma = cross.log_loss.idxmin()
    (EVAL / "sigma_sweep.json").write_text(json.dumps(
        {"sweep": sweep, "best_per_split": best, "cross_day_mean": cross.round(3).reset_index().to_dict("records"),
         "chosen_sigma_db": sigma}, indent=1), encoding="utf-8")

    table, kept = [], {}
    for name, kind, train, test in all_splits:
        b = bayes_probs(train, test, sigma)
        m = model_probs(mlp(), train, test)
        methods = {f"Bayes sigma={sigma:g}": b, "MLP": m, "kNN k=5": model_probs(knn(), train, test),
                   "Bayes + MLP": (b + m) / 2}
        for method, probs in methods.items():
            s = scores(probs, test)
            kept[(kind, method, name)] = s
            table.append({"split": name, "kind": kind, "method": method, "n": s["n"],
                          **{k: round(float(s[k]), 2) for k in ["top1", "top3", "mean_m", "median_m", "p90_m", "log_loss"]},
                          "random_top1": 4.0, "random_top3": 12.0, "random_mean_m": round(float(s["random_mean_m"]), 2)})
    smooth = smoothing(frames, windows, sigma)
    (EVAL / "results.json").write_text(json.dumps({"sigma_db": sigma, "results": table, "smoothing": smooth},
                                                  indent=1), encoding="utf-8")
    (EVAL / "results.tex").write_text(latex(table), encoding="utf-8")

    # Figures on the cross-day tests, both directions together.
    methods = list(dict.fromkeys(r["method"] for r in table))
    fig, ax = plt.subplots(figsize=(6, 4))
    for method in methods:
        e = np.sort(np.concatenate([s["errors"] for (k, m, _), s in kept.items() if k == "cross day" and m == method]))
        ax.plot(e, np.arange(1, len(e) + 1) / len(e), label=method)
    ax.set(xlabel="Error (m)", ylabel="CDF", title="Cross-day error, 401_1 <-> 401_2")
    ax.grid(alpha=.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(EVAL / "cdf_cross_day.png", dpi=150)
    for method in methods[:2]:
        cm = np.zeros((25, 25), int)
        for (k, m, _), s in kept.items():
            if k == "cross day" and m == method:
                np.add.at(cm, (s["truth"], s["predicted"]), 1)
        fig, ax = plt.subplots(figsize=(7, 6))
        im = ax.imshow(cm, cmap="Blues")
        ax.set(xticks=range(25), yticks=range(25), xticklabels=ZONES, yticklabels=ZONES,
               xlabel="Predicted desk", ylabel="True desk", title=f"Cross-day confusion, {method}")
        ax.tick_params(axis="x", labelrotation=90, labelsize=7)
        ax.tick_params(axis="y", labelsize=7)
        fig.colorbar(im)
        fig.tight_layout()
        fig.savefig(EVAL / f"confusion_{method.split()[0].lower()}.png", dpi=150)

    print(f"sigma chosen by lowest cross-day log-loss: {sigma} dB")
    print(pd.DataFrame(table)[["split", "method", "n", "top1", "top3", "mean_m", "median_m", "p90_m", "random_mean_m"]]
          .to_string(index=False))
    print(cross.to_string())
    print(pd.DataFrame(smooth).to_string(index=False))
    print(f"Written to {EVAL}")


if __name__ == "__main__":
    main()

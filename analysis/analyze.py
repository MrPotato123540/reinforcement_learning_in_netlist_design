# SPDX-License-Identifier: MIT
"""Turn the raw JSONL results of E1-E4 into paper-ready tables (Markdown + LaTeX) and figures.

Statistics follow Agarwal et al. (NeurIPS 2021): the interquartile mean (IQM) over all
(seed, circuit) runs with 95% stratified-bootstrap confidence intervals (``rliable``). Paired
comparisons use the Wilcoxon signed-rank test over the same (seed, circuit) pairs.

The main score is the improvement over ABC's resyn2 in percent:
    improvement = 100 * (A_resyn2 - A_method) / A_resyn2      (higher is better)

Usage:  python analysis/analyze.py --results results --out results/report
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402

LABEL = {"dqn": "DQN", "double_dqn": "Double DQN", "dueling_ddqn": "Dueling DDQN", "ddql": "DDQL",
         "ppo": "PPO", "random_search": "Rastgele arama", "mcts": "MCTS (UCT)", "greedy": "Açgözlü", "resyn2": "resyn2",
         "full": "full (bu çalışma)", "time": "time (sabit dizi)", "random": "random (gürültü)",
         "drills": "drills (DRiLLS)", "full_reg": "full + düzenlileştirme"}
METHOD_ORDER = ["dqn", "double_dqn", "dueling_ddqn", "ddql", "ppo", "random_search", "mcts", "greedy", "resyn2"]
MODE_ORDER = ["full", "full_reg", "time", "random", "drills"]
SET_LABEL = {"epfl_train": "EPFL eğitim", "epfl_holdout": "EPFL ayrılmış", "blogic": "BLogic MCU"}


# ------------------------------------------------------------------------------------- helpers
def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def improvement(a: float, ref: float) -> float:
    return 100.0 * (ref - a) / ref


def iqm(x: np.ndarray) -> float:
    x = np.sort(np.asarray(x, dtype=float).ravel())
    n = len(x)
    lo, hi = int(math.floor(0.25 * n)), int(math.ceil(0.75 * n))
    return float(x[lo:hi].mean()) if hi > lo else float(x.mean())


def interval_estimates(score_dict: dict[str, np.ndarray], reps: int = 2000):
    """IQM and mean with 95% stratified bootstrap CIs; uses rliable when available."""
    try:
        from rliable import library as rly
        from rliable import metrics
        agg = lambda s: np.array([metrics.aggregate_iqm(s), metrics.aggregate_mean(s)])  # noqa: E731
        pts, cis = rly.get_interval_estimates(score_dict, agg, reps=reps)
        return {k: {"iqm": float(pts[k][0]), "iqm_lo": float(cis[k][0, 0]), "iqm_hi": float(cis[k][1, 0]),
                    "mean": float(pts[k][1]), "mean_lo": float(cis[k][0, 1]),
                    "mean_hi": float(cis[k][1, 1])} for k in score_dict}
    except Exception:  # noqa: BLE001 - rliable missing or its `arch` dependency broken (pandas>=3)
        return _stratified_bootstrap(score_dict, reps)


def _stratified_bootstrap(score_dict: dict[str, np.ndarray], reps: int) -> dict:
    """Same estimator as rliable: runs are resampled with replacement *within* each task (column)."""
    rng = np.random.default_rng(0)
    out = {}
    for k, s in score_dict.items():
        s = np.atleast_2d(s)
        n, m = s.shape
        b_iqm, b_mean = np.empty(reps), np.empty(reps)
        for i in range(reps):
            idx = rng.integers(0, n, size=(n, m))
            bs = np.take_along_axis(s, idx, axis=0)
            b_iqm[i], b_mean[i] = iqm(bs), bs.mean()
        out[k] = {"iqm": iqm(s), "iqm_lo": float(np.percentile(b_iqm, 2.5)),
                  "iqm_hi": float(np.percentile(b_iqm, 97.5)), "mean": float(s.mean()),
                  "mean_lo": float(np.percentile(b_mean, 2.5)), "mean_hi": float(np.percentile(b_mean, 97.5))}
    return out


def paired_wilcoxon(a: list[float], b: list[float]) -> float:
    d = np.asarray(a) - np.asarray(b)
    if np.allclose(d, 0):
        return 1.0
    return float(wilcoxon(a, b, zero_method="zsplit").pvalue)


def write_table(path: Path, header: list[str], rows: list[list], caption: str, label: str) -> str:
    md = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    tex = ["\\begin{table}[t]", "\\centering", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
           "\\resizebox{\\columnwidth}{!}{%", "\\begin{tabular}{l" + "r" * (len(header) - 1) + "}",
           "\\hline", " & ".join(header) + " \\\\", "\\hline"]
    tex += [" & ".join(str(c).replace("%", "\\%").replace("_", "\\_") for c in r) + " \\\\" for r in rows]
    tex += ["\\hline", "\\end{tabular}}", "\\end{table}"]
    path.with_suffix(".md").write_text("\n".join(md) + "\n")
    path.with_suffix(".tex").write_text("\n".join(tex) + "\n")
    return f"**{caption}**\n\n" + "\n".join(md) + "\n"


def fmt_ci(e: dict, key: str = "iqm") -> str:
    return f"{e[key]:.2f} [{e[key + '_lo']:.2f}, {e[key + '_hi']:.2f}]"


# ------------------------------------------------------------------------------------------ E1
def analyze_e1(recs: list[dict], out: Path) -> str:
    if not recs:
        return ""
    rows, summary = [], []
    recs = sorted(recs, key=lambda r: (r["set"], r["init_and"]))
    for r in recs:
        p = np.asarray(r["perm_and"])
        spread = 100 * (p.max() - p.min()) / p.min()
        better = 100 * np.mean(p < r["base_and"])
        rows.append([r["circuit_name"], SET_LABEL.get(r["set"], r["set"]), r["init_and"], r["base_and"],
                     int(p.min()), int(np.median(p)), int(p.max()), f"{spread:.1f}%", f"{better:.0f}%"])
        summary.append({"circuit": r["circuit_name"], "set": r["set"], "spread_pct": spread,
                        "best_vs_resyn2_pct": improvement(p.min(), r["base_and"]),
                        "frac_better_than_resyn2_order": better / 100})
    text = write_table(out / "e1_permutation",
                       ["Devre", "Küme", "Başlangıç", "resyn2", "Min", "Medyan", "Maks", "Fark", "resyn2'den iyi"],
                       rows, f"E1: resyn2'nin 10 komutunun {recs[0]['n_perm']} rastgele permütasyonu "
                       "(AND düğüm sayısı)", "tab:e1")
    # figure: permutation results normalised by the resyn2 order
    fig, ax = plt.subplots(figsize=(6.5, 0.32 * len(recs) + 1.2))
    data = [np.asarray(r["perm_and"]) / r["base_and"] for r in recs]
    ax.boxplot(data, orientation="horizontal", widths=0.6, showfliers=True, flierprops={"markersize": 2})
    ax.axvline(1.0, color="k", lw=0.8, ls="--")
    ax.set_yticks(range(1, len(recs) + 1), [r["circuit_name"] for r in recs], fontsize=7)
    ax.set_xlabel("AND düğümü / resyn2 sırasının sonucu  (aynı 10 komut, farklı sıra)")
    ax.set_title("E1: Komut sırası sonucu değiştiriyor mu?", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "e1_permutation.png", dpi=200)
    plt.close(fig)
    sp = np.array([s["spread_pct"] for s in summary])
    text += (f"\nPermütasyon farkı: medyan %{np.median(sp):.1f}, en büyük %{sp.max():.1f} "
             f"({summary[int(sp.argmax())]['circuit']}). "
             f"{int((sp >= 5).sum())}/{len(sp)} devrede fark ≥ %5.\n")
    (out / "e1_summary.json").write_text(json.dumps(summary, indent=2))
    return text


# ------------------------------------------------------------------------------------------ E3
def analyze_e3(recs: list[dict], out: Path) -> str:
    if not recs:
        return ""
    circuits = sorted({r["circuit_name"] for r in recs}, key=lambda c: next(
        r["init_and"] for r in recs if r["circuit_name"] == c))
    methods = [m for m in METHOD_ORDER if any(r["method"] == m for r in recs)]
    seeds = sorted({r["seed"] for r in recs if r["method"] not in ("resyn2", "greedy")})
    by = {(r["circuit_name"], r["method"], r["seed"]): r for r in recs}

    def score_matrix(method: str, field: str) -> np.ndarray | None:
        mat = np.full((len(seeds), len(circuits)), np.nan)
        for j, c in enumerate(circuits):
            for i, s in enumerate(seeds):
                r = by.get((c, method, s)) or by.get((c, method, 0))
                if r is None or r.get(field) is None:
                    return None
                mat[i, j] = improvement(r[field], r["resyn2_and"])
        return mat

    text = ""
    search = {m: score_matrix(m, "best_and") for m in methods}
    search = {m: s for m, s in search.items() if s is not None}
    est = interval_estimates(search)
    rows = [[LABEL[m], fmt_ci(est[m]), f"{est[m]['mean']:.2f}"] for m in methods if m in est]
    text += write_table(out / "e3_search", ["Yöntem", "IQM iyileşme % [%95 GA]", "Ortalama %"], rows,
                        f"E3: Devre başına arama, eşit bütçe ({recs[0]['episodes']} reçete değerlendirmesi), "
                        f"resyn2'ye göre iyileşme ({len(circuits)} BLogic devresi x {len(seeds)} tohum)",
                        "tab:e3_search")
    policy = {m: score_matrix(m, "policy_and") for m in methods if m not in ("random_search",)}
    policy = {m: s for m, s in policy.items() if s is not None}
    if policy:
        est_p = interval_estimates(policy)
        rows = [[LABEL[m], fmt_ci(est_p[m]), f"{est_p[m]['mean']:.2f}"] for m in methods if m in est_p]
        text += "\n" + write_table(out / "e3_policy", ["Yöntem", "IQM iyileşme % [%95 GA]", "Ortalama %"], rows,
                                   "E3: Eğitim sonundaki açgözlü politikanın tek seferlik sonucu",
                                   "tab:e3_policy")
    # per-circuit table (mean over seeds of the best found)
    header = ["Devre", "Başlangıç", "resyn2"] + [LABEL[m] for m in methods if m != "resyn2"]
    rows = []
    for c in circuits:
        r2 = by[(c, "resyn2", 0)]["best_and"] if (c, "resyn2", 0) in by else "-"
        row = [c, next(r["init_and"] for r in recs if r["circuit_name"] == c), r2]
        for m in methods:
            if m == "resyn2":
                continue
            vals = [by[(c, m, s)]["best_and"] for s in (seeds if m != "greedy" else [0]) if (c, m, s) in by]
            row.append(f"{np.mean(vals):.0f}" if vals else "-")
        rows.append(row)
    text += "\n" + write_table(out / "e3_per_circuit", header, rows,
                               "E3: Devre başına bulunan en iyi AND sayısı (tohum ortalaması)", "tab:e3_circ")
    # paired tests vs random search
    lines = ["\nWilcoxon (eşleştirilmiş, tohum x devre) - yöntem vs. rastgele arama, en iyi bulunan:"]
    if "random_search" in search:
        for m in methods:
            if m in search and m not in ("random_search", "resyn2", "greedy"):
                a, b = search[m].ravel(), search["random_search"].ravel()
                lines.append(f"  - {LABEL[m]}: ortalama fark {np.mean(a - b):+.2f} puan, p = {paired_wilcoxon(a, b):.3g}")
    if "mcts" in search:
        lines.append("Wilcoxon - yöntem vs. MCTS (UCT), en iyi bulunan:")
        for m in methods:
            if m in search and m not in ("mcts", "resyn2", "greedy"):
                a, b = search[m].ravel(), search["mcts"].ravel()
                lines.append(f"  - {LABEL[m]}: ortalama fark {np.mean(a - b):+.2f} puan, p = {paired_wilcoxon(a, b):.3g}")
    text += "\n".join(lines) + "\n"
    # learning curves: best-so-far / resyn2, averaged over circuits and seeds
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    for m in methods:
        curves = [np.asarray(r["curve"]) / r["resyn2_and"] for r in recs
                  if r["method"] == m and r.get("curve")]
        if curves:
            n = min(len(c) for c in curves)
            ax.plot(np.arange(1, n + 1), np.mean([c[:n] for c in curves], axis=0), label=LABEL[m],
                    lw=1.8 if m not in ("random_search", "mcts") else 2.4,
                    ls="-" if m not in ("random_search", "mcts") else ("--" if m == "random_search" else "-."))
    ax.axhline(1.0, color="k", lw=0.8, ls=":", label="resyn2")
    ax.set_xlabel("Reçete değerlendirmesi (bölüm)")
    ax.set_ylabel("En iyi AND / resyn2")
    ax.set_title("E3: Arama verimliliği (BLogic, ortalama)", fontsize=10)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(out / "e3_curves.png", dpi=200)
    plt.close(fig)
    _bar_plot(est, [m for m in methods if m in est], out / "e3_search.png",
              "E3: resyn2'ye göre iyileşme (IQM, %95 GA)")
    (out / "e3_summary.json").write_text(json.dumps(est, indent=2))
    return text


# --------------------------------------------------------------------------------------- E2/E4
def analyze_e2e4(recs: list[dict], out: Path) -> str:
    if not recs:
        return ""
    # a regularised re-run of a mode (variant != base) is analysed as its own mode, e.g. "full_reg"
    recs = [dict(r, state_mode=f"{r['state_mode']}_{r['variant']}")
            if r.get("variant", "base") != "base" else r for r in recs]
    text = ""
    agents = [a for a in METHOD_ORDER if any(r["agent"] == a for r in recs)]
    summary = {}
    for agent in agents:
        rs = [r for r in recs if r["agent"] == agent]
        modes = [m for m in MODE_ORDER if any(r["state_mode"] == m for r in rs)]
        for group in ["epfl_train", "epfl_holdout", "blogic"]:
            circuits = sorted({r["circuit_name"] for r in rs if r["set"] == group})
            if not circuits:
                continue
            by = {(r["state_mode"], r["seed"], r["circuit_name"]): r for r in rs}
            # Keep only seeds that are complete for every mode, so all comparisons stay paired
            # (a job can be missing, e.g. after repeated native crashes in ABC).
            seeds = [s for s in sorted({r["seed"] for r in rs})
                     if all((m, s, c) in by for m in modes for c in circuits)]
            dropped = sorted({r["seed"] for r in rs} - set(seeds))
            if dropped:
                text += (f"> Not ({agent}/{group}): {dropped} tohum(lar)ı bazı durum temsillerinde "
                         "eksik olduğu için bu grupta karşılaştırma dışı bırakıldı.\n\n")
            if not seeds:
                continue
            scores = {}
            for m in modes:
                mat = np.array([[improvement(by[(m, s, c)]["policy_and"], by[(m, s, c)]["resyn2_and"])
                                 for c in circuits] for s in seeds])
                scores[m] = mat
            est = interval_estimates(scores)
            summary[f"{agent}/{group}"] = est
            rows = []
            for m in modes:
                recipes = [tuple(by[(m, s, c)]["policy_recipe"]) for s in seeds for c in circuits]
                distinct = np.mean([len({tuple(by[(m, s, c)]["policy_recipe"]) for c in circuits})
                                    for s in seeds])
                rows.append([LABEL[m], fmt_ci(est[m]), f"{est[m]['mean']:.2f}",
                             f"{distinct:.1f}/{len(circuits)}"])
                del recipes
            text += write_table(out / f"e2e4_{agent}_{group}",
                                ["Durum temsili", "IQM iyileşme % [%95 GA]", "Ortalama %", "Farklı reçete"],
                                rows, f"E2/E4 ({LABEL.get(agent, agent)}): tek politika, "
                                f"{SET_LABEL[group]} ({len(circuits)} devre x {len(seeds)} tohum), "
                                "resyn2'ye göre iyileşme", f"tab:e2e4_{group}") + "\n"
            if "full" in scores:
                lines = []
                for m in modes:
                    if m != "full":
                        a, b = scores["full"].ravel(), scores[m].ravel()
                        lines.append(f"  - full vs {m}: ortalama fark {np.mean(a - b):+.2f} puan, "
                                     f"p = {paired_wilcoxon(a, b):.3g}")
                if "full_reg" in scores and "time" in scores:
                    a, b = scores["full_reg"].ravel(), scores["time"].ravel()
                    lines.append(f"  - full_reg vs time: ortalama fark {np.mean(a - b):+.2f} puan, "
                                 f"p = {paired_wilcoxon(a, b):.3g}")
                text += "Wilcoxon (eşleştirilmiş):\n" + "\n".join(lines) + "\n\n"
        # figure: one panel per evaluation group
        groups = [g for g in ["epfl_train", "epfl_holdout", "blogic"] if f"{agent}/{g}" in summary]
        fig, axes = plt.subplots(1, len(groups), figsize=(3.2 * len(groups), 3.2), sharey=True)
        axes = np.atleast_1d(axes)
        for ax, g in zip(axes, groups):
            est = summary[f"{agent}/{g}"]
            ms = [m for m in MODE_ORDER if m in est]
            y = [est[m]["iqm"] for m in ms]
            err = [[est[m]["iqm"] - est[m]["iqm_lo"] for m in ms], [est[m]["iqm_hi"] - est[m]["iqm"] for m in ms]]
            ax.bar(range(len(ms)), y, yerr=err, capsize=3,
                   color=[{"full": "C0", "full_reg": "C9", "time": "C1", "random": "C7", "drills": "C2"}[m] for m in ms])
            ax.set_xticks(range(len(ms)), [m for m in ms], rotation=30, fontsize=8)
            ax.axhline(0, color="k", lw=0.8)
            ax.set_title(SET_LABEL[g], fontsize=9)
        axes[0].set_ylabel("resyn2'ye göre iyileşme % (IQM)")
        fig.suptitle(f"E2/E4: Durum temsilinin etkisi ({LABEL.get(agent, agent)})", fontsize=10)
        fig.tight_layout()
        fig.savefig(out / f"e2e4_{agent}.png", dpi=200)
        plt.close(fig)
    (out / "e2e4_summary.json").write_text(json.dumps(summary, indent=2))
    if len(agents) > 1:   # one compact table per circuit group: agents x state representations
        for g in ["epfl_train", "epfl_holdout", "blogic"]:
            keys = [a for a in agents if f"{a}/{g}" in summary]
            if not keys:
                continue
            modes = [m for m in MODE_ORDER if any(m in summary[f"{a}/{g}"] for a in keys)]
            rows = [[LABEL.get(a, a)] + [f"{summary[f'{a}/{g}'][m]['iqm']:.2f}" if m in summary[f"{a}/{g}"]
                                         else "-" for m in modes] for a in keys]
            text += write_table(out / f"e2e4_agents_{g}", ["Ajan"] + [LABEL[m] for m in modes], rows,
                                f"E2/E4 özet: {SET_LABEL[g]}, IQM iyileşme % (ajan x durum temsili)",
                                f"tab:e2e4_agents_{g}") + "\n"
    return text


def _bar_plot(est: dict, keys: list[str], path: Path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    y = [est[k]["iqm"] for k in keys]
    err = [[est[k]["iqm"] - est[k]["iqm_lo"] for k in keys], [est[k]["iqm_hi"] - est[k]["iqm"] for k in keys]]
    ax.bar(range(len(keys)), y, yerr=err, capsize=3,
           color=["C7" if k in ("random_search", "greedy", "resyn2") else ("C1" if k == "mcts" else "C0") for k in keys])
    ax.set_xticks(range(len(keys)), [LABEL[k] for k in keys], rotation=30, fontsize=8)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_ylabel("İyileşme % (IQM)")
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------------------------------- E5
def analyze_e5(recs: list[dict], out: Path) -> str:
    """Open-loop gap: per-circuit optimum vs. best common recipe (and its leave-one-out transfer)."""
    ref = recs[0]["reference"]
    circuits = sorted(ref, key=lambda c: ref[c]["init_and"])
    imp = lambda a, c: improvement(a, ref[c]["resyn2_and"])  # noqa: E731
    pc = {c: [imp(r["results"][c]["and"], c) for r in recs if r["kind"] == "pc" and r["circuit_name"] == c]
          for c in circuits}
    commons = [r for r in recs if r["kind"] == "common"]
    have = {(r["circuit_name"], r["seed"]) for r in recs if r["kind"] == "pc"}
    seeds_c = sorted({r["seed"] for r in commons})
    if not commons or any((c, s) not in have for c in circuits for s in seeds_c):
        return "E5 henüz tamamlanmadı (eksik iş var).\n"
    cm = {c: [imp(r["results"][c]["and"], c) for r in commons] for c in circuits}
    loo = {c: [imp(r["results"][c]["and"], c) for r in recs if r["kind"] == "loo" and r["circuit_name"] == c]
           for c in circuits}
    rows, gaps, gen = [], [], []
    for c in circuits:
        p, q, l = np.mean(pc[c]), np.mean(cm[c]), (np.mean(loo[c]) if loo[c] else float("nan"))
        rows.append([c, ref[c]["init_and"], ref[c]["resyn2_and"], f"{p:.2f}", f"{q:.2f}", f"{l:.2f}",
                     f"{p - q:.2f}"])
        gaps.append(p - q)
        if loo[c]:
            gen.append(q - l)
    seeds = sorted({r["seed"] for r in commons})
    # gap per seed (pc seed s vs common seed s), circuits as tasks -> bootstrap CI over circuits
    mat = np.array([[next(imp(r["results"][c]["and"], c) for r in recs if r["kind"] == "pc"
                          and r["circuit_name"] == c and r["seed"] == s)
                     - next(imp(r["results"][c]["and"], c) for r in commons if r["seed"] == s)
                     for c in circuits] for s in seeds])
    est = interval_estimates({"gap": mat})["gap"]
    rows.append(["Ortalama", "", "", f"{np.mean([np.mean(pc[c]) for c in circuits]):.2f}",
                 f"{np.mean([np.mean(cm[c]) for c in circuits]):.2f}",
                 f"{np.nanmean([np.mean(loo[c]) if loo[c] else np.nan for c in circuits]):.2f}",
                 f"{np.mean(gaps):.2f}"])
    text = write_table(out / "e5_openloop", ["Devre", "Başlangıç", "resyn2", "Devreye özel en iyi %",
                                             "Ortak dizi %", "Ortak dizi (LOO) %", "Açık döngü farkı"],
                       rows, f"E5: Açık döngü farkı - duruma bakan bir politikanın sabit bir diziye karşı "
                             f"kazanabileceğinin üst sınır tahmini ({len(circuits)} devre x {len(seeds)} tohum)",
                       "tab:e5")
    best_common = max(commons, key=lambda r: np.mean([imp(r["results"][c]["and"], c) for c in circuits]))
    ACTION_ABBR = ("b", "rw", "rwz", "rf", "rfz", "rs", "rsz")
    text += (f"\nAçık döngü farkı (IQM, devre x tohum): {fmt_ci(est)} puan; ortalama {est['mean']:.2f}.\n"
             f"Ortak dizinin görmediği devreye aktarım kaybı (ortak - LOO): ortalama "
             f"{np.mean(gen):.2f} puan.\n"
             f"En iyi ortak dizi: {' '.join(ACTION_ABBR[a] for a in best_common['recipe'])}\n")
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    x = np.arange(len(circuits))
    for k, (vals, lab) in enumerate([(pc, "Devreye özel en iyi"), (cm, "Ortak dizi"), (loo, "Ortak dizi (LOO)")]):
        ax.bar(x + (k - 1) * 0.27, [np.mean(vals[c]) if vals[c] else 0 for c in circuits], 0.27, label=lab)
    ax.set_xticks(x, [c.replace("blogic_", "").replace("cv32e40p_", "") for c in circuits], rotation=30, fontsize=8)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_ylabel("resyn2'ye göre iyileşme %")
    ax.set_title("E5: Devreye özel en iyi dizi ve tek ortak dizi", fontsize=10)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "e5_openloop.png", dpi=200)
    plt.close(fig)
    return text



def analyze_e6(recs: list[dict], out: Path, e3: list[dict]) -> str:
    """Budget curve: random search / MCTS with larger budgets vs. the RL agents at the E3 budget."""
    if not recs or not e3:
        return "E6 için E3 sonuçları da gerekli; henüz yok.\n"
    rl = [m for m in METHOD_ORDER if m not in ("random_search", "mcts", "greedy", "resyn2")]
    e3_budget = max(r["episodes"] for r in e3 if r["method"] in rl)
    rows_src = {}                                       # (label, method, budget) -> {(c, s): score}
    for r in e3:
        if r["method"] in ("resyn2", "greedy"):
            continue
        rows_src.setdefault((r["method"], r["episodes"]), {})[(r["circuit_name"], r["seed"])] = \
            improvement(r["best_and"], r["resyn2_and"])
    for r in recs:
        rows_src.setdefault((r["method"], r["episodes"]), {})[(r["circuit_name"], r["seed"])] = \
            improvement(r["best_and"], r["resyn2_and"])
    common = set.intersection(*[set(v) for v in rows_src.values()])
    if not common:
        return "E6: E3 ile ortak devre/tohum yok.\n"
    cells = sorted(common)
    circuits = sorted({c for c, _ in cells})
    seeds = sorted({s for _, s in cells})
    order = sorted(rows_src, key=lambda k: (k[0] not in rl, METHOD_ORDER.index(k[0]), k[1]))
    scores = {f"{k[0]}@{k[1]}": np.array([[rows_src[k][(c, s)] for c in circuits] for s in seeds])
              for k in order}
    est = interval_estimates(scores)
    rows = [[LABEL[m], b, fmt_ci(est[f"{m}@{b}"]), f"{est[f'{m}@{b}']['mean']:.2f}"] for m, b in order]
    text = write_table(out / "e6_budget", ["Yöntem", "Bütçe", "IQM iyileşme % [%95 GA]", "Ortalama %"], rows,
                       f"E6: Bütçe eğrisi - RL ajanları {e3_budget} değerlendirmeyle, rastgele arama ve MCTS "
                       f"daha büyük bütçelerle ({len(circuits)} BLogic devresi x {len(seeds)} tohum)",
                       "tab:e6_budget") + "\n"
    best_rl = max((k for k in order if k[0] in rl and k[1] == e3_budget), key=lambda k: est[f"{k[0]}@{k[1]}"]["iqm"])
    a = scores[f"{best_rl[0]}@{best_rl[1]}"].ravel()
    lines = [f"  - {LABEL[best_rl[0]]} @{best_rl[1]} vs {LABEL[m]} @{b}: ortalama fark "
             f"{np.mean(a - scores[f'{m}@{b}'].ravel()):+.2f} puan, p = {paired_wilcoxon(a, scores[f'{m}@{b}'].ravel()):.3g}"
             for m, b in order if m in ("random_search", "mcts")]
    text += f"Wilcoxon (eşleştirilmiş) - en iyi RL ajanı ({LABEL[best_rl[0]]}, {e3_budget} değerlendirme) vs. arama yöntemleri:\n"
    return text + "\n".join(lines) + "\n"

# ---------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=Path("results"))
    ap.add_argument("--out", type=Path, default=Path("results/report"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    parts = ["# LSRL deney özeti\n",
             "Skor: resyn2'ye göre AND düğümü iyileşmesi (%) = 100·(A_resyn2 − A)/A_resyn2, yüksek daha iyi. "
             "IQM ve %95 güven aralıkları (GA): Agarwal ve ark. (2021), tabakalı bootstrap.\n"]
    for name, fn, path in [("E1 — Permütasyon testi", analyze_e1, "e1/perm.jsonl"),
                           ("E2/E4 — Devreler arası politika ve durum ablasyonu", analyze_e2e4, "e2e4/eval.jsonl"),
                           ("E3 — Devre başına arama", analyze_e3, "e3/runs.jsonl"),
                           ("E5 — Açık döngü farkı", analyze_e5, "e5/runs.jsonl")]:
        recs = read_jsonl(args.results / path)
        if recs:
            parts.append(f"\n## {name}\n\n" + fn(recs, args.out))
    e6 = read_jsonl(args.results / "e6/runs.jsonl")
    if e6:
        parts.append("\n## E6 — Arama yöntemleri için bütçe eğrisi\n\n"
                     + analyze_e6(e6, args.out, read_jsonl(args.results / "e3/runs.jsonl")))
    (args.out / "summary.md").write_text("\n".join(parts))
    print((args.out / "summary.md").read_text())


if __name__ == "__main__":
    main()

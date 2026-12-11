"""Consolidated V11 Research CLI (A-H grouped CV ablation + synthetic acquisition benchmark).

Usage:
    python -m scripts.research_v11_cli ablation <cohort.csv> <config.json> <results.json>
    python -m scripts.research_v11_cli simulate [--seed 42] [--replicates 20]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import numpy as np
import pandas as pd

from src.research_dynamics import (
    Controller,
    comparative_ablation,
    fit_recovery,
    lagged_correlation,
    recovery_models,
)


def run_ablation(csv_path: str, config_path: str, output_path: str) -> dict:
    """Run prespecified A-H grouped CV comparisons on lawful precomputed participant features."""
    with open(csv_path, "rb") as fh:
        raw = fh.read()
    with open(config_path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    d = pd.read_csv(csv_path)
    if not cfg.get("dataset_provenance") or not cfg.get("hypothesis"):
        raise ValueError("Dataset provenance and hypothesis required")
    groups = cfg["feature_groups"]
    features = [f for names in groups.values() for f in names]
    outcome = cfg["outcome"]
    pid = cfg["participant_id"]
    if outcome in features or pid in features or len(set(features)) != len(features) or d[pid].isna().any():
        raise ValueError("Invalid feature or participant selection")
    mapping = {k: [features.index(f) for f in v] for k, v in groups.items()}
    result = comparative_ablation(
        d[features].to_numpy(float),
        d[outcome].to_numpy(),
        d[pid].astype(str).to_numpy(),
        mapping,
        outer=cfg.get("outer", 5),
        inner=cfg.get("inner", 3),
        seed=cfg.get("seed", 42),
    )
    result["dataset_sha256"] = hashlib.sha256(raw).hexdigest()
    result["config"] = cfg
    for model in result["models"].values():
        for fold in model["folds"]:
            for k in ("train_participants", "test_participants"):
                fold[k + "_count"] = len(fold.pop(k))
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, allow_nan=False)
    return result


def simulate_acquisition(seed: int = 42, replicates: int = 20) -> dict:
    """Synthetic acquisition benchmark; sampling proxy only, not power measurements."""
    rng = np.random.default_rng(seed)
    results = {k: [] for k in ("fixed", "event", "quality", "uncertainty")}
    for _ in range(replicates):
        t = np.arange(0, 301.0)
        start = 60
        tau = float(rng.uniform(12, 35))
        lag = 3
        response = np.where(t >= start, 30 * np.exp(-np.maximum(t - start, 0) / tau), 0)
        a = 70 + response + rng.normal(0, 0.5, len(t))
        u = rng.normal(size=len(t))
        v = np.r_[np.zeros(lag), u[:-lag]] + 0.1 * rng.normal(size=len(t))
        quality = np.ones(len(t))
        quality[100:108] = 0.2
        for policy in results:
            c = Controller()
            keep = []
            last_fit = None
            last_lag = None
            for i, ti in enumerate(t):
                if policy == "fixed":
                    take = True
                elif policy == "event":
                    take = 50 <= i <= 140 or i % 10 == 0
                elif policy == "quality":
                    take = (50 <= i <= 140 and quality[i] >= 0.5) or i % 10 == 0
                else:
                    width = lagwidth = None
                    if i >= start + 40 and i % 10 == 0:
                        ix = np.array([k for k in keep if k >= start], int)
                        if len(ix) >= 40 and np.all(np.diff(ix) == 1):
                            try:
                                f = recovery_models(t[ix], a[ix], 70, bootstrap=25, seed=seed)
                                if f["tau_ci95_s"]:
                                    width = (f["tau_ci95_s"][1] - f["tau_ci95_s"][0]) / f["tau_s"]
                                halves = np.array_split(ix, 2)
                                if min(map(len, halves)) >= 40:
                                    ls = [lagged_correlation(u[h], v[h], 1, 6)["lag_s"] for h in halves]
                                    lagwidth = abs(ls[0] - ls[1])
                            except ValueError:
                                pass
                        last_fit, last_lag = width, lagwidth
                    state, _ = c.step(ti, 50 <= i < start, quality[i], last_fit, last_lag)
                    take = state != "PASSIVE" or i % 10 == 0
                if take:
                    keep.append(i)
            ix = np.array([k for k in keep if k >= start and quality[k] >= 0.5], int)
            runs = np.split(ix, np.where(np.diff(ix) != 1)[0] + 1)
            run = max(runs, key=len)
            tau_err = lag_err = None
            if len(run) >= 40:
                try:
                    lag_err = abs(lagged_correlation(u[run], v[run], 1, 6)["lag_s"] - lag)
                except ValueError:
                    pass
            first = runs[0]
            if len(first) >= 20 and first[0] == start:
                try:
                    tau_err = abs(fit_recovery(t[first], a[first], 70)["tau_s"] - tau)
                except ValueError:
                    pass
            results[policy].append({"samples": len(keep), "tau_absolute_error_s": tau_err, "lag_absolute_error_s": lag_err})
    return {
        "status": "synthetic algorithm experiment, no battery or clinical evidence; lag precision proxy not calibrated",
        "seed": seed,
        "replicates": replicates,
        "results": {
            p: {
                "mean_samples": float(np.mean([r["samples"] for r in rows])),
                **{
                    key: {
                        "successful": len(vals),
                        "mean": float(np.mean(vals)) if vals else None,
                    }
                    for key in ("tau_absolute_error_s", "lag_absolute_error_s")
                    for vals in [[r[key] for r in rows if r[key] is not None]]
                },
            }
            for p, rows in results.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description="ENDO-TWIN V11 Research CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ab = sub.add_parser("ablation", help="Run A-H participant-grouped nested CV ablation")
    p_ab.add_argument("csv")
    p_ab.add_argument("config")
    p_ab.add_argument("output")

    p_sim = sub.add_parser("simulate", help="Run synthetic acquisition policy benchmark")
    p_sim.add_argument("--seed", type=int, default=42)
    p_sim.add_argument("--replicates", type=int, default=20)

    args = parser.parse_args()
    if args.cmd == "ablation":
        run_ablation(args.csv, args.config, args.output)
    elif args.cmd == "simulate":
        print(json.dumps(simulate_acquisition(seed=args.seed, replicates=args.replicates), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

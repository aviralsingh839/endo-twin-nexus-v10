"""Mandatory benchmark: clinical-surrogate baseline FIRST, then wearable delta-AUC, participant-level CV."""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..core import ExtensionOutput, Provenance

MODEL_VERSION = "mealchallenge-ir-0.1"


def tyg(tg_mg_dl, glucose_mg_dl):
    return np.log(np.asarray(tg_mg_dl, float) * np.asarray(glucose_mg_dl, float) / 2.0)


def participant_folds(groups, k=5):
    groups = np.asarray(groups)
    for tr, te in GroupKFold(n_splits=k).split(groups, groups=groups):
        assert not set(groups[tr]) & set(groups[te]), "participant leakage"
        yield tr, te


def _cv_auc(X, y, groups, k):
    oof = np.full(len(y), np.nan)
    for tr, te in participant_folds(groups, k):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=1000)).fit(X[tr], y[tr])
        oof[te] = m.predict_proba(X[te])[:, 1]
    return float(roc_auc_score(y, oof))


def benchmark(clinical, wearable, y, groups, k=5) -> ExtensionOutput:
    """clinical: (n,4) [TyG, BMI, waist, age]; wearable: (n,m), NaN rows dropped from both arms."""
    C, W, y, g = *(np.asarray(a, float) for a in (clinical, wearable, y)), np.asarray(groups)
    ok = ~np.isnan(W).any(1) & ~np.isnan(C).any(1)
    C, W, y, g = C[ok], W[ok], y[ok].astype(int), g[ok]
    base = _cv_auc(C, y, g, k)                    # baseline fitted first, always
    full = _cv_auc(np.hstack([C, W]), y, g, k)
    return ExtensionOutput(
        value={"auc_clinical": base, "auc_clinical_plus_wearable": full, "delta_auc": full - base},
        uncertainty_set=None, quality_flags=["research_only", f"n_dropped:{int((~ok).sum())}"],
        provenance=Provenance(MODEL_VERSION, {"n": int(len(y)), "k": k, "participants": int(len(set(g)))}),
        message="research-only benchmark; not a glucose or metabolic screening result")

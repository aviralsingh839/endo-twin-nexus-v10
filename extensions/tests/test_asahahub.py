import random

import numpy as np

from extensions.asahahub import RED_FLAGS, SyncQueue, SyncReceiver, triage
from extensions.asahahub.triage import LABELS
from extensions.core import MondrianConformal, assert_safe_wording

SAFE = {"spo2": 98, "hr": 72, "skin_temp": 36.5, "pain_score": 2}
RED = [{"spo2": 88}, {"hr": 150}, {"hr": 35}, {"skin_temp": 39.0}, {"syncope": True},
       {"heavy_bleeding": True}, {"pain_score": 9}, {"pregnant": True, "pain_score": 6}]


def _cp(n=600, seed=0):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 3, n)
    P = rng.dirichlet(np.ones(3), n) * 0.4
    P[np.arange(n), y] += 0.6
    return MondrianConformal(LABELS, alpha=0.1).fit(P, [LABELS[i] for i in y], [{}] * n)


def test_red_flags_always_refer():
    cp = _cp()
    for r in RED:
        assert triage({**SAFE, **r}, [0.98, 0.01, 0.01], cp).value["route"] == "REFER"
    assert len(RED_FLAGS) == 8


def test_abstain_never_routine():
    cp = _cp()
    rng = random.Random(1)
    for _ in range(2000):
        p = np.random.default_rng(rng.randrange(1 << 30)).dirichlet(np.ones(3))
        o = triage(SAFE, list(p), cp)
        s = o.uncertainty_set
        if len(s) in (0, 3) or "refer" in s:
            assert o.value["route"] == "REFER"
        if len(s) != 1:
            assert o.value["route"] != "ROUTINE"
        assert_safe_wording(o.message)
    assert triage(SAFE).value["route"] == "REFER"  # no model -> abstain -> refer
    assert triage(SAFE, [0.9, 0.05, 0.05], cp, {"skin_tone": "unseen"}).value["route"] == "REFER"


def test_tamper_breaks_chain():
    q = SyncQueue()
    for i in range(5):
        q.enqueue({"i": i})
    assert q.verify()
    q.db.execute("UPDATE q SET body=? WHERE seq=3", ('{"i": 99}',))
    assert not q.verify()


def test_idempotent_sync():
    q, rx = SyncQueue(), SyncReceiver()
    u = q.enqueue({"a": 1}, uid="fixed")
    assert q.enqueue({"a": 2}, uid="fixed") == u and len(q.pending()) == 1
    rec = q.pending()[0]
    assert q.flush(rx) == 1 and rx.receive(rec) and len(rx.store) == 1
    assert q.flush(rx) == 0 and len(rx.store) == 1

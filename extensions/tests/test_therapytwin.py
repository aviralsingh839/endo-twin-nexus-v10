import numpy as np

from extensions.therapytwin import assess, bocpd_recent_change

THR = 0.5


def _series(rng, n_pre=30, n_post=90, delta=6.0, tau=10.0, sd=2.0, base=70.0):
    t = np.arange(n_pre + n_post)
    y = base + rng.normal(0, sd, len(t))
    post = t >= n_pre
    y[post] += delta * (1 - np.exp(-(t[post] - n_pre) / tau))
    return y


def test_detection_delay_median_le_14():
    rng = np.random.default_rng(0)
    delays = []
    for _ in range(1000):
        y = _series(rng)
        out = assess(y, 30, threshold=THR)
        a = out.value["first_alarm_night"]
        delays.append((a - 30) if a is not None else 999)
    assert np.median(delays) <= 14


def test_false_alarms_le_1_per_180_null_nights():
    rng = np.random.default_rng(1)
    alarms, nights = 0, 0
    for _ in range(1000):
        y = 70 + rng.normal(0, 2.0, 30 + 180)
        base = y[:30]
        z = (y - base.mean()) / base.std(ddof=1)
        p = bocpd_recent_change(z)[30:] > THR
        alarms += int(p[0]) + int(np.sum(p[1:] & ~p[:-1]))
        nights += 180
    assert alarms / nights * 180 <= 1.0


def test_insufficient_data():
    rng = np.random.default_rng(2)
    y = _series(rng)
    assert assess(y[:40], 13).value == "insufficient_data"   # <14 pre nights
    y2 = y.copy()
    y2[30::2] = np.nan                                         # 50% missing post
    out = assess(y2, 30)
    assert out.value == "insufficient_data" and "too_much_missing" in out.quality_flags


def test_output_wording_and_status():
    rng = np.random.default_rng(3)
    out = assess(_series(rng), 30, lab_reminder_day=42)
    assert out.value["status"] in ("responding", "not_responding")
    assert "dose" not in out.message.lower()
    flat = assess(70 + rng.normal(0, 2, 120), 30)
    assert flat.value["status"] in ("responding", "not_responding")

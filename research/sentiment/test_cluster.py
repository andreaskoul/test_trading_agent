"""Mathematical checks of BENCH_CLUSTER.md §6. Run: ~/.fund-runner/venv-nlp/bin/python -I research/sentiment/test_cluster.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cluster_alt as CA  # noqa: E402


def _blocks(k, per=30, d_extra=0, seed=0):
    """Points in k mutually orthogonal non-negative blocks of coordinates: cross-block cosine is exactly 0."""
    rng = np.random.default_rng(seed)
    dim = 4
    X = np.zeros((k * per, k * dim + d_extra))
    lab = np.repeat(np.arange(k), per)
    for c in range(k):
        X[c * per:(c + 1) * per, c * dim:(c + 1) * dim] = 1.0 + 0.3 * rng.random((per, dim))
    return X, lab


def test_spectrum_bounds_and_null_vector():
    rng = np.random.default_rng(1)
    X = rng.standard_normal((120, 16))
    S = CA.affinity(X)
    assert np.allclose(S, S.T) and (S >= 0).all() and np.allclose(np.diag(S), 1)
    L = CA.laplacian_sym(S)
    lam, V = np.linalg.eigh(L)
    assert lam.min() > -1e-10 and lam.max() < 2 + 1e-10, (lam.min(), lam.max())
    u = np.sqrt(S.sum(1))
    assert np.allclose(L @ u, 0, atol=1e-10)                      # D^{1/2} 1 is in the null space
    assert abs(lam[0]) < 1e-10


def test_zero_multiplicity_equals_components():
    for k in (1, 3, 8, 20):
        X, _ = _blocks(k)
        lam = CA.spectrum(X)
        assert (np.abs(lam) < 1e-9).sum() == k, (k, lam[:k + 2])
        assert lam[k] > 1e-3                                       # the (k+1)-th is bounded away from 0


def test_estimator_exact_on_disconnected_blocks():
    for k in (3, 8, 20):
        X, _ = _blocks(k, per=30)
        assert CA.k_from_spectrum(CA.spectrum(X)) == k, (k, CA.k_from_spectrum(CA.spectrum(X)))


def test_estimator_sampled_path():
    X, _ = _blocks(8, per=200)                                   # n = 1,600 > tau = 1,000: sampling path
    k, ks = CA.estimate_k(X, np.random.default_rng(0))
    assert len(ks) == int(np.floor(10 * np.log2(len(X)))) and k == 8, (k, sorted(set(ks)))


def test_estimator_default_on_tiny_spectrum():
    assert CA.k_from_spectrum(np.linspace(0, 1, 7)) == CA.KDEF      # m = 3 < w + 1: no search region


def test_deltas_hand_computed():
    """n = 12, w = 3, m = 6: delta_4 = 0.2/0.1, delta_5 = 0.1/(0.7/3), delta_6 = 0.4/(1.1/3)."""
    lam = [0, 0.1, 0.2, 0.4, 0.5, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
    idx, d = CA.deltas(lam, 3, 0.0)
    assert list(idx) == [4, 5, 6]
    assert np.allclose(d, [2.0, 0.3 / 0.7, 1.2 / 1.1], rtol=1e-12), d
    thr = d.mean() + d.std()                                       # E(1 + sd/E) with eps = 0
    assert d[0] > thr > max(d[1], d[2])
    assert CA.k_from_spectrum(lam, 3, 0.0) == 3                    # jump at i = 4 -> k = 3


def test_reverse_traversal_takes_the_last_jump():
    """Two jumps over the threshold (after lambda_5 and after lambda_20): the method returns the later one, k = 20.
    (Jumps off a ~0 background get a ~0 denominator and swamp mean/SD, so both jumps are of comparable relative size.)"""
    lam = np.concatenate([[0.0, 0.05, 0.0501, 0.0502, 0.0503], 0.15 + 1e-4 * np.arange(15), 0.45 + 1e-4 * np.arange(180)])
    idx, d = CA.deltas(lam)
    thr = d.mean() * (1 + d.std() / (d.mean() + CA.EPS))
    assert d[idx == 6][0] > thr and d[idx == 21][0] > thr          # both jumps qualify
    assert CA.k_from_spectrum(lam) == 20


def test_estimator_reads_k_from_jump_position():
    """lambda_1..k ~ 0 (tiny smooth drift), then a jump: k_hat must be k (i - 1), not k + 1 (i)."""
    for k in (4, 11, 30):
        lam = np.concatenate([np.linspace(0, 1e-6, k), 0.5 + 0.001 * np.arange(200 - k)])
        assert CA.k_from_spectrum(lam) == k, (k, CA.k_from_spectrum(lam))


def test_zscore_and_rectification():
    rng = np.random.default_rng(2)
    X = rng.standard_normal((150, 12))
    i, j, w, (m, s) = CA.zscored_weights(X)
    assert abs(m) < 1e-12 and abs(s - 1) < 1e-12
    assert (w > 0).all() and (i < j).all()
    assert 0.2 < len(w) / (150 * 149 / 2) < 0.8                     # roughly half the pairs survive rectification


def test_cpm_quality_matches_leidenalg():
    X, _ = _blocks(5, per=20)
    X = X + 0.05 * np.random.default_rng(3).random(X.shape)
    lab, p, g = CA.leiden_cpm(X, seed=1)
    i, j, w, _ = CA.zscored_weights(X)
    import leidenalg as la
    # leidenalg sums over ORDERED pairs i != j: H_la = sum_{i!=j} (W_ij - gamma) d(c_i, c_j) = 2 H (same maximiser)
    q_ind, q_la = CA.cpm_quality(lab, i, j, w), float(p.quality())
    assert abs(2 * q_ind - q_la) <= 1e-9 * max(1.0, abs(q_la)), (q_ind, q_la)
    rng = np.random.default_rng(0)
    for _ in range(5):                                             # the identity holds on arbitrary partitions
        alt = rng.integers(0, 7, len(lab))
        qa = la.CPMVertexPartition(g, initial_membership=alt.tolist(), weights="weight", resolution_parameter=1.0).quality()
        assert abs(2 * CA.cpm_quality(alt, i, j, w) - qa) <= 1e-9 * max(1.0, abs(qa))
    assert CA.cpm_quality(lab, i, j, w) > max(CA.cpm_quality(rng.integers(0, 7, len(lab)), i, j, w) for _ in range(20))
    assert len(set(lab)) == 5                                      # five orthogonal blocks are found exactly


def _tv(h, nn, lk, kh=None, kl=None, v=0.0):
    z = [0.5] * 12
    return {"H30": {"ARI": list(h), "V": z, "kerr": kh or [0.5] * 12},
            "NN": {"ARI": list(nn), "V": [x + v for x in z], "kerr": kh or [0.5] * 12},
            "LK": {"ARI": list(lk), "V": z, "kerr": kl or [0.2] * 12}}


def test_decision_rule_fixtures():
    import cluster_fresh as CF
    base = np.linspace(0.1, 0.3, 12)
    up = base + np.linspace(0.01, 0.12, 12)                        # 12 of 12 better: exact p = 1/4096
    d = CF.decide(_tv(base, up, base))
    assert d["NN"]["passes"] and not d["LK"]["passes"] and d["adopted"] == "NN"
    mixed = base + np.array([0.05] * 9 + [-0.06] * 3)              # 9 of 12 better by a little, 3 worse: p > 0.025
    assert not CF.decide(_tv(base, mixed, base))["NN"]["passes"]
    d = CF.decide(_tv(base, up, up, kl=[0.9] * 12))                  # LK better on ARI but worse k-error
    assert not d["LK"]["passes"] and d["adopted"] == "NN"
    d = CF.decide(_tv(base, up, base, v=-0.02))                     # NN better on ARI but fails the V guard
    assert not d["NN"]["passes"] and d["adopted"] == "H30 (incumbent stays)"
    big = up + 0.05
    d = CF.decide(_tv(base, up, big))                               # both pass: the higher mean ARI is adopted
    assert d["NN"]["passes"] and d["LK"]["passes"] and d["adopted"] == "LK"
    import json
    json.dumps(d)                                                   # the decision must serialise (2026-11-29 crash)


def test_subsample_is_label_free_and_fixed():
    import cluster_fresh as CF
    a, b = CF.subsample(10909, 3), CF.subsample(10909, 3)
    assert (a == b).all() and len(a) == CF.CAP and len(set(a)) == CF.CAP
    assert (CF.subsample(4303, 1) == np.arange(4303)).all()
    assert not (CF.subsample(10909, 3) == CF.subsample(10909, 4)).all()


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as e:                                                  # noqa: BLE001
                fails += 1
                print(f"FAIL {name}: {e!r}")
    print(f"{fails} failed")
    sys.exit(1 if fails else 0)

"""Checks of BENCH_EMEANS.md §4. Run: ~/.fund-runner/venv-nlp/bin/python -I research/sentiment/test_emeans.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_tsne as BT  # noqa: E402
import emeans as EM  # noqa: E402


def test_vectorised_equals_loop_version():
    from sklearn.datasets import make_blobs
    for d, k, T in ((10, 20, 3), (64, 50, 1), (256, 20, 3)):
        X, _ = make_blobs(n_samples=3000, centers=k, n_features=d, random_state=4)
        for seed in (0, 1):
            a = BT.emeans(X, k, seed, T=T)
            b = EM.emeans(X, k, seed, T=T)
            assert (a[0] == b[0]).all(), (d, k, seed)
            assert np.allclose(a[1], b[1], rtol=1e-9, atol=1e-12)
            assert a[2:4] == b[2:4] and abs(a[4] - b[4]) <= 1e-9 * max(1, abs(a[4]))


def test_hparams_match_and_scale():
    assert EM.hparams(6000, 20, 3) == BT.emeans_hparams(6000, 20, 3) == (256, EM.hparams(6000, 20, 3)[1])
    B, a0 = EM.hparams(204532, 4096, 3)
    assert B == 2 ** 14 and 0 < a0 <= 1                              # 0.035 k^.13 n^.88 T^.81 ≈ 11,800 -> 16,384


def test_mse_hand_computed():
    X = np.array([[0.0, 0.0], [2.0, 0.0], [10.0, 10.0]])
    C = np.array([[1.0, 0.0], [10.0, 11.0]])
    assert abs(EM.mse(X, C) - (1 + 1 + 1) / 3) < 1e-12
    big = np.random.default_rng(0).standard_normal((20000, 8))       # chunking path (chunk 8192)
    Cb = big[:7]
    ref = ((big[:, None, :] - Cb[None]) ** 2).sum(2).min(1).mean()
    assert abs(EM.mse(big, Cb) - ref) < 1e-9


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

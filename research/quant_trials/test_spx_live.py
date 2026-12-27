"""Contract tests for the live member lists (spx_live.live_membership). No prices, models or network needed.

    python test_spx_live.py
"""
import os
import tempfile

import numpy as np
import pandas as pd

import panel as P
import spx_forward as FW
import spx_live as L
import sp500_transformers as X

ADDED = "BE ILMN LNG OKTA P RKT ROIV SKYD SN TWLO VYLR".split()
LEFT = "AES ARE BLDR CTVA KVUE MOS PSKY TAP TECH TTD WBD".split()


def test_recorded_weeks_keep_their_list():
    old = set(pd.read_csv(L.CURRENT)["Symbol"].astype(str))
    for asof in ("2026-08-19", "2026-10-29", "2026-12-24", "2026-12-27"):
        assert L.current_members(asof) == old, asof
    m = pd.read_csv(os.path.join(P.ROOT, "data/raw/stocks/sp500_membership.csv"), parse_dates=["date"])
    s = L.live_membership()
    for day, t in list(zip(m.date, m.tickers))[-50:]:
        assert s[day] == set(t.split(","))


def test_new_list_from_the_first_unrecorded_week():
    old, new = L.current_members("2026-12-24"), L.current_members("2026-12-31")
    assert sorted(new - old) == ADDED and sorted(old - new) == LEFT and len(new) == 503


def test_a_later_refresh_does_not_move_earlier_dates():
    keep, base = L.REFRESHED, L.current_members("2026-12-31")
    row = pd.read_csv(keep)
    later = pd.DataFrame({"date": ["2027-03-22"], "tickers": [",".join(sorted((base - {"BE"}) | {"ZZZZ"}))]})
    with tempfile.TemporaryDirectory() as tmp:
        L.REFRESHED = os.path.join(tmp, "m.csv")
        try:
            pd.concat([row, later]).to_csv(L.REFRESHED, index=False)
            assert L.current_members("2027-03-19") == base
            assert "ZZZZ" in L.current_members("2027-03-25") and "BE" not in L.current_members("2027-03-25")
            pd.DataFrame({"date": ["2026-12-23"], "tickers": ["A,B"]}).to_csv(L.REFRESHED, index=False)
            try:
                L.current_members("2026-12-31")
            except ValueError:
                pass
            else:
                raise AssertionError("a two-name list was accepted")
        finally:
            L.REFRESHED = keep


def test_every_member_has_a_sector():
    names = sorted(L.current_members("2026-12-31"))
    sec = L.sectors({"names": names})
    assert not [n for n, s in zip(names, sec) if s == "unknown"]
    old = sorted(L.current_members("2026-12-24"))
    assert np.array_equal(L.sectors({"names": old}), L._SECTORS({"names": old}))


def test_ridge_changes_only_at_a_retrain():
    S = pd.bdate_range("2007-01-01", "2027-06-30")
    rows = lambda asof, tag, h=20: FW.ridge_rows(S[S <= asof], f"/x/{tag}", h)
    for h in X.HS:
        a, b = rows("2027-01-14", "live_2027-01-08", h), rows("2027-06-24", "live_2027-01-08", h)
        assert all(np.array_equal(x, y) for x, y in zip(a, b))
        q = len(S[S <= "2027-01-08"])
        assert a[2][-1] + 1 + h == q - 1                       # the last target ends on the training date, as train_final
        old = X.windows(S[S <= "2026-12-24"], 2027, h)[:3]     # records already made keep the rows they used
        assert all(np.array_equal(x, y) for x, y in zip(rows("2026-12-24", "live_2026-10-26", h), old))


def test_every_master_fit_reports_its_validation_ic():
    import torch
    import spx_retrain as R
    with tempfile.TemporaryDirectory() as tmp:
        for h in (5, 20):
            for seed in range(5):
                torch.save({"state": {}, "mu": np.zeros(2), "sd": np.ones(2), "cfg": {}, "best_epoch": seed,
                            "val_ic": np.float64(h / 1000 - seed / 100)}, os.path.join(tmp, f"master_h{h}_seed{seed}.pt"))
        rep = R.validation(tmp)
    assert len(rep) == 10 and rep["master_h5_seed4"] == {"val_ic": -0.035, "best_epoch": 4}


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)

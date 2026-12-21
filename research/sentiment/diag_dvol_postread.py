"""POST-READ DIAGNOSTIC (descriptive; changes no recorded result). Implied vol (X3) against the base B on the two coins
whose OWN Deribit DVOL enters (BTC, ETH), out of sample, H = 1 and 7, close-to-close and realised targets."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "research", "volforecast"))
import evaluate as EV  # noqa: E402
import sent_eval as SE  # noqa: E402
import sent_features as SF  # noqa: E402
import sent_models as SM  # noqa: E402


def main():
    P = SE.load_panel()
    a, b = SE.WIN["oos"]
    for H in (1, 7):
        K = SM.kappa_all(P, H)
        fb = SM.pooled_loghar(P, H, b) * K
        fx = SM.pooled_loghar(P, H, b, SF.FAM["F3"]) * K
        F = pd.DataFrame({"X3": fx, "B": fb})
        end = pd.to_datetime(P[f"end{H}"])
        d = P.index.get_level_values("date")
        win = (d >= pd.Timestamp(a)) & (end <= pd.Timestamp(b)).values
        for coin in ("BTCUSDT", "ETHUSDT"):
            m = win & (P.index.get_level_values("asset") == coin)
            for tg, Y in (("cc", P[f"y{H}_r2"].astype(float)), ("rv", P[f"y{H}"].astype(float))):
                r = SE.pair_stats(F, Y, end, "X3", "B", m, H, "oos")
                if "dm" in r:
                    print(f"H{H} {coin} {tg}: rows {r['rows']}, X3/B {r['ratio']:.3f}, t {r['dm']['t']:+.2f}")


if __name__ == "__main__":
    main()

"""Arithmetic on published summaries only. Does not read the individual trades."""
import csv
import json
import math
from pathlib import Path
from statistics import NormalDist

SOURCE = Path(__file__).with_name("published.json")
Z = NormalDist().inv_cdf(1 - .1 / 98)


def iid_upper_bound(n, win_rate, mean, pf, net_mean=None):
    """ANOVA bound from sign-group means. Applies to a naive iid t on R multiples only.

    The groups are gross winners and all other trades. If costs are nonnegative,
    a fixed total deduction minimizes the group-mean gap when all costs hit winners.
    Within-group variance can then only make a positive t smaller.
    """
    if net_mean is None:
        net_mean = mean
    p = win_rate
    if not (isinstance(n, int) and n > 1 and 0 < p < 1 and pf > 1 and
            0 < net_mean <= mean and all(map(math.isfinite, (p, pf, net_mean, mean)))):
        raise ValueError("need positive finite aggregates and a nonnegative cost bill")
    if not math.isclose(n * p, round(n * p), abs_tol=1e-6):
        raise ValueError("inconsistent win count")
    loss = mean / (pf - 1)  # gross loss magnitude divided by ALL trades
    gap = (pf * loss - (mean - net_mean)) / p + loss / (1 - p)
    return net_mean * math.sqrt(n - 1) / (math.sqrt(p * (1 - p)) * gap)


def make():
    d = json.loads(SOURCE.read_text())
    qqq = {}
    for row in d["qqq"]:
        name = row["strategy"]
        args = (row["trades"], row["win_rate"], row["avg_r"], row["profit_factor"])
        if not math.isclose(args[0]*args[2], row["total_r"]):
            raise ValueError("inconsistent trade summary")
        qqq[name] = dict(gross_naive_t_ceiling=iid_upper_bound(*args))
        if name == "primary":
            c = d["qqq_cost"]
            if c["trades"] != args[0] or c["round_trip_cost"] != .04:
                raise ValueError("cost scenario mismatch")
            m, se = c["avg_r"], c["standard_error_iid"]
            if not math.isclose(se, c["std_r"]/math.sqrt(args[0])):
                raise ValueError("std error mismatch")
            cost_max = iid_upper_bound(*args, net_mean=m)
            if m/se > cost_max + 1e-9:
                raise ValueError("costed t outside bound")
            qqq[name].update(net_naive_t_ceiling=cost_max, net_naive_t=m/se,
                             net_mean_R=m, price_per_share_to_zero_if_linear=.04 * args[2]/(args[2]-m),
                             naive_n_for_equal_odds=math.ceil((Z*c["std_r"]/m)**2),
                             block_95_by_length={x["block_length"]:[x["ci_lower_95"], x["ci_upper_95"]]
                                                 for x in d["qqq_block"]})
    x = d["xrp"]
    component = x["spread_capture"] + x["adverse_selection"]
    if not math.isclose(component + x["inventory_carry"] + x["fees"], x["net"]):
        raise ValueError("PnL decomposition")
    scale = 1e4/x["volume_usd"]
    s = d["ofi30"]
    p = d["paper"]
    gross = p["net_bp"] - 2*p["rebate_bp_each"]
    grid = p["grid_extrema"]
    best = max(item["max_return_bp"] for item in grid.values()) - 2*p["rebate_bp_each"]
    btc = {row["config"]:row["net_bp_fee_zero"] + .5 for row in d["btc"]}
    archive = SOURCE.parent.parent/"edge_lab"/"fee_bounds.csv"
    with archive.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["sample"]=="xa-2" and r["label"]=="S1/S7 D-P-ret-1"]
    if len(rows) != 1:
        raise ValueError("ambiguous archive")
    row=rows[0]
    signal,turn = float(row["gross_bp"]),float(row["turnover"])
    if not math.isclose(signal-7*turn,float(row["net_7bp"])):
        raise ValueError("archive units")
    return dict(reference_z=Z, qqq=qqq, xrp_fixed_5_bp_per_turnover=dict(
        gross=x["net"]*scale, inventory_residual=x["inventory_carry"]*scale,
        spread_plus_10s_markout=component*scale, with_2bp_fee=component*scale-2,
        total_after_2bp=x["net"]*scale-2),
        btc_30s_taker_bp_per_roundtrip=dict(net=s["gross_bp"]-s["spread_bp"]-s["fees_bp"],
            fee_break_even_per_leg=(s["gross_bp"]-s["spread_bp"])/2),
        btc_maker_fixed_half_bp_rebate_per_turnover=btc,
        archived_xa2_fixed_cost_sensitivity=dict(saving_for_zero_mean=7-signal/turn,
            saving_needed_for_z_at_least=7-float(row["necessary_cost_ceiling_0_to_7_bp"]),
            net_bp_per_hour_if_4bp_saved_on_every_unit=signal-3*turn),
        maker_paper_bp_per_roundtrip=dict(before_rebates=gross, break_even_rebate_per_fill=-gross/2,
            stress_two_2bp_charges=gross-4, highest_grid_before_rebates=best,
            highest_grid_fee_ceiling_each=best/2, highest_grid_stress_two_2bp_charges=best-4,
            best_p_vs_naive=min(item["lowest_p"] for item in grid.values())),
        note="Accounting sensitivities, fixed executions. Inventory attribution is not a hedged counterfactual. No inference on a new strategy.")


if __name__ == "__main__":
    print(json.dumps(make(), indent=2, allow_nan=False))

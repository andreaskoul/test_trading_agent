"""Arithmetic identities and prospective design checks. No file or feed access."""
from math import ceil, isclose, isfinite, sqrt
from statistics import NormalDist

if __package__:
    from .flow import need, required_fill
else:
    from flow import need, required_fill


def veto_attribution(events):
    """Fixed-dollar slots. Exact expectation under random thinning of first attempts.

    Condition on the observed number confirmed in this group. No-breaks are idle.
    Include every missed execution with zero PnL. Group results sum in dollars.
    """
    attempts = kept = idle = 0
    avoided = missed = control = actual = 0.
    for a,b in events.values():
        need(isfinite(a.net) and isfinite(b.net), "PnL")
        if a.state == "no_break":
            need(a == b and a.net == 0, "inactive slot")
            idle += 1
            continue
        need(a.state in ("time","stop","fok_missed") and
             (a.state != "fok_missed" or a.net == 0), "unresolved attempt")
        attempts += 1
        control += a.net
        actual += b.net
        if b.state == "flow_veto":
            need(b.net == 0, "veto exposure")
            avoided += max(-a.net,0.)
            missed += max(a.net,0.)
        else:
            need(a == b, "a confirmed order changed economics")
            kept += 1
    random = control*kept/attempts if attempts else 0.
    need(isclose(avoided-missed,actual-control,rel_tol=1e-10,abs_tol=1e-8), "accounting")
    return dict(attempts=attempts, confirmed=kept, no_break=idle, losses_avoided=avoided,
                winners_missed=missed, base=control, net=actual, gain=actual-control,
                random_subset_mean=random, selection=actual-random, thinning=random-control)


def power(effect, hurdle, economic, sigma, D, n, *, prior=97, cells=1, family=1,
          from_fit=True):
    """Normal approximation for design, in a single consistent unit.

    effect is GROSS before specified costs. When the input is from a fit,
    shrink it BEFORE subtracting h_L. Use differential costs for paired arms.
    n is the expected number of observations in the units of sigma and D.
    """
    need(all(type(k) is int and k > 0 for k in (n,prior,cells,family)) and family<=cells,
         "counts")
    need(all(type(v) in (float,int) and isfinite(v) for v in (effect,hurdle,economic,sigma,D))
         and sigma > 0 and D > 0 and type(from_fit) is bool, "design inputs")
    level = .10/(prior+cells)
    z = NormalDist().inv_cdf(1-level/family)
    shrink = .5 if from_fit else 1.
    delta = shrink*effect
    se = sigma*sqrt(D/n)
    # Under a common Gaussian estimator, a *point* hurdle also binds the cutoff.
    min_effect = hurdle+z*se
    target = max(min_effect,economic)
    return dict(N=prior+cells, programme_level=level, first_holm_level=level/family,
                z=z,n=n,sigma=sigma,D=D,live=hurdle,registered=economic,delta=delta,se=se,
                mde_gross=min_effect, unshrunk_for_even_odds=target/shrink,
                power_live=NormalDist().cdf((delta-min_effect)/se),
                power_both=NormalDist().cdf((delta-target)/se),
                n50_live=ceil(D*(z*sigma/(delta-hurdle))**2) if delta>hurdle else None)


def illustration():
    """Deliberately hypothetical scales to reveal sensitivity. No fitted inputs."""
    # Daily mean return advantage in bp of NAV versus a comparator.
    stock=power(3,0,0,50,1.25,5*252)
    # Execution savings per intended notional. All-inside cost differences,
    # zero additional hurdle only for this illustration.
    route=power(.5,0,0,1.5,2,365)
    return dict(illustrative_only=True, stock_bp_daily=stock, route_bp_daily=route,
                fill_even=required_fill(4,3),
                fill_live_stat_only=required_fill(4,3,route["mde_gross"]),
                fill_if_fitted=required_fill(4,3,route["unshrunk_for_even_odds"]))

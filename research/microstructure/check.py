"""Run offline synthetic checks and verify published arithmetic from any directory."""
from pathlib import Path
import sys
import json
import subprocess
import hashlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def main():
    if len(sys.argv)!=1:
        raise SystemExit("This checker accepts no data or arguments.")
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        h,name=line.split("  ")
        if Path(name).name != name or hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=h:
            raise SystemExit("Unverified file "+name)
    subprocess.run([sys.executable,"-I","-B",str(HERE/"test_micro.py")],check=True)
    import diagnostics
    import fixtures
    import evidence
    example=fixtures.demo()
    r=evidence.make()
    print(json.dumps(dict(
        description="Published calculations verified. All replay examples and design inputs are synthetic.",
        published_qqq_iid_t=r["qqq"]["primary"]["net_naive_t"],
        published_xrp_10s_after_fee_bp=r["xrp_fixed_5_bp_per_turnover"]["with_2bp_fee"],
        synthetic_shares=example["assigned_shares"],
        synthetic_veto_dollars=example["refused_winner"][1]["net"]-example["refused_winner"][0]["net"],
        synthetic_stop_dollars=example["allowed_gap"][1]["net"],
        synthetic_route=[(v["passive_lots"],v["fallback_lots"],round(v["gain_bp_vs_cross"],6))
                         for v in example["routes"].values()],
        route_columns=["passive_lots","fallback_lots","gain_bp_vs_cross"],
        hypothetical=diagnostics.illustration()),indent=2,allow_nan=False))


if __name__=="__main__":
    main()

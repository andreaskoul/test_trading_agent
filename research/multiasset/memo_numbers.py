"""Numbers for the multi-asset decision memo (reports/research/multiasset/DECISIONS.md).

Arithmetic only: no strategy return is computed. Inputs are memo_inputs.json (values copied from papers, issuer pages
and the repository, each with its source) and frozen price files in data/memo_20261214/ (FRED DTWEXBGS and SP500,
Binance BTCUSDT/ETHUSDT daily klines), used only for 3-year volatilities.

    python3 -I research/multiasset/memo_numbers.py            # writes memo_numbers.json
    python3 -I research/multiasset/memo_numbers.py --check    # memo table vs memo_numbers.json; exit 1 on mismatch
    python3 -I research/multiasset/memo_numbers.py --selftest # planted faults must fail; exit 1 if one passes

Formulas (stated in the memo):
  z(N)   = Phi^-1(1 - alpha/N), N = programme N + the read's cells (DESIGN_RULES rule 2)
  S_K    = S_1 * sqrt(K / (1 + (K-1) rho))  (Sharpe of K equal-risk markets, each S_1, pairwise correlation rho)
  P      = Phi(delta * sqrt(T) - z)          (rule 3 with h_L = 0 and SE = 1/sqrt(T) for an annual Sharpe)
  gross  = b / sqrt(K) * sum(1/sigma_i)      (inverse-vol book at budget b; zero correlation, so an upper estimate
                                              when correlations are positive)
"""
import csv
import hashlib
import io
import json
import math
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist, stdev

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUTS = HERE / "memo_inputs.json"
DATA = HERE / "data" / "memo_20261214"
OUT = HERE / "memo_numbers.json"
MEMO = ROOT / "reports" / "research" / "multiasset" / "DECISIONS.md"
PHI = NormalDist()

# Volatility window: 36 monthly returns, month-ends 2023-10 .. 2026-10, to match the issuer pages' "as of Oct 31, 2026".
MONTHS = [f"{y}-{m:02d}" for y in (2023, 2024, 2025, 2026) for m in range(1, 13)
          if "2023-10" <= f"{y}-{m:02d}" <= "2026-10"]


class InputDefect(Exception):
    pass


# ----------------------------------------------------------------------------------------------------- formulas
def z_bar(n, alpha):
    return PHI.inv_cdf(1 - alpha / n)


def s_k(s1, k, rho):
    return s1 * math.sqrt(k / (1 + (k - 1) * rho))


def power(delta, years, z):
    return PHI.cdf(delta * math.sqrt(years) - z)


def rho_implied(s1, k, s_target):
    """rho at which K markets of Sharpe s1 give s_target."""
    return (k * (s1 / s_target) ** 2 - 1) / (k - 1)


def gross_book(budget, sigmas):
    return budget / math.sqrt(len(sigmas)) * sum(1 / s for s in sigmas)


def budget_max(room, sigmas):
    return room * math.sqrt(len(sigmas)) / sum(1 / s for s in sigmas)


def k_needed(s1, rho, delta_scale, years, z, k_max=500):
    """Smallest K with power >= 0.5 when delta = delta_scale * S_K; None if no K up to k_max reaches it."""
    for k in range(1, k_max + 1):
        if delta_scale * s_k(s1, k, rho) * math.sqrt(years) >= z:
            return k
    return None


# ---------------------------------------------------------------------------------------------- price inputs
def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def month_ends_fred(path):
    """Last non-missing value of each month. Contract: header names the series; every window month present."""
    rows = list(csv.reader(open(path, newline="")))
    if len(rows) < 500 or rows[0][0] != "observation_date":
        raise InputDefect(f"{path.name}: not a FRED csv ({len(rows)} rows, header {rows[0] if rows else None})")
    last = {}
    for d, v in rows[1:]:
        if v not in ("", "."):
            last[d[:7]] = float(v)
    missing = [m for m in MONTHS if m not in last]
    if missing:
        raise InputDefect(f"{path.name}: month-ends missing for {missing}")
    return [last[m] for m in MONTHS]


def month_ends_binance(folder, symbol):
    """Close of the last daily kline of each month. Contract: one file per window month, 28-31 rows, contiguous days,
    the last row on the month's last day. Open times are ms before 2025 and us from 2025 (Binance's change)."""
    closes = []
    for m in MONTHS:
        f = folder / f"{symbol}-1d-{m}.zip"
        if not f.exists():
            raise InputDefect(f"{f.name}: missing")
        with zipfile.ZipFile(f) as z:
            rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
        rows = [r for r in rows if r and r[0][:1].isdigit()]
        days = []
        for r in rows:
            t = int(r[0])
            t = t / 1e6 if t > 1e14 else t / 1e3
            days.append(datetime.fromtimestamp(t, timezone.utc).date())
        y, mo = map(int, m.split("-"))
        n_days = (datetime(y + (mo == 12), mo % 12 + 1, 1) - datetime(y, mo, 1)).days
        if len(rows) != n_days or [d.day for d in days] != list(range(1, n_days + 1)) or days[0].month != mo:
            raise InputDefect(f"{f.name}: {len(rows)} rows, expected the {n_days} days of {m}")
        closes.append(float(rows[-1][4]))
    return closes


def ann_vol_monthly(closes):
    r = [b / a - 1 for a, b in zip(closes, closes[1:])]
    if len(r) != 36:
        raise InputDefect(f"expected 36 monthly returns, got {len(r)}")
    return stdev(r) * math.sqrt(12)


def price_vols():
    files = {"SPX": DATA / "SP500.csv", "USD": DATA / "DTWEXBGS.csv"}
    out = {k: {"value": ann_vol_monthly(month_ends_fred(p)), "file": str(p.relative_to(ROOT)), "sha256": sha256(p),
               "proxy": {"SPX": "FRED SP500, S&P 500 price index, for SPY",
                         "USD": "FRED DTWEXBGS, broad trade-weighted dollar, for a dollar ETF"}[k]}
           for k, p in files.items()}
    for k, sym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        zips = sorted((DATA / "binance").glob(f"{sym}-1d-*.zip"))
        out[k] = {"value": ann_vol_monthly(month_ends_binance(DATA / "binance", sym)),
                  "file": str((DATA / "binance").relative_to(ROOT)) + f"/{sym}-1d-*.zip",
                  "sha256": hashlib.sha256(b"".join(bytes.fromhex(sha256(z)) for z in zips)).hexdigest(),
                  "proxy": f"Binance {sym} spot, for a {k} ETF"}
    return out


# ------------------------------------------------------------------------------------------------- compute
def compute(inp, vols):
    L, lit, f, st = inp["ledger"], inp["literature"], inp["fund"], inp["settings"]
    alpha, n = L["alpha_family"]["value"], L["n_programme"]["value"] + L["m1_cells"]["value"]
    n_alt = L["n_programme_without_clust2"]["value"] + L["m1_cells"]["value"]
    z, z_alt = z_bar(n, alpha), z_bar(n_alt, alpha)
    s1 = lit["s1_per_market"]["value"]
    cells = lit["rho_across_class_cells"]["value"]
    rho = sum(cells) / len(cells)
    decay = lit["p2_gross_12m_2010_2016"]["value"] / lit["p2_gross_12m_full"]["value"]
    num = {"n_m1": n, "z_m1": z, "z_m1_without_clust2": z_alt, "rho_across": rho, "decay_2010_2016": decay,
           "rho_implied_p2_67": rho_implied(s1, lit["p2_markets"]["value"], lit["p2_gross_12m_full"]["value"])}
    for t in st["years"] + [st["funding_years"]]:
        num[f"even_odds_sharpe_{t}y"] = z / math.sqrt(t)
    num["published_needed_half_50y"] = 2 * z / math.sqrt(50)
    for k in st["k_values"]:
        num[f"s_k{k}"] = s_k(s1, k, rho)
    for k in (3, 5, 6):
        for t in st["years"]:
            for tag, scale in (("pub", 1.0), ("half", 0.5), ("decay", decay)):
                num[f"power_k{k}_{tag}_{t}y"] = power(scale * s_k(s1, k, rho), t, z)
    num["k_needed_half_50y"] = k_needed(s1, rho, 0.5, 50, z)
    num["k_needed_half_25y"] = k_needed(s1, rho, 0.5, 25, z)
    num["k_needed_decay_50y"] = k_needed(s1, rho, decay, 50, z)
    num["s_k_limit_half"] = 0.5 * s1 / math.sqrt(rho)
    sig = {**{k: v["value"] for k, v in inp["issuer_vol_3y"].items() if not k.startswith("_")},
           **{k: v["value"] for k, v in vols.items()}}
    for k in ("SPX", "USD", "BTC", "ETH"):
        num[f"vol_{k}"] = sig[k]
    num["room_now"] = f["gross_cap"]["value"] - f["gross_avg_now"]["value"]
    num["room_e2"] = f["gross_cap"]["value"] - f["gross_avg_e2"]["value"]
    for name, book in inp["books"].items():
        if name.startswith("_"):
            continue
        s = [sig[t] for t in book]
        for b in st["vol_budgets"]:
            num[f"gross_{name}_{round(b * 100)}pct"] = gross_book(b, s)
        num[f"budget_max_{name}_e2"] = budget_max(num["room_e2"], s)
        num[f"budget_max_{name}_now"] = budget_max(num["room_now"], s)
    return num


# --------------------------------------------------------------------------------------------------- check
TABLE = re.compile(r"<!-- numbers:begin -->(.*?)<!-- numbers:end -->", re.S)
ROW = re.compile(r"^\|\s*`([A-Za-z0-9_.]+)`\s*\|\s*([-0-9.]+|none)\s*\|", re.M)


def check(memo_text, num):
    """Every key row of the memo's number table must equal the computed value at the decimals shown; the table must
    hold every key in REQUIRED. Returns a list of problems (empty = pass)."""
    m = TABLE.search(memo_text)
    if not m:
        return ["no numbers table (<!-- numbers:begin --> ... <!-- numbers:end -->) in the memo"]
    rows = ROW.findall(m.group(1))
    problems, seen = [], set()
    for key, shown in rows:
        seen.add(key)
        if key not in num:
            problems.append(f"{key}: not computed")
            continue
        v = num[key]
        if shown == "none" or v is None:
            if not (shown == "none" and v is None):
                problems.append(f"{key}: memo {shown}, computed {v}")
            continue
        dec = len(shown.split(".")[1]) if "." in shown else 0
        if f"{v:.{dec}f}" != shown:
            problems.append(f"{key}: memo {shown}, computed {v:.{dec}f}")
    problems += [f"{k}: missing from the memo table" for k in REQUIRED if k not in seen]
    return problems


REQUIRED = ["n_m1", "z_m1", "z_m1_without_clust2", "rho_across", "s_k6", "s_k8", "power_k6_pub_50y",
            "power_k6_half_50y", "power_k6_pub_10y", "k_needed_half_50y", "gross_D1_no_crypto_10pct",
            "budget_max_D1_no_crypto_e2", "decay_2010_2016"]


# ------------------------------------------------------------------------------------------------ selftest
def selftest():
    """Planted faults must fail; the clean case must pass. Returns the number of faults that wrongly passed."""
    bad = 0

    def expect(name, ok_clean, ok_fault):
        nonlocal bad
        good = ok_clean and not ok_fault
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: clean {'passes' if ok_clean else 'FAILS'}, "
              f"fault {'is caught' if not ok_fault else 'PASSES'}")

    # 1. Formula properties, each against a mutated formula that must break it.
    def props(z_f, sk_f, pw_f, gb_f):
        return (abs(pw_f(z_f(98, 0.10) / math.sqrt(50), 50, z_f(98, 0.10)) - 0.5) < 1e-12   # delta*sqrt(T)=z -> 0.5
                and abs(sk_f(0.4, 9, 0.0) - 1.2) < 1e-12                                     # rho=0: S1*sqrt(K)
                and abs(sk_f(0.4, 9, 1.0) - 0.4) < 1e-12                                     # rho=1: S1
                and abs(z_f(1, 0.05) - 1.6448536) < 1e-6                                     # one-sided 5%
                and abs(gb_f(0.10, [0.10] * 4) - 2.0) < 1e-12)                               # 4 x 0.5 weights
    clean = props(z_bar, s_k, power, gross_book)
    mutants = {
        "power without sqrt(T)": (z_bar, s_k, lambda d, t, z: PHI.cdf(d * t - z), gross_book),
        "z two-sided": (lambda n, a: PHI.inv_cdf(1 - a / (2 * n)), s_k, power, gross_book),
        "S_K with K-1 dropped": (z_bar, lambda s, k, r: s * math.sqrt(k / (1 + k * r)), power, gross_book),
        "gross without 1/sqrt(K)": (z_bar, s_k, power, lambda b, s: b * sum(1 / x for x in s)),
    }
    for name, fs in mutants.items():
        expect(f"formula mutation: {name}", clean, props(*fs))

    # 2. The memo check against planted table faults.
    num = {k: 1.23456 for k in REQUIRED}
    num["k_needed_half_50y"] = None
    good = "<!-- numbers:begin -->\n" + "\n".join(
        f"| `{k}` | {'none' if v is None else f'{v:.3f}'} | x |" for k, v in num.items()) + "\n<!-- numbers:end -->"
    expect("memo check: one value changed", not check(good, num), not check(good.replace("1.235", "1.236", 1), num))
    expect("memo check: a required row dropped", not check(good, num),
           not check(re.sub(r"^\| `z_m1` .*\n", "", good, flags=re.M), num))
    expect("memo check: none shown as a number", not check(good, num), not check(good.replace("none", "12"), num))
    expect("memo check: table markers removed", not check(good, num), not check(good.replace("numbers:begin", "x"), num))

    # 3. Price contracts: a missing month and a short month must be input defects.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = (DATA / "SP500.csv").read_text().splitlines()
        (td / "a.csv").write_text("\n".join(r for r in src if not r.startswith("2025-06")))
        try:
            month_ends_fred(td / "a.csv")
            caught = False
        except InputDefect:
            caught = True
        expect("FRED contract: June 2025 removed", bool(month_ends_fred(DATA / "SP500.csv")), not caught)
        (td / "binance").mkdir()
        for z in (DATA / "binance").glob("BTCUSDT-*.zip"):
            (td / "binance" / z.name).write_bytes(z.read_bytes())
        victim = td / "binance" / "BTCUSDT-1d-2024-02.zip"
        with zipfile.ZipFile(victim) as zf:
            name, lines = zf.namelist()[0], zf.read(zf.namelist()[0]).decode().splitlines()
        with zipfile.ZipFile(victim, "w") as zf:
            zf.writestr(name, "\n".join(lines[:-1]))
        try:
            month_ends_binance(td / "binance", "BTCUSDT")
            caught = False
        except InputDefect:
            caught = True
        expect("Binance contract: last day of Feb 2024 removed",
               bool(month_ends_binance(DATA / "binance", "BTCUSDT")), not caught)
    return bad


def main(argv):
    if "--selftest" in argv:
        bad = selftest()
        print(f"selftest: {bad} planted fault(s) passed" if bad else "selftest: every planted fault was caught")
        return 1 if bad else 0
    inp = json.loads(INPUTS.read_text())
    vols = price_vols()
    num = compute(inp, vols)
    if "--check" in argv:
        problems = check(MEMO.read_text(), num)
        for p in problems:
            print("MISMATCH", p)
        print(f"check: {len(problems)} mismatch(es)" if problems else "check: memo table matches memo_numbers.json")
        return 1 if problems else 0
    OUT.write_text(json.dumps({"inputs_sha256": sha256(INPUTS), "vol_inputs": vols, "numbers": num}, indent=1) + "\n")
    for k, v in num.items():
        print(f"{k:38s} {v if v is None or isinstance(v, int) else round(v, 4)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

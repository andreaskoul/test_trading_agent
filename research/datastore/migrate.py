"""One-time migration of the worktree caches into the store (owner, 2026-12-01: "go"). Sequential; each dataset is
put, remote-verified and its staging removed. Nothing local is deleted here. Re-running skips datasets already in the
catalog. Log: ~/.fund-data/migrate.log."""
import os
import shutil
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store as S  # noqa: E402

W = "/Users/apollogodofthesun/test_trading_agent/.claude/worktrees"
M = "/Users/apollogodofthesun/test_trading_agent/.cache"
# (dataset id, source dir, source description, licence note, studies)
ITEMS = [
    ("exposure", f"{W}/postmortem/.cache/exposure", "CRSP/Ken French/Yahoo exposure-study inputs", "research use", "exposure, halt"),
    ("capital", f"{W}/sharpe-cap/.cache/capital", "capital-core study inputs", "research use", "capital core"),
    ("e2verify", f"{W}/e2-verify/.cache/e2verify", "E2 verification inputs", "research use", "family E"),
    ("eventrisk", f"{W}/riskfield/.cache/eventrisk", "event-risk study inputs", "research use", "event risk"),
    ("sharpe", f"{W}/riskfield/.cache/sharpe", "adaptive-core inputs (Ken French daily)", "research use", "adaptive core"),
    ("xasset-proxy", f"{W}/xasset-proxy/.cache/xasset-proxy", "cross-asset proxy series", "research use", "cross-asset"),
    ("etf-coverage", f"{W}/etf-prereg/.cache/etf-coverage", "Yahoo ETF daily (coverage gate)", "research use", "ETF studies"),
    ("trendspider", f"{W}/bridge-cse_019mcjbN9fJynJzU8BymrTH2/.cache/trendspider", "SSO/SPY bars", "Alpaca SIP: private", "TrendSpider critique"),
    ("xasset-checks", f"{W}/xasset-prep/.cache/xasset-checks", "cross-asset check inputs", "research use", "cross-asset"),
    ("tree-riskfield", f"{W}/riskfield/.cache/tree", "tree-search subset used by risk field", "research use", "risk field"),
    ("regime", f"{W}/regime/.cache/regime", "regime-study inputs (Ken French, international)", "research use", "regime"),
    ("xasset-indep", f"{M}/xasset-indep", "cross-asset independence inputs", "research use", "cross-asset"),
    ("quant_trials", f"{W}/quant-tf/.cache/quant_trials", "quant-trials panels", "research use", "quant trials"),
    ("p8", f"{W}/bridge-cse_019mcjbKCjkxWjxJxaR8xan9/.cache/p8",
     "P8: SEC EDGAR filings/submissions, events, Alpaca closes, Finnhub, Gemini embeddings", "SEC public; Alpaca SIP: private",
     "P8 family H/E, hard news"),
    ("riskfield", f"{W}/riskfield/.cache/riskfield", "risk-field panels (bars, insiders, FINRA)", "Alpaca SIP: private", "risk field"),
    ("xasset-free", f"{W}/xasset-free/.cache/xasset-free", "cross-asset free data", "research use", "cross-asset"),
    ("volforecast", f"{W}/volforecast/.cache/volforecast", "Binance, indices, Alpaca 5/15-min bars, EDGAR 2.02", "Alpaca SIP: private", "volatility"),
    ("sentiment", f"{W}/volforecast/.cache/sentiment", "proxies, GDELT, StockTwits, CryptoCompare/Yahoo headlines, scores, embeddings",
     "CryptoCompare CC-BY-NC; private", "sentiment, text, e-means"),
    ("tree", f"{W}/tree-search/.cache/tree", "tree-search dev/holdout panels, predictions, broad universe, 2026", "Alpaca SIP: private", "tree search"),
]


def main():
    log = open(os.path.expanduser("~/.fund-data/migrate.log"), "a")
    done = S.catalog()["datasets"]
    for ds, src, desc, lic, studies in ITEMS:
        if ds in done:
            print(f"{ds}: already in catalog, skipped", flush=True)
            continue
        if not os.path.isdir(src) or os.path.islink(src):
            print(f"{ds}: {src} missing or a symlink, skipped", flush=True)
            continue
        try:
            st = S.put(ds, src, desc, lic, studies)
            bad = S.verify(ds, st)
            shutil.rmtree(st, ignore_errors=True)
            msg = f"{ds}: {'VERIFIED' if not bad else 'MISMATCH ' + str(bad[:3])}"
        except Exception as e:                                                  # noqa: BLE001
            shutil.rmtree(os.path.join(S.STAGE, ds), ignore_errors=True)
            msg = f"{ds}: FAILED {e!r}\n{traceback.format_exc()[-800:]}"
        print(msg, flush=True)
        log.write(msg + "\n")
        log.flush()


if __name__ == "__main__":
    main()

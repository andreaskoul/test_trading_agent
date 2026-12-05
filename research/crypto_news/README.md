# Crypto headline geometry (research only)

Plan: `reports/research/crypto_news/PREREG_crypto_news.md` (DRAFT, awaiting owner sign-off; not locked).
Nothing under `fund/` reads this folder.

Data live outside the repository, in `$CRYPTO_DATA` (default `~/crypto_data`); they go to the private Hub store
`apollonas/fund-research-store` as dataset `crypto_news` (README of `research/datastore`, branch
`research/volforecast-20261128`).

| Step | Command | Output |
|---|---|---|
| Market data | `python -I research/crypto_news/fetch_binance.py` | `binance/…` zips checked against Binance's sha256, `binance_manifest.json` |
| News | see "Sources" below (one-time downloads) | `raw/<archive>/…` |
| News check | `python -I research/crypto_news/news_check.py` | `reports/research/crypto_news/NEWS_CHECK.md` |
| Market check | `python -I research/crypto_news/binance_load.py` | `reports/research/crypto_news/BINANCE_CHECK.md` |

Sources (exact files):
* CryptoVision, Mendeley `wvjjxr8bxx` v2, "Raw CryptoVision Dataset.csv" → `raw/cryptovision/raw.csv` (CC BY 4.0)
* `maryamfakhari/crypto-news-coindesk-2020-2025` → `raw/cryptocompare/` (CC-BY-NC; private store only)
* `katelabs/crypto-news-scored` headlines and hourly prices → `raw/katelabs/` (CC-BY-NC; private store only)
* `github.com/soheilrahsaz/cryptoNewsDataset` commit a3cac04 → `raw/cryptopanic/` (CC0; RAR, needs an extractor)

Still to build, after sign-off: FinLang embeddings, the A1–A3 features, the market base, the models and the
contract tests. They need torch, sentence-transformers, python-igraph, leidenalg, umap-learn, scikit-learn and
lightgbm.

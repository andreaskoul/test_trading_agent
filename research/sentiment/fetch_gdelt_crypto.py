"""Fetch only the registered GDELT query (PREREG_SENT.md §2: (bitcoin OR ethereum OR cryptocurrency)); the bitcoin
and ethereum queries in sent_data.GDELT_Q are not used by any registered feature."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sent_data as SD  # noqa: E402

SD.GDELT_Q = {"crypto": SD.GDELT_Q["crypto"]}
m = SD.man()
SD.f_gdelt(m)
SD.save(m)
have = [k for k in m["files"] if k.startswith("gdelt/crypto_")]
print(f"crypto query files: {len(have)} / 20")

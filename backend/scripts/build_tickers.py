"""Build content/tickers.csv from the public symbol list (checklist 2.2).

One-off maintenance script, run by the owner, not by the app. It downloads
the list of listed symbols from the Vietcap public price-board API (the same
source vnstock uses), keeps common stocks on HOSE, HNX and UPCoM, and writes
ticker, exchange, company_name, website.

`website` is not in the listing. Values already present in the existing CSV
are kept; new tickers get an empty website (filled by hand for the tickers
the demo uses).

Usage (from the repo root):
    python3 backend/scripts/build_tickers.py              # download and write
    python3 backend/scripts/build_tickers.py --input f.json  # use a saved copy
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://trading.vietcap.com.vn/api/price/symbols/getAll"
HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://trading.vietcap.com.vn/",
    "Origin": "https://trading.vietcap.com.vn",
}
BOARDS = {"HSX": "HOSE", "HOSE": "HOSE", "HNX": "HNX", "UPCOM": "UPCOM"}
OUT = Path(__file__).resolve().parents[1] / "content" / "tickers.csv"
FIELDS = ["ticker", "exchange", "company_name", "website"]


def load(input_path: str | None) -> list[dict]:
    if input_path:
        return json.loads(Path(input_path).read_text(encoding="utf-8"))
    req = urllib.request.Request(URL, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def existing_websites() -> dict[str, str]:
    if not OUT.exists():
        return {}
    with OUT.open(encoding="utf-8", newline="") as f:
        return {r["ticker"]: r["website"] for r in csv.DictReader(f) if r.get("website")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="saved JSON response instead of downloading")
    args = ap.parse_args()

    raw = load(args.input)
    if not isinstance(raw, list) or not raw or "symbol" not in raw[0]:
        print("Unexpected response shape:", str(raw)[:300], file=sys.stderr)
        return 1

    websites = existing_websites()
    rows = {}
    for item in raw:
        exchange = BOARDS.get(str(item.get("board", "")).upper())
        symbol = str(item.get("symbol", "")).strip().upper()
        if not exchange or item.get("type") != "STOCK" or not symbol.isalnum():
            continue
        name = (item.get("organName") or item.get("organShortName") or "").strip()
        rows[symbol] = {
            "ticker": symbol,
            "exchange": exchange,
            "company_name": " ".join(name.split()),
            "website": websites.get(symbol, ""),
        }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: r["ticker"]))

    counts: dict[str, int] = {}
    for r in rows.values():
        counts[r["exchange"]] = counts.get(r["exchange"], 0) + 1
    print(f"wrote {len(rows)} tickers to {OUT}: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

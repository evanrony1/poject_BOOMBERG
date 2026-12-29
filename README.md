# Boomberg

A keyboard-first financial market terminal built in Python with [Textual](https://github.com/Textualize/textual), `yfinance`, and local SQLite caching.

Inspired by classic institutional terminals, **Boomberg** delivers fast ticker lookups, fundamental snapshots, 30-day trend sparklines, and OHLCV historical tables directly inside your terminal—no browser or paid API keys required.

![Boomberg Screenshot](screenshot.svg)
<!-- Replace docs/screenshot.png with a real screenshot or GIF of your terminal running ASML.AS or BTC-USD -->

---

## Features

- **Keyboard-driven TUI:** Built with Textual for a responsive, monospace dark-mode interface.
- **Non-blocking data fetching:** Runs Yahoo Finance API calls in background worker threads so the UI never freezes.
- **SQLite cache-aside layer:** Persists fetched market data locally in WAL mode (`market_cache.db`) with a configurable 5-minute TTL to keep repeated lookups instant and avoid rate limits.
- **Force refresh on demand:** Bypass the local cache anytime with `r`.
- **Global market support:** Works with US equities (`AAPL`), European stocks (`ASML.AS`, `SHEL.L`), Indian NSE equities (`RELIANCE.NS`), crypto (`BTC-USD`), forex (`USDINR=X`), and futures (`GC=F`, `CL=F`).

---

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `/` | Focus the ticker command bar |
| `Enter` | Fetch quote, fundamentals, sparkline, and 30-day history |
| `r` | Force refresh current ticker (bypass SQLite cache) |
| `q` | Quit Boomberg |

---

## Installation & Usage

Requires **Python 3.12+** (recommended for clean dependency compatibility).

```powershell
# 1. Clone the repository
git clone [https://github.com/](https://github.com/)<your-username>/boomberg.git
cd boomberg

# 2. Create and activate a virtual environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 4. Run Boomberg
python app.py
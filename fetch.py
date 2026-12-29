import sys
import json
import yfinance as yf


def fetch_ticker_data(symbol: str, period: str = "1mo") -> dict:
    """Fetch quote overview, fundamentals, and recent OHLCV history for a ticker."""
    symbol = symbol.strip().upper()
    ticker = yf.Ticker(symbol)

    # Fetch metadata / fundamentals
    info = ticker.info or {}

    # Guard against invalid tickers where Yahoo returns minimal/empty dicts
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    if price is None and not info.get("shortName"):
        raise ValueError(f"No market data found for ticker '{symbol}'.")

    # Fetch historical daily bars
    hist = ticker.history(period=period, interval="1d")
    history_records = []
    if not hist.empty:
        for date, row in hist.iterrows():
            history_records.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"]),
            })

    return {
        "symbol": symbol,
        "name": info.get("shortName", "N/A"),
        "exchange": info.get("exchange", "N/A"),
        "currency": info.get("currency", "N/A"),
        "price": price,
        "previous_close": info.get("previousClose"),
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
        "history_days": len(history_records),
        "history": history_records,
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: python fetch.py <TICKER> [PERIOD]")
        print("Example: python fetch.py AAPL 1mo")
        sys.exit(1)

    symbol = sys.argv[1]
    period = sys.argv[2] if len(sys.argv) >= 3 else "1mo"

    try:
        data = fetch_ticker_data(symbol, period)
        print(json.dumps(data, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
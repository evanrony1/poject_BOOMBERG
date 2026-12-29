from textual import work
from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import Header, Footer, Input, Static, Sparkline, DataTable

from cache import init_db, get_cached_ticker, set_cached_ticker
from fetch import fetch_ticker_data


def format_market_cap(value: int | float | None) -> str:
    if value is None:
        return "N/A"
    if value >= 1e12:
        return f"${value / 1e12:.2f}T"
    if value >= 1e9:
        return f"${value / 1e9:.2f}B"
    if value >= 1e6:
        return f"${value / 1e6:.2f}M"
    return f"${value:,.0f}"


def format_num(value: float | None, decimals: int = 2) -> str:
    if value is None:
        return "N/A"
    return f"{value:,.{decimals}f}"


class BoombergLiteApp(App):
    """A keyboard-first financial terminal built with Textual and SQLite caching."""

    TITLE = "BOOMBERG-TERMINAL"
    CSS = """
    Screen {
        background: #0a0a0a;
        color: #f0f0f0;
    }

    #command-bar {
        dock: top;
        margin: 1 2 0 2;
        border: solid #ff9900;
        background: #141414;
    }

    #main-panel {
        padding: 1 2;
    }

    #status-line {
        height: 1;
        margin-bottom: 1;
        color: #ff9900;
    }

    #overview {
        border: solid #333333;
        background: #111111;
        padding: 1 2;
        margin-bottom: 1;
    }

    #spark-label {
        color: #aaaaaa;
        margin-top: 1;
    }

    #price-sparkline {
        height: 3;
        margin-bottom: 1;
    }

    #history-table {
        height: 1fr;
        border: solid #333333;
        background: #111111;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("/", "focus_command", "Command Bar"),
        ("r", "refresh_ticker", "Force Refresh"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.current_symbol: str | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Input(
            placeholder="Enter ticker + Enter (e.g. AAPL, RELIANCE.NS, MSFT)",
            id="command-bar",
        )
        with Vertical(id="main-panel"):
            yield Static(
                "Ready. Press '/' for command bar, 'r' to force refresh.",
                id="status-line",
            )
            yield Static("No ticker loaded yet.", id="overview")
            yield Static("30-Day Closing Price Trend", id="spark-label")
            yield Sparkline([], id="price-sparkline", summary_function=max)
            yield DataTable(id="history-table")
        yield Footer()

    def on_mount(self) -> None:
        init_db()
        table = self.query_one("#history-table", DataTable)
        table.add_columns("Date", "Open", "High", "Low", "Close", "Volume")
        table.cursor_type = "row"
        self.query_one("#command-bar", Input).focus()

    def action_focus_command(self) -> None:
        self.query_one("#command-bar", Input).focus()

    def action_refresh_ticker(self) -> None:
        if not self.current_symbol:
            self.query_one("#status-line", Static).update(
                "[yellow]Load a ticker first before refreshing.[/yellow]"
            )
            return
        self.query_one("#status-line", Static).update(
            f"Force refreshing {self.current_symbol}..."
        )
        self.load_ticker(self.current_symbol, force_refresh=True)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        symbol = event.value.strip().upper()
        if not symbol:
            return
        self.current_symbol = symbol
        self.query_one("#status-line", Static).update(f"Fetching {symbol}...")
        self.load_ticker(symbol, force_refresh=False)

    @work(exclusive=True, thread=True)
    def load_ticker(self, symbol: str, force_refresh: bool = False) -> None:
        try:
            if not force_refresh:
                cached = get_cached_ticker(symbol)
                if cached is not None:
                    self.call_from_thread(self.update_ui, cached, True)
                    return

            data = fetch_ticker_data(symbol, period="1mo")
            set_cached_ticker(symbol, data)
            self.call_from_thread(self.update_ui, data, False)
        except Exception as exc:
            self.call_from_thread(self.show_error, symbol, str(exc))

    def show_error(self, symbol: str, message: str) -> None:
        self.query_one("#status-line", Static).update(
            f"[red]ERROR ({symbol}): {message}[/red]"
        )

    def update_ui(self, data: dict, from_cache: bool = False) -> None:
        price = data.get("price")
        prev = data.get("previous_close")
        change_str = "N/A"
        if price is not None and prev:
            diff = price - prev
            pct = (diff / prev) * 100
            color = "green" if diff >= 0 else "red"
            sign = "+" if diff >= 0 else ""
            change_str = f"[{color}]{sign}{diff:.2f} ({sign}{pct:.2f}%)[/{color}]"

        overview_text = (
            f"[bold #ff9900]{data['symbol']}[/bold #ff9900]  |  {data['name']}  ({data['exchange']})\n"
            f"[bold]Price:[/bold] {format_num(price)} {data['currency']}   "
            f"[bold]Change:[/bold] {change_str}\n"
            f"[bold]Market Cap:[/bold] {format_market_cap(data.get('market_cap'))}   "
            f"[bold]P/E (TTM):[/bold] {format_num(data.get('pe_ratio'))}   "
            f"[bold]Fwd P/E:[/bold] {format_num(data.get('forward_pe'))}\n"
            f"[bold]52W Range:[/bold] {format_num(data.get('fifty_two_week_low'))} - {format_num(data.get('fifty_two_week_high'))}"
        )

        self.query_one("#overview", Static).update(overview_text)

        # Update Sparkline
        history = data.get("history", [])
        closes = [row["close"] for row in history]
        self.query_one("#price-sparkline", Sparkline).data = closes

        # Update DataTable (most recent date first)
        table = self.query_one("#history-table", DataTable)
        table.clear()
        for row in reversed(history):
            table.add_row(
                row["date"],
                f"{row['open']:,.2f}",
                f"{row['high']:,.2f}",
                f"{row['low']:,.2f}",
                f"{row['close']:,.2f}",
                f"{row['volume']:,}",
            )

        source_tag = (
            "[cyan]CACHE HIT[/cyan]" if from_cache else "[green]LIVE FETCH[/green]"
        )
        self.query_one("#status-line", Static).update(
            f"{source_tag} — Loaded {data['symbol']} ({len(history)} trading days)"
        )


if __name__ == "__main__":
    app = BoombergLiteApp()
    app.run()
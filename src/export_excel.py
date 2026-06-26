"""
export_excel.py
---------------
Builds the finance-style Excel workbook: outputs/bank_macro_dashboard.xlsx.

We use XlsxWriter (via pandas' ExcelWriter) because it lets us add the polish
recruiters notice: a bold title, clean headers, frozen panes, auto-filters,
sensible column widths, percentage formatting, conditional formatting (green for
positive / red for negative), a summary metrics table, a key findings section,
and charts embedded on the Dashboard sheet.

Sheets created:
  Dashboard, Summary Metrics, Daily Prices, Daily Returns, Monthly Returns,
  Drawdowns, Macro Data, Regime Analysis, Key Findings
"""

import os
import pandas as pd

from fetch_data import BANKS


# Columns (by name) that should be shown as percentages on each sheet.
PERCENT_COLS_SUMMARY = [
    "Cumulative Return", "Annualized Return", "Annualized Volatility",
    "Max Drawdown", "Best Month", "Worst Month",
]
NUMBER_COLS_SUMMARY = ["Beta vs SPY", "Correlation with SPY"]


def _make_formats(workbook):
    """Create and return a dictionary of reusable cell formats."""
    return {
        "title": workbook.add_format({
            "bold": True, "font_size": 20, "font_color": "#0d47a1",
        }),
        "subtitle": workbook.add_format({
            "italic": True, "font_size": 11, "font_color": "#555555",
        }),
        "section": workbook.add_format({
            "bold": True, "font_size": 13, "font_color": "#0d47a1",
            "bottom": 2, "border_color": "#0d47a1",
        }),
        "header": workbook.add_format({
            "bold": True, "font_color": "white", "bg_color": "#0d47a1",
            "border": 1, "align": "center", "valign": "vcenter",
            "text_wrap": True,
        }),
        "index": workbook.add_format({
            "bold": True, "bg_color": "#e3f2fd", "border": 1,
        }),
        "percent": workbook.add_format({"num_format": "0.00%", "border": 1}),
        "number": workbook.add_format({"num_format": "0.00", "border": 1}),
        "money": workbook.add_format({"num_format": "$#,##0.00", "border": 1}),
        "plain": workbook.add_format({"border": 1}),
        "text": workbook.add_format({"text_wrap": True, "valign": "top"}),
        "bullet": workbook.add_format({"text_wrap": True, "valign": "top", "font_size": 11}),
        "pos": workbook.add_format({"bg_color": "#c8e6c9", "font_color": "#1b5e20"}),
        "neg": workbook.add_format({"bg_color": "#ffcdd2", "font_color": "#b71c1c"}),
    }


def _write_df(writer, fmts, df, sheet_name, percent_cols=None, number_cols=None,
              money_all=False, index_label="Date", conditional=False,
              date_index=True):
    """
    Write a DataFrame to a sheet with consistent formatting:
      - bold colored header row
      - frozen top row + index column
      - auto-filter
      - per-column number formats (percent / number / money)
      - optional green/red conditional formatting on the data area
    """
    percent_cols = percent_cols or []
    number_cols = number_cols or []

    df = df.copy()
    # Format a date index nicely as YYYY-MM-DD text-free dates.
    if date_index and isinstance(df.index, pd.DatetimeIndex):
        df.index = df.index.strftime("%Y-%m-%d")

    df.to_excel(writer, sheet_name=sheet_name, startrow=0, index=True)
    ws = writer.sheets[sheet_name]
    workbook = writer.book

    n_rows, n_cols = df.shape

    # Re-write the header row with our styled header format.
    ws.write(0, 0, index_label, fmts["header"])
    for j, col in enumerate(df.columns):
        ws.write(0, j + 1, str(col), fmts["header"])

    # Index column width + style.
    ws.set_column(0, 0, 14)

    # Per-column widths and number formats.
    for j, col in enumerate(df.columns):
        col_idx = j + 1
        if money_all:
            fmt = fmts["money"]
        elif col in percent_cols:
            fmt = fmts["percent"]
        elif col in number_cols:
            fmt = fmts["number"]
        else:
            # Auto-detect: numeric columns get the plain number format.
            fmt = fmts["number"] if pd.api.types.is_numeric_dtype(df[col]) else fmts["plain"]
        width = max(12, min(22, len(str(col)) + 2))
        ws.set_column(col_idx, col_idx, width, fmt)

    # Freeze the header row and the index column.
    ws.freeze_panes(1, 1)
    # Auto-filter across the whole table.
    ws.autofilter(0, 0, n_rows, n_cols)

    # Green/red conditional formatting on the numeric data block.
    if conditional and n_rows > 0 and n_cols > 0:
        first_row, first_col = 1, 1
        last_row, last_col = n_rows, n_cols
        ws.conditional_format(first_row, first_col, last_row, last_col, {
            "type": "cell", "criteria": ">", "value": 0, "format": fmts["pos"],
        })
        ws.conditional_format(first_row, first_col, last_row, last_col, {
            "type": "cell", "criteria": "<", "value": 0, "format": fmts["neg"],
        })


def _write_dashboard(writer, fmts, summary, key_findings, charts, regime_tables):
    """Build the front Dashboard sheet: title, summary table, findings, charts."""
    workbook = writer.book
    ws = workbook.add_worksheet("Dashboard")
    writer.sheets["Dashboard"] = ws

    ws.hide_gridlines(2)
    ws.set_column(0, 0, 22)
    ws.set_column(1, 9, 14)

    # ---- Title block ----
    ws.write(0, 0, "Bank & Macro Risk Analysis", fmts["title"])
    ws.write(1, 0, "U.S. Bank Performance Across Interest Rate Environments",
             fmts["subtitle"])
    ws.write(2, 0, "Educational analysis - not investment advice.", fmts["subtitle"])

    # ---- Summary metrics table ----
    row = 4
    ws.write(row, 0, "Summary Metrics", fmts["section"])
    row += 1

    headers = ["Ticker"] + list(summary.columns)
    for j, h in enumerate(headers):
        ws.write(row, j, h, fmts["header"])
    row += 1

    start_data = row
    for ticker, data in summary.iterrows():
        ws.write(row, 0, ticker, fmts["index"])
        for j, col in enumerate(summary.columns):
            value = data[col]
            if col in PERCENT_COLS_SUMMARY:
                ws.write(row, j + 1, value, fmts["percent"])
            elif col in NUMBER_COLS_SUMMARY:
                ws.write(row, j + 1, value, fmts["number"])
            else:
                ws.write(row, j + 1, value, fmts["plain"])
        row += 1

    # Conditional formatting on the return-style columns of the summary table.
    last_col = len(summary.columns)
    ws.conditional_format(start_data, 1, row - 1, last_col, {
        "type": "cell", "criteria": "<", "value": 0, "format": fmts["neg"],
    })
    ws.conditional_format(start_data, 1, row - 1, last_col, {
        "type": "cell", "criteria": ">", "value": 0, "format": fmts["pos"],
    })

    # ---- Key findings ----
    row += 1
    ws.write(row, 0, "Key Findings", fmts["section"])
    row += 1
    for finding in key_findings:
        ws.write(row, 0, "- " + finding, fmts["bullet"])
        ws.set_row(row, 30)
        row += 1

    # ---- Embed charts ----
    row += 1
    ws.write(row, 0, "Charts", fmts["section"])
    row += 1

    # Place charts in two columns down the sheet.
    chart_order = [
        "cumulative_returns", "annualized_return", "annualized_volatility",
        "beta", "max_drawdown", "monthly_heatmap", "regime_rate_direction",
        "regime_rate_level", "regime_yield_curve", "macro_rates",
    ]
    col_positions = [0, 9]  # two columns of charts
    placed = 0
    chart_row = row
    for key in chart_order:
        path = charts.get(key)
        if not path or not os.path.exists(path):
            continue
        col = col_positions[placed % 2]
        ws.insert_image(chart_row, col, path,
                        {"x_scale": 0.62, "y_scale": 0.62})
        placed += 1
        if placed % 2 == 0:
            chart_row += 24  # move down after filling a row of 2 charts


def build_workbook(path, prices, daily_returns, monthly_returns, drawdowns,
                   macro, summary, regime_tables, key_findings, charts=None):
    """
    Create the full workbook at `path`. Robust to missing pieces: any None/empty
    input simply produces a small placeholder note instead of crashing.
    """
    charts = charts or {}
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        workbook = writer.book
        fmts = _make_formats(workbook)

        # 1) Dashboard (built manually, must be created via the writer's book).
        _write_dashboard(writer, fmts, summary, key_findings,
                         charts=charts, regime_tables=regime_tables)

        # 2) Summary Metrics
        _write_df(writer, fmts, summary.reset_index().set_index("Ticker"),
                  "Summary Metrics",
                  percent_cols=PERCENT_COLS_SUMMARY,
                  number_cols=NUMBER_COLS_SUMMARY,
                  index_label="Ticker", date_index=False)

        # 3) Daily Prices
        if prices is not None and not prices.empty:
            _write_df(writer, fmts, prices, "Daily Prices",
                      money_all=True, index_label="Date")

        # 4) Daily Returns
        if daily_returns is not None and not daily_returns.empty:
            _write_df(writer, fmts, daily_returns, "Daily Returns",
                      percent_cols=list(daily_returns.columns),
                      index_label="Date", conditional=True)

        # 5) Monthly Returns
        if monthly_returns is not None and not monthly_returns.empty:
            _write_df(writer, fmts, monthly_returns, "Monthly Returns",
                      percent_cols=list(monthly_returns.columns),
                      index_label="Date", conditional=True)

        # 6) Drawdowns
        if drawdowns is not None and not drawdowns.empty:
            _write_df(writer, fmts, drawdowns, "Drawdowns",
                      percent_cols=list(drawdowns.columns),
                      index_label="Date", conditional=True)

        # 7) Macro Data
        if macro is not None and not macro.empty:
            _write_df(writer, fmts, macro, "Macro Data", index_label="Date")

        # 8) Regime Analysis
        combined = regime_tables.get("Combined")
        if combined is not None and not combined.empty:
            # combined has its own integer index; write with text columns.
            value_cols = [c for c in combined.columns
                          if c not in ("Regime Type", "Regime")]
            _write_df(writer, fmts,
                      combined.set_index("Regime Type"),
                      "Regime Analysis",
                      percent_cols=value_cols,
                      index_label="Regime Type", date_index=False,
                      conditional=True)
        else:
            ws = workbook.add_worksheet("Regime Analysis")
            writer.sheets["Regime Analysis"] = ws
            ws.write(0, 0, "No regime analysis available (macro data missing).",
                     fmts["subtitle"])

        # 9) Key Findings
        ws = workbook.add_worksheet("Key Findings")
        writer.sheets["Key Findings"] = ws
        ws.set_column(0, 0, 110)
        ws.write(0, 0, "Key Findings", fmts["section"])
        for i, finding in enumerate(key_findings, start=2):
            ws.write(i, 0, f"{i-1}. {finding}", fmts["bullet"])
            ws.set_row(i, 30)

    print(f"[OK]   Excel workbook saved -> {path}")
    return path

"""
run_analysis.py
---------------
The single entry point for the whole project. Run it from the project root:

    python src/run_analysis.py

It orchestrates every step in order:
  1. Create output folders.
  2. Download (or load cached) stock prices and FRED macro data.
  3. Compute daily/monthly returns and drawdowns; save processed data.
  4. Compute summary risk/performance metrics.
  5. Build macro regime analysis.
  6. Write the markdown deliverables (and data-driven key findings).
  7. Generate all charts.
  8. Export the formatted Excel dashboard.

The whole thing is wrapped so a failure in one optional step (e.g. charts)
prints a clear message but still lets the rest finish where possible.
"""

import os
import sys

# Make the project root the working directory so that all the relative paths
# ("data/raw", "outputs/...") work no matter where the script is launched from.
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(ROOT)
# Ensure sibling modules in src/ are importable.
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import fetch_data
import metrics
import macro_analysis
import charts as charts_module
import export_excel
import write_outputs

PROCESSED_DIR = os.path.join("data", "processed")
EXCEL_PATH = os.path.join("outputs", "bank_macro_dashboard.xlsx")


def main(force_refresh=False):
    print("=" * 70)
    print(" Bank & Macro Risk Analysis - running full pipeline")
    print("=" * 70)

    # ---- Step 1 & 2: folders + data ----
    fetch_data.ensure_folders()
    prices, macro = fetch_data.load_or_fetch(force_refresh=force_refresh)

    if prices is None or prices.empty:
        print("\n[FATAL] No price data available. Cannot continue.")
        print("        Check your internet connection and re-run.")
        sys.exit(1)

    # ---- Step 3: returns, drawdowns, processed data ----
    print("\n[STEP] Computing returns and drawdowns...")
    daily_returns = metrics.compute_daily_returns(prices)
    monthly_returns = metrics.compute_monthly_returns(prices)
    drawdowns = metrics.compute_drawdown_series(prices)

    daily_returns.to_csv(os.path.join(PROCESSED_DIR, "daily_returns.csv"))
    monthly_returns.to_csv(os.path.join(PROCESSED_DIR, "monthly_returns.csv"))
    drawdowns.to_csv(os.path.join(PROCESSED_DIR, "drawdowns.csv"))
    if macro is not None and not macro.empty:
        macro.to_csv(os.path.join(PROCESSED_DIR, "macro_clean.csv"))
    print("[OK]   Saved processed data to data/processed/")

    # ---- Step 4: summary metrics ----
    print("\n[STEP] Computing summary metrics...")
    summary = metrics.compute_summary_metrics(prices, benchmark=fetch_data.BENCHMARK)
    summary.to_csv(os.path.join(PROCESSED_DIR, "summary_metrics.csv"))
    print(summary.round(3).to_string())

    # ---- Step 5: regime analysis ----
    print("\n[STEP] Building macro regime analysis...")
    regime_tables = macro_analysis.build_regime_analysis(monthly_returns, macro)
    if "Combined" in regime_tables:
        regime_tables["Combined"].to_csv(
            os.path.join(PROCESSED_DIR, "regime_analysis.csv"), index=False)
    if "_labeled_macro" in regime_tables:
        counts = macro_analysis.count_regime_months(regime_tables["_labeled_macro"])
        print("[INFO] Months per regime bucket:")
        for k, v in counts.items():
            print(f"       {k}: {v}")

    # ---- Step 6: markdown outputs + key findings ----
    print("\n[STEP] Writing markdown deliverables...")
    key_findings = write_outputs.write_all_outputs(summary, regime_tables, macro)

    # ---- Step 7: charts ----
    print("\n[STEP] Generating charts...")
    chart_paths = charts_module.make_all_charts(prices, summary, regime_tables, macro)

    # ---- Step 8: Excel dashboard ----
    print("\n[STEP] Exporting Excel dashboard...")
    try:
        export_excel.build_workbook(
            EXCEL_PATH,
            prices=prices,
            daily_returns=daily_returns,
            monthly_returns=monthly_returns,
            drawdowns=drawdowns,
            macro=macro,
            summary=summary,
            regime_tables=regime_tables,
            key_findings=key_findings,
            charts=chart_paths,
        )
    except Exception as exc:
        print(f"[ERROR] Excel export failed: {exc}")

    print("\n" + "=" * 70)
    print(" DONE. Check these first:")
    print(f"   - {EXCEL_PATH}")
    print("   - outputs/executive_summary.md")
    print("   - outputs/charts/ (PNG charts)")
    print("=" * 70)


if __name__ == "__main__":
    # Pass --refresh to force a fresh download instead of using cached CSVs.
    force = "--refresh" in sys.argv
    main(force_refresh=force)

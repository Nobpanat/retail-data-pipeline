from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any

from scripts.extract.postgres_to_gcs import run_extract
from scripts.load.gcs_to_bigquery import run_load
from scripts.simulate.generate_daily_transactions import run_simulation
from scripts.simulate.rules import DEFAULT_MAX_ORDER_COUNT, DEFAULT_MIN_ORDER_COUNT


def parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD format") from exc


def date_range(start_date: date, end_date: date):
    current_date = start_date
    while current_date <= end_date:
        yield current_date
        current_date += timedelta(days=1)


def log_progress(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def run_dbt_build(select: str | None) -> dict[str, Any]:
    command = ["dbt", "build", "--project-dir", "dbt", "--profiles-dir", "dbt"]
    if select:
        command.extend(["--select", select])

    log_progress(f"[dbt] Running: {' '.join(command)}")
    completed = subprocess.run(command, check=False)
    return {
        "command": " ".join(command),
        "return_code": completed.returncode,
        "status": "success" if completed.returncode == 0 else "failed",
    }


def rebuild_daily_pipeline(
    start_date: date,
    end_date: date,
    order_count: int | None,
    min_orders: int,
    max_orders: int,
    seed: int | None,
    replace: bool,
    chunk_size: int,
    include_snapshots: bool,
    skip_dbt: bool,
    dbt_select: str | None,
) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("--end-date must be greater than or equal to --start-date")

    total_days = (end_date - start_date).days + 1
    log_progress(
        f"[start] Rebuilding {total_days} daily batch(es) from "
        f"{start_date} to {end_date}"
    )

    daily_results = []
    for batch_number, business_date in enumerate(date_range(start_date, end_date), start=1):
        batch_started_at = time.perf_counter()
        log_progress(f"[{batch_number}/{total_days}] {business_date} simulation started")
        simulation = run_simulation(
            business_date=business_date,
            order_count=order_count,
            min_orders=min_orders,
            max_orders=max_orders,
            seed=seed,
            replace=replace,
        )
        log_progress(
            f"[{batch_number}/{total_days}] {business_date} simulation finished: "
            f"{simulation.get('orders', 0):,} orders"
        )

        log_progress(f"[{batch_number}/{total_days}] {business_date} extract to GCS started")
        extract = run_extract(
            extract_date=business_date,
            include_snapshots=include_snapshots,
            full_refresh=False,
            chunk_size=chunk_size,
        )
        extracted_rows = sum(table.get("rows", 0) for table in extract.get("tables", []))
        log_progress(
            f"[{batch_number}/{total_days}] {business_date} extract finished: "
            f"{len(extract.get('tables', []))} table(s), {extracted_rows:,} row(s)"
        )

        log_progress(f"[{batch_number}/{total_days}] {business_date} BigQuery load started")
        load = run_load(
            extract_date=business_date,
            extract_mode="daily",
        )
        loaded_rows = sum(table.get("loaded_rows", 0) for table in load.get("tables", []))
        log_progress(
            f"[{batch_number}/{total_days}] {business_date} BigQuery load finished: "
            f"{len(load.get('tables', []))} table(s), {loaded_rows:,} row(s)"
        )

        daily_results.append(
            {
                "date": business_date.isoformat(),
                "simulation": simulation,
                "manifest_uri": extract["manifest_uri"],
                "loaded_tables": load["tables"],
            }
        )
        elapsed_seconds = time.perf_counter() - batch_started_at
        log_progress(
            f"[{batch_number}/{total_days}] {business_date} done in "
            f"{elapsed_seconds:.1f}s"
        )

    if skip_dbt:
        dbt_result = None
        log_progress("[dbt] Skipped")
    else:
        dbt_result = run_dbt_build(dbt_select)
    if dbt_result and dbt_result["return_code"] != 0:
        raise RuntimeError(f"dbt build failed: {dbt_result['command']}")

    log_progress("[done] Daily range rebuild finished")
    return {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "replace": replace,
        "include_snapshots": include_snapshots,
        "chunk_size": chunk_size,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "daily_results": daily_results,
        "dbt": dbt_result,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Rebuild simulated daily pipeline batches for an inclusive date range. "
            "For each date, the script runs simulation, PostgreSQL to GCS extract, "
            "and GCS to BigQuery raw load. dbt build runs once at the end by default."
        )
    )
    parser.add_argument(
        "--start-date",
        required=True,
        type=parse_date,
        help="First business date to rebuild in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--end-date",
        required=True,
        type=parse_date,
        help="Last business date to rebuild in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--orders",
        type=int,
        default=None,
        help="Optional fixed order count for every date. Omit to use variable daily volume.",
    )
    parser.add_argument(
        "--min-orders",
        type=int,
        default=DEFAULT_MIN_ORDER_COUNT,
        help=(
            "Minimum daily orders when --orders is omitted. "
            f"Defaults to {DEFAULT_MIN_ORDER_COUNT}."
        ),
    )
    parser.add_argument(
        "--max-orders",
        type=int,
        default=DEFAULT_MAX_ORDER_COUNT,
        help=(
            "Maximum daily orders when --orders is omitted. "
            f"Defaults to {DEFAULT_MAX_ORDER_COUNT}."
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help=(
            "Optional fixed seed. Defaults to deterministic date-based seeds. "
            "Use carefully because one fixed seed applies to every date."
        ),
    )
    parser.add_argument(
        "--no-replace",
        dest="replace",
        action="store_false",
        help="Do not recreate existing simulated batches.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=100_000,
        help="Maximum rows per Parquet part file. Defaults to 100000.",
    )
    parser.add_argument(
        "--include-snapshots",
        action="store_true",
        help="Also extract small master-data snapshot tables for each daily date.",
    )
    parser.add_argument(
        "--skip-dbt",
        action="store_true",
        help="Skip the final dbt build.",
    )
    parser.add_argument(
        "--dbt-select",
        help="Optional dbt selector for the final dbt build, for example +obt_sales.",
    )
    parser.set_defaults(replace=True)
    args = parser.parse_args()

    result = rebuild_daily_pipeline(
        start_date=args.start_date,
        end_date=args.end_date,
        order_count=args.orders,
        min_orders=args.min_orders,
        max_orders=args.max_orders,
        seed=args.seed,
        replace=args.replace,
        chunk_size=args.chunk_size,
        include_snapshots=args.include_snapshots,
        skip_dbt=args.skip_dbt,
        dbt_select=args.dbt_select,
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

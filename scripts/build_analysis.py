#!/usr/bin/env python3
"""Build analysis_data.json and monthly_tickets_pivot.csv from an incident export CSV."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def parse_opened_at(value: str) -> datetime:
    value = value.strip()
    if not value:
        raise ValueError("empty opened_at")
    # ServiceNow exports: ISO Z, space-separated, or date-only
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(value.replace("Z", "").split("+")[0].rstrip("Z"), fmt)
        except ValueError:
            continue
    raise ValueError(f"unrecognized opened_at: {value!r}")


def month_key(dt: datetime) -> str:
    return f"{dt.year:04d}-{dt.month:02d}"


def load_rows(path: Path, opened_col: str, site_col: str) -> list[tuple[datetime, str]]:
    rows: list[tuple[datetime, str]] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise SystemExit(f"{path}: empty or missing header")
        if opened_col not in reader.fieldnames:
            raise SystemExit(
                f"{path}: missing column {opened_col!r}; have {reader.fieldnames}"
            )
        if site_col not in reader.fieldnames:
            raise SystemExit(
                f"{path}: missing column {site_col!r}; have {reader.fieldnames}"
            )
        for i, row in enumerate(reader, start=2):
            opened_raw = (row.get(opened_col) or "").strip()
            if not opened_raw:
                continue
            try:
                opened = parse_opened_at(opened_raw)
            except ValueError as e:
                raise SystemExit(f"{path}:{i}: {e}") from e
            site = (row.get(site_col) or "").strip() or "Unknown"
            rows.append((opened, site))
    return rows


def build_analysis(rows: list[tuple[datetime, str]]) -> dict:
    if not rows:
        raise SystemExit("no incident rows to aggregate")

    counts: dict[str, Counter[str]] = defaultdict(Counter)
    site_totals: Counter[str] = Counter()
    dates: list[datetime] = []

    for opened, site in rows:
        mk = month_key(opened)
        counts[mk][site] += 1
        site_totals[site] += 1
        dates.append(opened)

    months = sorted(counts.keys())
    sites = sorted({site for _, site in rows})

    monthly_by_site: dict[str, list[int]] = {}
    for site in sites:
        monthly_by_site[site] = [counts[m].get(site, 0) for m in months]

    monthly_total = [sum(counts[m].values()) for m in months]

    return {
        "total_tickets": len(rows),
        "date_min": min(dates).date().isoformat(),
        "date_max": max(dates).date().isoformat(),
        "months": months,
        "sites": sites,
        "monthly_by_site": monthly_by_site,
        "monthly_total": monthly_total,
        "site_totals": dict(sorted(site_totals.items(), key=lambda x: (-x[1], x[0]))),
    }


def write_pivot(path: Path, analysis: dict) -> None:
    months: list[str] = analysis["months"]
    sites: list[str] = analysis["sites"]
    monthly_by_site: dict[str, list[int]] = analysis["monthly_by_site"]

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        header = ["month", *sites, "Total"]
        writer.writerow(header)
        for i, m in enumerate(months):
            row = [m]
            row_total = 0
            for site in sites:
                v = monthly_by_site[site][i]
                row.append(v)
                row_total += v
            row.append(row_total)
            writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "export_csv",
        type=Path,
        help="Incident export CSV (must include opened_at and site/location columns)",
    )
    parser.add_argument(
        "--opened-col",
        default="opened_at",
        help="CSV column for incident opened timestamp (default: opened_at)",
    )
    parser.add_argument(
        "--site-col",
        default="site",
        help="CSV column for site/location label (default: site)",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=Path("analysis_data.json"),
        help="Output path for analysis JSON (default: analysis_data.json)",
    )
    parser.add_argument(
        "--csv-out",
        type=Path,
        default=Path("monthly_tickets_pivot.csv"),
        help="Output path for monthly pivot CSV (default: monthly_tickets_pivot.csv)",
    )
    args = parser.parse_args()

    if not args.export_csv.is_file():
        raise SystemExit(f"export file not found: {args.export_csv}")

    rows = load_rows(args.export_csv, args.opened_col, args.site_col)
    analysis = build_analysis(rows)

    args.json_out.write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    write_pivot(args.csv_out, analysis)

    print(
        f"Wrote {args.json_out} and {args.csv_out}: "
        f"{analysis['total_tickets']} tickets, "
        f"{len(analysis['sites'])} sites, "
        f"{len(analysis['months'])} months "
        f"({analysis['date_min']} .. {analysis['date_max']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
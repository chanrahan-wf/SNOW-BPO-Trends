#!/usr/bin/env python3
"""Cross-check analysis_data.json and monthly_tickets_pivot.csv."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    json_path = root / "analysis_data.json"
    csv_path = root / "monthly_tickets_pivot.csv"

    analysis = json.loads(json_path.read_text(encoding="utf-8"))
    months = analysis["months"]
    sites = analysis["sites"]
    monthly_by_site = analysis["monthly_by_site"]
    monthly_total = analysis["monthly_total"]

    if sum(monthly_total) != analysis["total_tickets"]:
        print(
            f"ERROR: sum(monthly_total)={sum(monthly_total)} "
            f"!= total_tickets={analysis['total_tickets']}",
            file=sys.stderr,
        )
        return 1

    site_sum = sum(analysis["site_totals"].values())
    if site_sum != analysis["total_tickets"]:
        print(
            f"ERROR: sum(site_totals)={site_sum} "
            f"!= total_tickets={analysis['total_tickets']}",
            file=sys.stderr,
        )
        return 1

    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        csv_months = []
        for row in reader:
            csv_months.append(row["month"])
            row_total = int(row["Total"])
            idx = months.index(row["month"])
            if row_total != monthly_total[idx]:
                print(
                    f"ERROR: {row['month']} CSV Total {row_total} "
                    f"!= JSON monthly_total {monthly_total[idx]}",
                    file=sys.stderr,
                )
                return 1
            for site in sites:
                expected = monthly_by_site[site][idx]
                actual = int(row[site])
                if actual != expected:
                    print(
                        f"ERROR: {row['month']} {site} CSV {actual} != JSON {expected}",
                        file=sys.stderr,
                    )
                    return 1

    if csv_months != months:
        print("ERROR: month order/count mismatch between CSV and JSON", file=sys.stderr)
        return 1

    print(
        f"OK: {analysis['total_tickets']} tickets, {len(sites)} sites, "
        f"{len(months)} months ({analysis['date_min']} .. {analysis['date_max']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
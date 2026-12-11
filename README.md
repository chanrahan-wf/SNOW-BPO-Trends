# SNOW-BPO-Trends

Site-level monthly counts of tech tickets entered by BPO teams, sourced from ServiceNow incident data.

## Artifacts

| File | Purpose |
| --- | --- |
| `analysis_data.json` | Aggregated series for charts and canvases |
| `monthly_tickets_pivot.csv` | Month × site pivot (spreadsheet-friendly) |

## Refresh data (local Cursor + ServiceNow MCP)

Cloud Agents **cannot** authenticate to Wayfair’s internal **Service-now-prod** MCP. Refresh on your laptop, then commit the two artifacts above.

Full steps: **[docs/local-snow-refresh.md](docs/local-snow-refresh.md)**

Quick rebuild after you have `data/incidents_export.csv`:

```bash
python3 scripts/build_analysis.py data/incidents_export.csv
python3 scripts/validate_analysis.py
```

## Development

- Python 3.12+ (stdlib only; no pip install required)
- `scripts/build_analysis.py` — export CSV → JSON + pivot
- `scripts/validate_analysis.py` — consistency checks
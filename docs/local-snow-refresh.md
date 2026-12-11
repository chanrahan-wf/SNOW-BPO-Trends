# Local ServiceNow refresh (Option A)

Use **Cursor on your laptop** with **Service-now-prod → Local → Connected** and Wayfair **VPN**. Cloud Agents cannot reach the internal ServiceNow MCP (`servicenow-mcp.prod.plat.internal.wayfair.io`); push refreshed files to git for cloud work.

Internal reference: [ServiceNow Access via BigQuery and MCP](https://wayfaircorp.atlassian.net/wiki/spaces/PLAT/pages/2160657251/ServiceNow+Access+via+BigQuery+and+MCP).

## Prerequisites

1. Wayfair VPN connected.
2. **Settings → Tools & MCP → Service-now-prod → Local** shows connected (tool count > 1).
3. Clone this repo and open it in Cursor.

## Step 1 — Export incidents to CSV

In **local** Agent chat (not Cloud Agent), paste a prompt like:

```text
Read-only ServiceNow export for BPO site-level tech ticket trends.

Goal: CSV file at data/incidents_export.csv in this repo with one row per incident.

Time range: opened_at from 2024-08-25 through today (or rolling last 24 months — keep the window consistent run to run).

Include incidents that represent tech tickets entered by BPO / site-backed support (same population as the existing analysis_data.json in this repo). If the MCP supports encoded queries, use the same filters you used for the prior two-year export; otherwise export opened_at, number, and the site/location field that maps to labels like JAM_SharedServices, IND_SharedServices, *_Remote, etc.

CSV columns (header row required):
- number
- opened_at  (ISO or ServiceNow display format)
- site       (human-readable site/location name; use "Unknown" when missing)

Do not update, assign, or close any records. Write only the CSV file, then confirm row count and date range.
```

Adjust the query with your team if column names differ. Common ServiceNow fields to map into `site`:

- `location.name` or `u_site` or `cmdb_ci.name` (whatever your export used originally)

Save the export as **`data/incidents_export.csv`**.

> `data/incidents_export.csv` is gitignored (can be large). Commit only `analysis_data.json` and `monthly_tickets_pivot.csv` after rebuild.

## Step 2 — Rebuild analysis artifacts

From the repo root:

```bash
python3 scripts/build_analysis.py data/incidents_export.csv \
  --opened-col opened_at \
  --site-col site
```

If your CSV uses different headers:

```bash
python3 scripts/build_analysis.py data/incidents_export.csv \
  --opened-col opened \
  --site-col location
```

## Step 3 — Validate

```bash
python3 scripts/validate_analysis.py
```

Compare totals to the previous commit if doing a incremental refresh (small drift is expected as new tickets arrive).

## Step 4 — Publish for Cloud Agents

```bash
git add analysis_data.json monthly_tickets_pivot.csv
git commit -m "Refresh BPO monthly ticket trends from ServiceNow export."
git push
```

Cloud Agents and environments use the committed JSON/CSV only; they do not need Service-now-prod MCP.

## Troubleshooting

| Issue | What to do |
| --- | --- |
| Local MCP works, **Default / Cloud** “failed to fetch” | Expected for internal Wayfair MCP; use Local for export only. |
| Missing columns in CSV | Re-export with `opened_at` and site; pass `--opened-col` / `--site-col`. |
| Row count far below `analysis_data.json` | Widen date filter or align SN query with original export rules. |
| MCP 403 / empty | VPN, ServiceNow MCP KB access, re-auth Local only. |

Support: `#et-servicenow-forum`, `#plats-ai-mcp`.
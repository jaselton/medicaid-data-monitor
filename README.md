# Medicaid Data Monitor

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="launch-still.webp">
  <img src="launch.webp" width="100%" alt="Medicaid Data Monitor. Watch for source revisions.">
</picture>


Daily monitoring script for HHS/CMS Medicaid data source revisions. Detects when federal healthcare datasets are updated and alerts downstream systems.

## Data Sources Monitored

| Source | Endpoint | What It Tracks |
|--------|----------|----------------|
| **HHS Open Data** | opendata.hhs.gov | DOGE HHS Medicaid Provider Spending dataset |
| **data.medicaid.gov** | CMS metastore API | All CMS Medicaid datasets (545+) |
| **NPPES** | npiregistry.cms.hhs.gov | National Provider registry availability |
| **Medicaid Open Data** | medicaidopendata.org | Third-party provider spending aggregator |

## Usage

```bash
# Run manually
./medicaid-data-monitor.sh

# Add to cron (daily at 6 AM)
0 6 * * * /path/to/medicaid-data-monitor.sh
```

## Optional Wayback history

Use archive-only mode to check the public CMS or HHS catalog at the Internet Archive. It skips the normal checks and never opens or updates the monitor baseline. The existing command needs no new packages.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-archive.txt
mkdir -p archive-reports
./medicaid-data-monitor.sh --archive-only cms --out archive-reports/cms.json
./medicaid-data-monitor.sh --archive-only hhs --out archive-reports/hhs.json
python -m unittest test_archive_history test_monitor
```

Use a new output filename for each run. The [Wayback client](https://github.com/edgi-govdata-archiving/wayback) requests up to ten recent successful index entries for the selected catalog endpoint. Only exact URL matches are retained. This mode sends the fixed catalog URL to the Internet Archive. It does not submit files, individual provider queries or custom URLs.

A capture is evidence of an archived response. A changed digest alone cannot establish a dataset revision. An empty result means no qualifying entry was returned. Lookup failures exit nonzero without writing a report. The stored metadata includes replay links, timestamps and index digests.

## Output

- Compares current state against stored baselines
- Reports number of changes detected
- Updates baseline file for next comparison

## Requirements

- bash, curl, python3
- No API keys required (all public endpoints)

## License

MIT

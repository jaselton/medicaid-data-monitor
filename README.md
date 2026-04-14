# Medicaid Data Monitor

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

## Output

- Compares current state against stored baselines
- Reports number of changes detected
- Updates baseline file for next comparison

## Requirements

- bash, curl, python3
- No API keys required (all public endpoints)

## License

MIT

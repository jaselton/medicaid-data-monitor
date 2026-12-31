#!/bin/bash
# Medicaid Data Source Monitor
# Checks HHS/CMS data endpoints for updates since last check
# Outputs JSON with changed datasets for downstream processing

# Archive inspection must never initialize or advance the normal baseline.
if [ "${1:-}" = "--archive-only" ]; then
  shift
  exec python3 "$(dirname "$0")/archive_history.py" "$@"
fi

BASELINE_FILE="$HOME/.openclaw/workspace/ops/medicaid-data-baselines.json"
REPORT_FILE="/tmp/medicaid-data-check-$(date +%Y%m%d-%H%M%S).json"

# Ensure baseline dir exists
mkdir -p "$(dirname "$BASELINE_FILE")"

# Initialize baseline if missing
if [ ! -f "$BASELINE_FILE" ]; then
  echo '{"last_check":"never","sources":{}}' > "$BASELINE_FILE"
fi

echo "=== Medicaid Data Source Monitor ==="
echo "Checking at: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""

CHANGES=0

# 1. Check opendata.hhs.gov (DOGE HHS dataset) - HTTP Last-Modified header
echo "--- opendata.hhs.gov ---"
HHS_LAST_MOD=$(curl -sI "https://opendata.hhs.gov/api/v1/datasets" 2>/dev/null | grep -i "last-modified" | sed 's/last-modified: //i' | tr -d '\r')
echo "Last-Modified: $HHS_LAST_MOD"

HHS_BASELINE=$(python3 -c "import json; d=json.load(open('$BASELINE_FILE')); print(d.get('sources',{}).get('opendata_hhs_gov',{}).get('last_modified','unknown'))" 2>/dev/null)
if [ "$HHS_LAST_MOD" != "$HHS_BASELINE" ] && [ -n "$HHS_LAST_MOD" ]; then
  echo "CHANGED (was: $HHS_BASELINE)"
  CHANGES=$((CHANGES + 1))
else
  echo "No change"
fi

# 2. Check data.medicaid.gov metastore for recently modified datasets
echo ""
echo "--- data.medicaid.gov ---"
MEDICAID_RECENT=$(curl -s "https://data.medicaid.gov/api/1/metastore/schemas/dataset/items" 2>/dev/null | python3 -c "
import sys, json
from datetime import datetime, timedelta
data = json.load(sys.stdin)
cutoff = (datetime.utcnow() - timedelta(days=7)).isoformat()
recent = []
for d in data:
    mod = d.get('modified', '')
    title = d.get('title', '')
    if mod > cutoff:
        recent.append({'title': title, 'modified': mod, 'id': d.get('identifier', '')})
recent.sort(key=lambda x: x['modified'], reverse=True)
for r in recent[:10]:
    print(f'  {r[\"modified\"][:10]} | {r[\"title\"]}')
print(f'TOTAL_RECENT={len(recent)}')
" 2>/dev/null)
echo "$MEDICAID_RECENT"

# 3. Check NPPES weekly dissemination
echo ""
echo "--- NPPES ---"
NPPES_MOD=$(curl -sI "https://npiregistry.cms.hhs.gov/api/?version=2.1&number=1508025370" 2>/dev/null | grep -i "date:" | head -1 | sed 's/date: //i' | tr -d '\r')
echo "API response date: $NPPES_MOD"

# 4. Check medicaidopendata.org (third-party aggregator)
echo ""
echo "--- medicaidopendata.org ---"
MOD_STATUS=$(curl -sI "https://www.medicaidopendata.org" 2>/dev/null | head -1)
echo "Status: $MOD_STATUS"

# Update baseline
python3 -c "
import json
from datetime import datetime
baseline = json.load(open('$BASELINE_FILE'))
baseline['last_check'] = datetime.utcnow().isoformat() + 'Z'
baseline['sources']['opendata_hhs_gov'] = {'last_modified': '$HHS_LAST_MOD', 'checked': baseline['last_check']}
json.dump(baseline, open('$BASELINE_FILE', 'w'), indent=2)
" 2>/dev/null

echo ""
echo "=== CHANGES DETECTED: $CHANGES ==="
echo "Baseline updated: $BASELINE_FILE"

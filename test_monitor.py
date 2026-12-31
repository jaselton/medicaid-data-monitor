"""Run the shell entry point with simulated HTTP responses and an isolated home."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("medicaid-data-monitor.sh")


class MonitorTests(unittest.TestCase):
    def test_archive_mode_never_touches_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            env = dict(os.environ, HOME=d, PATH=str(Path(sys.executable).parent)+":"+os.environ["PATH"])
            curl = home / "curl"
            curl.write_text('#!/bin/bash\necho called >> "$HOME/request.log"\n')
            curl.chmod(0o700)
            env["PATH"] = d + ":" + env["PATH"]
            run = subprocess.run(["bash", str(SCRIPT), "--archive-only", "--help"],
                                 env=env, text=True, capture_output=True, check=True)
            self.assertIn("cms", run.stdout)
            self.assertFalse((home/".openclaw").exists())
            self.assertFalse((home/"request.log").exists())

    def test_repeat_check(self):
        with tempfile.TemporaryDirectory() as d:
            curl = Path(d)/"curl"
            curl.write_text("""#!/bin/bash
case "$*" in
 *opendata.hhs.gov*) echo "last-modified: Tue, 01 Jan 2030 00:00:00 GMT" ;;
 *data.medicaid.gov*) echo '[]' ;;
 *npiregistry.cms.hhs.gov*) echo 'date: Wed, 02 Jan 2030 00:00:00 GMT' ;;
 *medicaidopendata.org*) echo 'HTTP/2 200' ;;
esac
""")
            curl.chmod(0o700)
            for count in (1, 0):
                run = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                                     env=dict(os.environ, HOME=d, PATH=d+":"+os.environ["PATH"]), check=True)
                self.assertIn(f"CHANGES DETECTED: {count} ", run.stdout)
                self.assertIn("TOTAL_RECENT=0", run.stdout)

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from importlib.util import find_spec
from archive_history import CATALOGS, lookup, main


@unittest.skipUnless(find_spec("wayback"), "requires requirements-archive.txt")
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        from requests import Response
        req = patch("wayback.WaybackSession.request")
        self.request = req.start()
        self.addCleanup(req.stop)
        self.response = Response()
        self.response.status_code = 200
        self.response._content = b""
        self.request.return_value = self.response

    def test_exact_public_catalog_only(self):
        url = CATALOGS["cms"]
        self.response._content = (
            f"gov,medicaid)/ 20240101000000 {url} text/plain 200 ABC 42\n"
            f"gov,medicaid)/ 20240102000000 {url}?other text/plain 200 DEF 42\n"
            f"gov,medicaid)/ 20240103000000 {url} text/plain 404 GHI 42\n"
        ).encode()
        report = lookup("cms")
        self.assertEqual(self.request.call_args.kwargs["params"]["url"], url)
        self.assertEqual(len(report["captures"]), 1)
        self.assertEqual(report["captures"][0]["index_digest"], "ABC")
        self.assertIn("20240101", report["captures"][0]["archive_url"])

    def test_no_arbitrary_targets(self):
        with self.assertRaises(KeyError):
            lookup("https://example.org/")
        self.request.assert_not_called()

    def test_empty_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"result.json"
            with patch.object(sys, "argv", ["archive", "hhs", "--out", str(p)]):
                main()
                self.assertEqual(json.loads(p.read_text())["status"], "no_exact_captures")
                with patch("sys.stderr"), self.assertRaises(SystemExit):
                    main()
                self.request.assert_called_once()

    def test_outage_is_not_an_empty_search(self):
        self.request.side_effect = TimeoutError
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"failed.json"
            with patch.object(sys, "argv", ["archive", "cms", "--out", str(p)]), patch("sys.stderr"):
                with self.assertRaises(SystemExit) as err:
                    main()
                self.assertEqual(err.exception.code, 1)
                self.assertFalse(p.exists())


if __name__ == "__main__":
    unittest.main()

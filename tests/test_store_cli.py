import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sadak_mitra.cli import main
from sadak_mitra.models import Report
from sadak_mitra.store import ReportStore

ROOT = Path(__file__).resolve().parents[1]


class TestStore(unittest.TestCase):
    def test_add_text_classifies_and_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reports.json"
            store = ReportStore(path)
            report = store.add_text(
                "school ke paas sadak par bada gaddha hai",
                source="voice_transcript",
            )
            self.assertEqual(report.category, "pothole")
            self.assertEqual(report.source, "voice_transcript")
            reloaded = ReportStore(path)
            self.assertEqual(len(reloaded.reports), 1)
            self.assertEqual(reloaded.reports[0].id, report.id)

    def test_status_workflow(self):
        report = Report(description="x")
        report.set_status("verified")
        report.set_status("reported")
        report.set_status("resolved")
        self.assertEqual(report.status, "resolved")
        with self.assertRaises(ValueError):
            report.set_status("new")

    def test_invalid_coordinates_rejected(self):
        with self.assertRaises(ValueError):
            Report(description="x", latitude=19.7)  # longitude missing
        with self.assertRaises(ValueError):
            Report(description="x", latitude=999.0, longitude=84.0)


class TestCli(unittest.TestCase):
    def test_cli_end_to_end_with_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            store_path = str(Path(tmp) / "reports.json")
            sample = str(ROOT / "data" / "sample_reports.json")
            self.assertEqual(
                main(["--store", store_path, "sample", "--file", sample]), 0
            )
            store = ReportStore(store_path)
            self.assertEqual(len(store.reports), 12)
            self.assertTrue(all(r.is_sample for r in store.reports))

            self.assertEqual(main(["--store", store_path, "list"]), 0)
            self.assertEqual(main(["--store", store_path, "cluster"]), 0)

            geojson_out = Path(tmp) / "out.geojson"
            self.assertEqual(
                main(["--store", store_path, "export", "--format", "geojson",
                      "--out", str(geojson_out)]), 0,
            )
            data = json.loads(geojson_out.read_text(encoding="utf-8"))
            self.assertEqual(len(data["features"]), 12)

            csv_out = Path(tmp) / "out.csv"
            self.assertEqual(
                main(["--store", store_path, "export", "--format", "csv",
                      "--out", str(csv_out)]), 0,
            )
            self.assertIn("SM-SAMPLE01", csv_out.read_text(encoding="utf-8"))

            letter_out = Path(tmp) / "letter.txt"
            self.assertEqual(
                main(["--store", store_path, "letter", "--id", "SM-SAMPLE01",
                      "--out", str(letter_out)]), 0,
            )
            self.assertIn("3 citizens", letter_out.read_text(encoding="utf-8"))

            dash_out = Path(tmp) / "dashboard.html"
            self.assertEqual(
                main(["--store", store_path, "dashboard",
                      "--out", str(dash_out)]), 0,
            )
            self.assertIn("Sadak Mitra", dash_out.read_text(encoding="utf-8"))

    def test_cli_add_and_classify(self):
        with tempfile.TemporaryDirectory() as tmp:
            store_path = str(Path(tmp) / "reports.json")
            self.assertEqual(
                main(["classify", "--text", "ରାସ୍ତାରେ ପାଣି ଜମିଛି"]), 0
            )
            self.assertEqual(
                main(["--store", store_path, "add",
                      "--text", "traffic jam hai, gaadiyan phansi hain",
                      "--location", "Example Chowk"]), 0,
            )
            store = ReportStore(store_path)
            self.assertEqual(store.reports[0].category, "traffic_jam")


if __name__ == "__main__":
    unittest.main()

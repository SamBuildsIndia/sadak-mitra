import csv
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sadak_mitra.dashboard import dashboard_html
from sadak_mitra.exporters import csv_text, geojson_text, to_geojson
from sadak_mitra.letter import complaint_letter
from sadak_mitra.models import Report


def sample_reports() -> list[Report]:
    return [
        Report(
            id="SM-TEST01", description="school ke paas bada gaddha hai",
            category="pothole", severity_score=77, severity_label="high",
            location_name="Near Govt School, Example Chowk",
            latitude=19.733, longitude=84.833,
            timestamp="2026-12-20T08:30:00+05:30",
            classification={"vulnerable_location": True},
        ),
        Report(
            id="SM-TEST02", description="street light jaluni",
            category="streetlight", severity_score=42, severity_label="medium",
            location_name="Near Bus Stand",
            timestamp="2026-12-21T19:00:00+05:30",
        ),
    ]


class TestExports(unittest.TestCase):
    def test_geojson_only_coordinate_reports(self):
        data = to_geojson(sample_reports())
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertEqual(len(data["features"]), 1)
        feature = data["features"][0]
        self.assertEqual(feature["geometry"]["coordinates"], [84.833, 19.733])
        self.assertEqual(feature["properties"]["category"], "pothole")
        json.loads(geojson_text(sample_reports()))  # valid JSON

    def test_csv_rows(self):
        rows = list(csv.DictReader(io.StringIO(csv_text(sample_reports()))))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["id"], "SM-TEST01")
        self.assertEqual(rows[1]["category"], "streetlight")


class TestLetter(unittest.TestCase):
    def test_bilingual_letter_with_placeholders(self):
        letter = complaint_letter(sample_reports()[0])
        self.assertIn("Municipal Corporation", letter)
        self.assertIn("SM-TEST01", letter)
        self.assertIn("सड़क पर गड्ढा", letter)  # Hindi section
        self.assertIn("[Your Name]", letter)
        self.assertIn("number plates blurred", letter)

    def test_letter_mentions_cluster_count(self):
        from sadak_mitra.cluster import cluster_reports

        reports = sample_reports()
        reports.append(
            Report(
                id="SM-TEST03", description="another pothole report",
                category="pothole", severity_score=60, severity_label="high",
                location_name="Near Govt School, Example Chowk",
                latitude=19.7333, longitude=84.8332,
                timestamp="2026-12-21T09:00:00+05:30",
            )
        )
        cluster = next(
            c for c in cluster_reports(reports) if "SM-TEST01" in c.report_ids
        )
        letter = complaint_letter(reports[0], cluster=cluster)
        self.assertIn("2 citizens", letter)


class TestDashboard(unittest.TestCase):
    def test_dashboard_is_self_contained(self):
        page = dashboard_html(sample_reports())
        self.assertIn("Sadak Mitra Dashboard", page)
        self.assertIn("pothole", page)
        self.assertIn("SM-TEST01", page)
        self.assertNotIn("http://", page)
        self.assertNotIn("https://", page)
        self.assertNotIn("<script", page)

    def test_dashboard_escapes_html(self):
        evil = Report(
            id="SM-EVIL", description="<script>alert(1)</script>",
            location_name="<b>Nowhere</b>",
        )
        page = dashboard_html([evil])
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;b&gt;Nowhere&lt;/b&gt;", page)


if __name__ == "__main__":
    unittest.main()

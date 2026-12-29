import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sadak_mitra.cluster import cluster_reports, duplicate_reason, rank_priorities
from sadak_mitra.geo import haversine_m, location_similarity
from sadak_mitra.models import Report


def make(**kwargs) -> Report:
    defaults = dict(
        description="test report",
        category="pothole",
        severity_score=50,
        severity_label="medium",
        location_name="Near Govt School, Example Chowk",
        timestamp="2026-12-20T08:30:00+05:30",
    )
    defaults.update(kwargs)
    return Report(**defaults)


class TestGeo(unittest.TestCase):
    def test_haversine_zero(self):
        self.assertEqual(haversine_m(19.73, 84.83, 19.73, 84.83), 0.0)

    def test_haversine_known_distance(self):
        # ~111 km per degree of latitude
        distance = haversine_m(19.0, 84.0, 20.0, 84.0)
        self.assertAlmostEqual(distance, 111_195, delta=1_500)

    def test_location_similarity(self):
        self.assertGreater(
            location_similarity("Near Govt School Chowk", "Govt School, Example Chowk"),
            0.3,
        )
        self.assertEqual(location_similarity("Market", "Hospital"), 0.0)


class TestClustering(unittest.TestCase):
    def test_geo_duplicates_cluster(self):
        a = make(id="A", latitude=19.7330, longitude=84.8330)
        b = make(id="B", latitude=19.7334, longitude=84.8333,
                 timestamp="2026-12-21T09:00:00+05:30")
        c = make(id="C", category="streetlight", latitude=19.7331, longitude=84.8331)
        clusters = cluster_reports([a, b, c])
        sizes = sorted(cluster.count for cluster in clusters)
        self.assertEqual(sizes, [1, 2])
        big = max(clusters, key=lambda cluster: cluster.count)
        self.assertEqual(set(big.report_ids), {"A", "B"})
        self.assertTrue(big.reasons)

    def test_text_duplicates_without_coordinates(self):
        a = make(id="A")
        b = make(id="B", location_name="Govt School, Example Chowk",
                 timestamp="2026-12-22T09:00:00+05:30")
        self.assertIsNotNone(duplicate_reason(a, b))

    def test_far_apart_not_duplicates(self):
        a = make(id="A", latitude=19.7330, longitude=84.8330)
        b = make(id="B", latitude=19.8000, longitude=84.9000)
        self.assertIsNone(duplicate_reason(a, b))

    def test_old_reports_not_duplicates(self):
        a = make(id="A", latitude=19.7330, longitude=84.8330)
        b = make(id="B", latitude=19.7331, longitude=84.8331,
                 timestamp="2026-10-01T09:00:00+05:30")
        self.assertIsNone(duplicate_reason(a, b))

    def test_different_category_not_duplicate(self):
        a = make(id="A", latitude=19.7330, longitude=84.8330)
        b = make(id="B", category="traffic_jam",
                 latitude=19.7331, longitude=84.8331)
        self.assertIsNone(duplicate_reason(a, b))


class TestPriority(unittest.TestCase):
    def test_duplicates_and_severity_rank_first(self):
        now = datetime(2026, 12, 29, tzinfo=timezone.utc)
        a = make(id="A", latitude=19.7330, longitude=84.8330, severity_score=60)
        b = make(id="B", latitude=19.7333, longitude=84.8332, severity_score=55,
                 timestamp="2026-12-21T09:00:00+05:30")
        lonely = make(id="C", category="garbage_blocking_road", severity_score=25,
                      location_name="Far Away Lane",
                      latitude=19.9000, longitude=84.9900)
        resolved = make(id="D", severity_score=95, status="resolved",
                        location_name="Done Street")
        ranked = rank_priorities([a, b, lonely, resolved], now=now)
        self.assertEqual(ranked[0].report.id, "A")
        self.assertEqual(ranked[0].duplicate_count, 2)
        self.assertNotIn("D", [entry.report.id for entry in ranked])
        self.assertTrue(ranked[0].explanation)


if __name__ == "__main__":
    unittest.main()

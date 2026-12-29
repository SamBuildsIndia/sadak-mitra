"""Exports: GeoJSON for maps and CSV for spreadsheets/offices."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from .cluster import cluster_reports
from .models import Report

CSV_FIELDS = [
    "id", "timestamp", "category", "severity_score", "severity_label",
    "status", "location_name", "latitude", "longitude", "language",
    "source", "duplicate_count", "description",
]


def _duplicate_counts(reports: list[Report]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for cluster in cluster_reports(reports):
        for report_id in cluster.report_ids:
            counts[report_id] = cluster.count
    return counts


def to_geojson(reports: list[Report]) -> dict[str, Any]:
    """GeoJSON FeatureCollection; reports without coordinates are skipped."""
    counts = _duplicate_counts(reports)
    features = []
    for report in reports:
        if not report.has_coordinates:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [report.longitude, report.latitude],
                },
                "properties": {
                    "id": report.id,
                    "category": report.category,
                    "severity_score": report.severity_score,
                    "severity_label": report.severity_label,
                    "status": report.status,
                    "location_name": report.location_name,
                    "timestamp": report.timestamp,
                    "duplicate_count": counts.get(report.id, 1),
                    "description": report.description,
                    "is_sample": report.is_sample,
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def geojson_text(reports: list[Report]) -> str:
    return json.dumps(to_geojson(reports), ensure_ascii=False, indent=2)


def csv_text(reports: list[Report]) -> str:
    counts = _duplicate_counts(reports)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for report in reports:
        row = {field: getattr(report, field) for field in CSV_FIELDS}
        row["duplicate_count"] = counts.get(report.id, 1)
        writer.writerow(row)
    return buffer.getvalue()

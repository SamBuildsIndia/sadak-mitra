"""A tiny JSON-file store. No database, no account, works offline."""

from __future__ import annotations

import json
from pathlib import Path

from .classify import classify
from .models import Report


class ReportStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.reports: list[Report] = []
        if self.path.exists():
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            items = raw["reports"] if isinstance(raw, dict) else raw
            self.reports = [Report.from_dict(item) for item in items]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"reports": [r.to_dict() for r in self.reports]}
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def add(self, report: Report) -> Report:
        if any(r.id == report.id for r in self.reports):
            raise ValueError(f"duplicate report id: {report.id}")
        self.reports.append(report)
        self.save()
        return report

    def add_text(
        self,
        text: str,
        location_name: str = "",
        latitude: float | None = None,
        longitude: float | None = None,
        timestamp: str | None = None,
        source: str = "text",
        evidence_attached: list[str] | None = None,
    ) -> Report:
        """Classify raw text / a voice-note transcript and store the report."""
        result = classify(text)
        if not location_name and result.location_hints:
            location_name = result.location_hints[0]
        report = Report(
            description=text.strip(),
            category=result.category,
            severity_score=result.severity_score,
            severity_label=result.severity_label,
            location_name=location_name,
            latitude=latitude,
            longitude=longitude,
            source=source,
            language=result.language,
            evidence_attached=evidence_attached or [],
            classification=result.to_dict(),
        )
        if timestamp:
            report.timestamp = timestamp
        return self.add(report)

    def get(self, report_id: str) -> Report:
        for report in self.reports:
            if report.id == report_id:
                return report
        raise KeyError(f"no report with id {report_id!r}")

    def set_status(self, report_id: str, status: str) -> Report:
        report = self.get(report_id)
        report.set_status(status)
        self.save()
        return report

    def list(
        self, status: str | None = None, category: str | None = None
    ) -> list[Report]:
        result = self.reports
        if status:
            result = [r for r in result if r.status == status]
        if category:
            result = [r for r in result if r.category == category]
        return list(result)

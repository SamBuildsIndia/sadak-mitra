"""Command-line interface.

Examples:
    sadak-mitra --store reports.json add --text "school ke paas bada gaddha hai"
    sadak-mitra classify --text "ରାସ୍ତାରେ ପାଣି ଜମିଛି"
    sadak-mitra --store reports.json cluster
    sadak-mitra --store reports.json letter --id SM-XXXXXXXX
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .classify import classify
from .cluster import cluster_reports, rank_priorities
from .dashboard import dashboard_html
from .exporters import csv_text, geojson_text
from .letter import complaint_letter
from .models import Report
from .store import ReportStore

SAFETY_REMINDER = (
    "Safety: do not report while driving. Blur faces and number plates in "
    "evidence. A nearby landmark is enough; exact home location is not needed."
)


def _print_report(report: Report) -> None:
    print(
        f"{report.id}  [{report.category}] severity "
        f"{report.severity_score}/100 ({report.severity_label})  "
        f"status={report.status}  location={report.location_name or '-'}"
    )
    print(f"  {report.description}")


def _load_sample(store: ReportStore, sample_path: Path) -> int:
    raw = json.loads(sample_path.read_text(encoding="utf-8"))
    items = raw["reports"] if isinstance(raw, dict) else raw
    added = 0
    existing = {r.id for r in store.reports}
    for item in items:
        report = Report.from_dict(item)
        if report.id in existing:
            continue
        store.reports.append(report)
        added += 1
    store.save()
    return added


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sadak-mitra",
        description="Voice-first road-problem reporting toolkit for India "
        "(Hindi/Odia/English). Works offline; not an official channel.",
    )
    parser.add_argument(
        "--store",
        default="sadak-mitra-reports.json",
        help="JSON store file (default: sadak-mitra-reports.json)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add a report from text/transcript")
    p_add.add_argument("--text", required=True, help="report text or voice-note transcript")
    p_add.add_argument("--location", default="", help="location name / landmark")
    p_add.add_argument("--lat", type=float, default=None)
    p_add.add_argument("--lon", type=float, default=None)
    p_add.add_argument("--timestamp", default=None, help="ISO timestamp")
    p_add.add_argument(
        "--source", choices=["text", "voice_transcript"], default="text"
    )
    p_add.add_argument(
        "--evidence", action="append", default=[],
        help="evidence item attached, e.g. photo (repeatable)",
    )

    p_classify = sub.add_parser("classify", help="classify text without storing")
    p_classify.add_argument("--text", required=True)

    p_list = sub.add_parser("list", help="list reports, priority order")
    p_list.add_argument("--status", default=None)
    p_list.add_argument("--category", default=None)
    p_list.add_argument("--all", action="store_true", help="include resolved")

    p_cluster = sub.add_parser("cluster", help="show duplicate clusters")
    p_cluster.add_argument("--radius-m", type=float, default=300.0)
    p_cluster.add_argument("--window-days", type=float, default=14.0)

    p_export = sub.add_parser("export", help="export GeoJSON or CSV")
    p_export.add_argument("--format", choices=["geojson", "csv"], required=True)
    p_export.add_argument("--out", default=None, help="output file (default stdout)")

    p_letter = sub.add_parser("letter", help="generate Hindi+English complaint letter")
    p_letter.add_argument("--id", required=True, help="report id")
    p_letter.add_argument("--authority", default="Municipal Corporation / Public Works Department")
    p_letter.add_argument("--name", default="[Your Name]")
    p_letter.add_argument("--contact", default="[Your phone / email]")
    p_letter.add_argument("--out", default=None)

    p_dash = sub.add_parser("dashboard", help="generate static HTML dashboard")
    p_dash.add_argument("--out", default="sadak-mitra-dashboard.html")

    p_status = sub.add_parser("status", help="move a report through the workflow")
    p_status.add_argument("--id", required=True)
    p_status.add_argument(
        "--set", required=True,
        choices=["new", "verified", "reported", "resolved"],
    )

    p_sample = sub.add_parser("sample", help="load the labelled sample dataset")
    p_sample.add_argument(
        "--file", default=None,
        help="sample JSON path (default: bundled data/sample_reports.json)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "classify":
        result = classify(args.text)
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0

    store = ReportStore(args.store)

    if args.command == "add":
        report = store.add_text(
            args.text,
            location_name=args.location,
            latitude=args.lat,
            longitude=args.lon,
            timestamp=args.timestamp,
            source=args.source,
            evidence_attached=args.evidence,
        )
        _print_report(report)
        for line in report.classification.get("explanation", []):
            print(f"  - {line}")
        print(SAFETY_REMINDER)
        return 0

    if args.command == "sample":
        sample_path = (
            Path(args.file)
            if args.file
            else Path(__file__).resolve().parents[2] / "data" / "sample_reports.json"
        )
        added = _load_sample(store, sample_path)
        print(f"Loaded {added} sample report(s) into {args.store} "
              f"(total {len(store.reports)}). Samples are fictional and labelled.")
        return 0

    if args.command == "list":
        reports = store.list(status=args.status, category=args.category)
        if args.all:
            for report in reports:
                _print_report(report)
        else:
            for entry in rank_priorities(reports):
                _print_report(entry.report)
                print(
                    f"  priority {entry.priority_score} "
                    f"(duplicates: {entry.duplicate_count}) - "
                    + "; ".join(entry.explanation)
                )
        if not reports:
            print("No reports found.")
        return 0

    if args.command == "cluster":
        clusters = cluster_reports(
            store.reports, radius_m=args.radius_m, window_days=args.window_days
        )
        for cluster in clusters:
            print(
                f"{cluster.cluster_id}  [{cluster.category}] "
                f"{cluster.count} report(s), max severity "
                f"{cluster.max_severity}, location={cluster.location_name or '-'}"
            )
            print(f"  reports: {', '.join(cluster.report_ids)}")
            for reason in cluster.reasons:
                print(f"  - {reason}")
        if not clusters:
            print("No reports to cluster.")
        return 0

    if args.command == "export":
        text = (
            geojson_text(store.reports)
            if args.format == "geojson"
            else csv_text(store.reports)
        )
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"Wrote {args.format} export to {args.out}")
        else:
            print(text)
        return 0

    if args.command == "letter":
        report = store.get(args.id)
        cluster = next(
            (
                c for c in cluster_reports(store.reports)
                if report.id in c.report_ids
            ),
            None,
        )
        text = complaint_letter(
            report, cluster=cluster, authority=args.authority,
            complainant_name=args.name, complainant_contact=args.contact,
        )
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"Wrote complaint letter to {args.out} "
                  "(review it yourself before submitting; nothing was sent).")
        else:
            print(text)
        return 0

    if args.command == "dashboard":
        Path(args.out).write_text(dashboard_html(store.reports), encoding="utf-8")
        print(f"Wrote dashboard to {args.out} ({len(store.reports)} reports).")
        return 0

    if args.command == "status":
        report = store.set_status(args.id, args.set)
        _print_report(report)
        return 0

    return 2  # pragma: no cover - argparse enforces valid commands


if __name__ == "__main__":
    sys.exit(main())

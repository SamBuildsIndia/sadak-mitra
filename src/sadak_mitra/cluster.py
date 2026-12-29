"""Duplicate detection, clustering and priority ranking.

Ten people reporting the same pothole should become *one* strong complaint,
not ten weak ones. Reports are grouped when they share a category and are
close in space (coordinates within a radius, or similar location text) and
time. Every grouping carries a human-readable reason.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .geo import haversine_m, location_similarity
from .models import Cluster, Report


def _parse_time(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def duplicate_reason(
    a: Report,
    b: Report,
    radius_m: float = 300.0,
    window_days: float = 14.0,
    text_threshold: float = 0.5,
) -> str | None:
    """Return why two reports look like duplicates, or None."""
    if a.id == b.id or a.category != b.category:
        return None

    time_a, time_b = _parse_time(a.timestamp), _parse_time(b.timestamp)
    if time_a is not None and time_b is not None:
        try:
            gap_days = abs((time_a - time_b).total_seconds()) / 86_400.0
        except TypeError:  # naive vs aware timestamps
            gap_days = 0.0
        if gap_days > window_days:
            return None

    if a.has_coordinates and b.has_coordinates:
        distance = haversine_m(
            a.latitude, a.longitude, b.latitude, b.longitude  # type: ignore[arg-type]
        )
        if distance <= radius_m:
            return (
                f"same category '{a.category}', {distance:.0f} m apart "
                f"(within {radius_m:.0f} m), within {window_days:.0f} days"
            )
        return None

    similarity = location_similarity(a.location_name, b.location_name)
    if similarity >= text_threshold:
        return (
            f"same category '{a.category}', similar location text "
            f"('{a.location_name}' ~ '{b.location_name}', "
            f"similarity {similarity:.2f}), within {window_days:.0f} days"
        )
    return None


def cluster_reports(
    reports: list[Report],
    radius_m: float = 300.0,
    window_days: float = 14.0,
) -> list[Cluster]:
    """Group likely duplicates with union-find; singletons form own clusters."""
    parent = {r.id: r.id for r in reports}
    reasons: dict[str, list[str]] = {r.id: [] for r in reports}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, a in enumerate(reports):
        for b in reports[i + 1 :]:
            reason = duplicate_reason(a, b, radius_m, window_days)
            if reason:
                root_a, root_b = find(a.id), find(b.id)
                if root_a != root_b:
                    parent[root_b] = root_a
                reasons[find(a.id)].append(f"{a.id} + {b.id}: {reason}")

    groups: dict[str, list[Report]] = {}
    for report in reports:
        groups.setdefault(find(report.id), []).append(report)

    clusters: list[Cluster] = []
    for index, (root, members) in enumerate(
        sorted(groups.items(), key=lambda item: -len(item[1])), start=1
    ):
        representative = max(members, key=lambda r: r.severity_score)
        coords = [r for r in members if r.has_coordinates]
        clusters.append(
            Cluster(
                cluster_id=f"C{index}",
                category=representative.category,
                report_ids=[r.id for r in members],
                representative_id=representative.id,
                location_name=representative.location_name,
                latitude=(
                    sum(r.latitude for r in coords) / len(coords)  # type: ignore[arg-type]
                    if coords
                    else None
                ),
                longitude=(
                    sum(r.longitude for r in coords) / len(coords)  # type: ignore[arg-type]
                    if coords
                    else None
                ),
                max_severity=max(r.severity_score for r in members),
                reasons=reasons.get(root, []),
            )
        )
    return clusters


@dataclass
class PriorityEntry:
    report: Report
    priority_score: float
    duplicate_count: int
    explanation: list[str]


def rank_priorities(
    reports: list[Report],
    clusters: list[Cluster] | None = None,
    now: datetime | None = None,
) -> list[PriorityEntry]:
    """Rank unresolved reports: severity + duplicates + age + vulnerability."""
    if clusters is None:
        clusters = cluster_reports(reports)
    dup_counts: dict[str, int] = {}
    for cluster in clusters:
        for report_id in cluster.report_ids:
            dup_counts[report_id] = cluster.count

    reference = now or datetime.now().astimezone()
    entries: list[PriorityEntry] = []
    for report in reports:
        if report.status == "resolved":
            continue
        duplicates = dup_counts.get(report.id, 1)
        score = float(report.severity_score)
        explanation = [f"severity {report.severity_score}"]

        if duplicates > 1:
            boost = min(30.0, (duplicates - 1) * 8.0)
            score += boost
            explanation.append(f"+{boost:.0f} for {duplicates} duplicate reports")

        created = _parse_time(report.timestamp)
        if created is not None:
            try:
                age_days = max(
                    0.0, (reference - created).total_seconds() / 86_400.0
                )
            except TypeError:
                age_days = 0.0
            age_boost = min(15.0, age_days * 1.5)
            if age_boost >= 1:
                score += age_boost
                explanation.append(
                    f"+{age_boost:.0f} for waiting {age_days:.0f} day(s) unresolved"
                )

        if report.classification.get("vulnerable_location"):
            score += 10.0
            explanation.append("+10 near school/hospital/children/elderly")

        entries.append(
            PriorityEntry(
                report=report,
                priority_score=round(score, 1),
                duplicate_count=duplicates,
                explanation=explanation,
            )
        )
    return sorted(entries, key=lambda e: -e.priority_score)

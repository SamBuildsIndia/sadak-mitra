"""Static HTML dashboard generation. No CDN, no JavaScript dependencies."""

from __future__ import annotations

import html
from collections import Counter

from .cluster import cluster_reports, rank_priorities
from .models import Report

_CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;margin:2rem;
background:#f7f5f0;color:#1c1c1c}
h1{margin-bottom:.2rem}.sub{color:#555;margin-top:0}
.cards{display:flex;gap:1rem;flex-wrap:wrap;margin:1rem 0}
.card{background:#fff;border:1px solid #e2ddd2;border-radius:12px;
padding:1rem 1.2rem;min-width:140px}
.card b{font-size:1.8rem;display:block}
table{border-collapse:collapse;background:#fff;width:100%}
th,td{border:1px solid #e2ddd2;padding:.5rem .7rem;text-align:left;
vertical-align:top}
th{background:#efe9db}
.bar{background:#e8e2d2;border-radius:6px;height:14px;min-width:160px}
.bar>div{background:#c2540a;height:14px;border-radius:6px}
.sev-critical{color:#a00;font-weight:700}.sev-high{color:#c2540a;
font-weight:700}.sev-medium{color:#8a6d00}.sev-low{color:#3d6b35}
.note{background:#fff8e6;border:1px solid #e6cf8a;border-radius:12px;
padding:1rem}
"""


def dashboard_html(reports: list[Report], title: str = "Sadak Mitra Dashboard") -> str:
    clusters = cluster_reports(reports)
    priorities = rank_priorities(reports, clusters)
    by_category = Counter(r.category for r in reports)
    by_status = Counter(r.status for r in reports)
    max_category = max(by_category.values(), default=1)
    sample_count = sum(1 for r in reports if r.is_sample)

    category_rows = "\n".join(
        "<tr><td>{}</td><td>{}</td>"
        '<td><div class="bar"><div style="width:{}%"></div></div></td></tr>'.format(
            html.escape(category),
            count,
            round(100 * count / max_category),
        )
        for category, count in by_category.most_common()
    )
    priority_rows = "\n".join(
        "<tr><td>{}</td><td>{}</td>"
        '<td class="sev-{}">{} ({})</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
            html.escape(entry.report.id),
            html.escape(entry.report.category),
            html.escape(entry.report.severity_label),
            entry.report.severity_score,
            html.escape(entry.report.severity_label),
            entry.duplicate_count,
            html.escape(entry.report.location_name or "-"),
            html.escape("; ".join(entry.explanation)),
        )
        for entry in priorities[:15]
    )
    status_line = ", ".join(
        f"{html.escape(status)}: {count}"
        for status, count in sorted(by_status.items())
    ) or "no reports yet"

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><style>{_CSS}</style></head>
<body>
<h1>🛣️ {html.escape(title)}</h1>
<p class="sub">Voice-first road-problem reports (Hindi / Odia / English).
Generated offline by Sadak Mitra. Not an official government channel.</p>

<div class="cards">
<div class="card"><b>{len(reports)}</b>Total reports</div>
<div class="card"><b>{len(clusters)}</b>Problem clusters</div>
<div class="card"><b>{len(priorities)}</b>Unresolved</div>
<div class="card"><b>{sample_count}</b>Sample reports</div>
</div>
<p><strong>By status:</strong> {status_line}</p>

<h2>Reports by category</h2>
<table><tr><th>Category</th><th>Count</th><th></th></tr>
{category_rows or '<tr><td colspan="3">No reports yet.</td></tr>'}
</table>

<h2>Top priorities</h2>
<table><tr><th>ID</th><th>Category</th><th>Severity</th><th>Duplicates</th>
<th>Location</th><th>Why this rank</th></tr>
{priority_rows or '<tr><td colspan="6">Nothing unresolved. 🎉</td></tr>'}
</table>

<p class="note"><strong>Privacy &amp; safety:</strong> never report while
driving. Blur faces and vehicle number plates in photos/video. Sadak Mitra
does not identify people or vehicles, and an exact home address is never
required — a nearby landmark is enough.</p>
</body></html>
"""

"""Core data models for Sadak Mitra.

Everything here is plain, serialisable data. A report never needs a person's
name, phone number, face, or vehicle number plate: the problem and its
location are what matter.
"""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

CATEGORIES: tuple[str, ...] = (
    "pothole",
    "broken_road",
    "waterlogging",
    "streetlight",
    "dangerous_crossing",
    "wrong_side_driving",
    "traffic_jam",
    "broken_signal",
    "garbage_blocking_road",
    "other",
)

STATUSES: tuple[str, ...] = ("new", "verified", "reported", "resolved")

# Allowed forward transitions. "resolved" can be reopened to "verified" if the
# problem comes back; nothing may skip verification silently in normal use,
# but a maintainer may still move new -> reported when an authority has
# already been informed through another channel.
ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "new": ("verified", "reported", "resolved"),
    "verified": ("reported", "resolved"),
    "reported": ("resolved", "verified"),
    "resolved": ("verified",),
}

DEFAULT_EVIDENCE_CHECKLIST: tuple[str, ...] = (
    "photo_or_video_of_problem",
    "wide_shot_showing_road_context",
    "nearby_landmark_visible",
    "faces_and_number_plates_blurred",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_report_id() -> str:
    return "SM-" + uuid.uuid4().hex[:8].upper()


@dataclass
class Classification:
    """Transparent rule-based classification result."""

    category: str
    confidence: float  # 0.0 - 1.0, share of matched keyword weight
    language: str  # hi | or | en | hinglish | odia_translit | mixed | unknown
    severity_score: int  # 0 - 100
    severity_label: str  # low | medium | high | critical
    matched_keywords: list[str] = field(default_factory=list)
    location_hints: list[str] = field(default_factory=list)
    time_hints: list[str] = field(default_factory=list)
    vulnerable_location: bool = False
    explanation: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Report:
    description: str
    category: str = "other"
    severity_score: int = 0
    severity_label: str = "low"
    location_name: str = ""
    latitude: float | None = None
    longitude: float | None = None
    timestamp: str = field(default_factory=utc_now_iso)
    status: str = "new"
    source: str = "text"  # text | voice_transcript | sample
    language: str = "unknown"
    id: str = field(default_factory=new_report_id)
    evidence_checklist: list[str] = field(
        default_factory=lambda: list(DEFAULT_EVIDENCE_CHECKLIST)
    )
    evidence_attached: list[str] = field(default_factory=list)
    classification: dict[str, Any] = field(default_factory=dict)
    duplicate_count: int = 1
    is_sample: bool = False

    def __post_init__(self) -> None:
        if self.category not in CATEGORIES:
            raise ValueError(f"unknown category: {self.category!r}")
        if self.status not in STATUSES:
            raise ValueError(f"unknown status: {self.status!r}")
        if not 0 <= self.severity_score <= 100:
            raise ValueError("severity_score must be between 0 and 100")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be given together")
        if self.latitude is not None and not -90.0 <= self.latitude <= 90.0:
            raise ValueError("latitude out of range")
        if self.longitude is not None and not -180.0 <= self.longitude <= 180.0:
            raise ValueError("longitude out of range")

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    def set_status(self, new_status: str) -> None:
        if new_status not in STATUSES:
            raise ValueError(f"unknown status: {new_status!r}")
        if new_status == self.status:
            return
        if new_status not in ALLOWED_TRANSITIONS[self.status]:
            raise ValueError(
                f"cannot move report from {self.status!r} to {new_status!r}"
            )
        self.status = new_status

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Report":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class Cluster:
    """A group of reports that probably describe the same problem."""

    cluster_id: str
    category: str
    report_ids: list[str]
    representative_id: str
    location_name: str
    latitude: float | None
    longitude: float | None
    max_severity: int
    reasons: list[str] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.report_ids)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["count"] = self.count
        return data

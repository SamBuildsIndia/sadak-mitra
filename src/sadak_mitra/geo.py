"""Small geo/text helpers: haversine distance and location similarity."""

from __future__ import annotations

import math
import re

from .classify import normalize

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two coordinates."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


_STOPWORDS = {
    "near", "opposite", "the", "a", "an", "at", "in", "on", "ke", "paas",
    "saamne", "samne", "paakhare", "road", "sadak", "rasta", "street",
    "chowk", "crossing",
}


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[\w\u0900-\u097F\u0B00-\u0B7F]+", normalize(text))
    return {w for w in words if w not in _STOPWORDS and len(w) > 2}


def location_similarity(a: str, b: str) -> float:
    """Token Jaccard similarity of two location names, 0.0 - 1.0."""
    tokens_a, tokens_b = _tokens(a), _tokens(b)
    if not tokens_a or not tokens_b:
        return 0.0
    if normalize(a) == normalize(b):
        return 1.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)

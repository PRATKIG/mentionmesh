"""Turn readings into visibility, share of voice and gaps."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import sqrt

from .match import Brand, Reading


def wilson(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a proportion. Stays honest on the small samples this data comes in."""
    if not total:
        return 0.0, 0.0
    p = hits / total
    centre = p + z * z / (2 * total)
    spread = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    return max(0.0, (centre - spread) / scale), min(1.0, (centre + spread) / scale)


@dataclass
class BrandStats:
    name: str
    own: bool
    answers: int
    mentioned: int
    cited: int
    share_of_voice: float
    average_position: float | None
    low: float
    high: float

    @property
    def visibility(self) -> float:
        return self.mentioned / self.answers if self.answers else 0.0


@dataclass
class Gap:
    prompt: str
    engines: list[str]
    competitors: list[str]


def brand_stats(readings: list[Reading], brands: list[Brand]) -> list[BrandStats]:
    mentions = Counter(name for r in readings for name in r.order)
    cited = Counter(name for r in readings for name in r.cited)
    everything = sum(mentions.values())
    stats = []
    for brand in brands:
        places = [r.order.index(brand.name) + 1 for r in readings if brand.name in r.order]
        hits = mentions[brand.name]
        stats.append(BrandStats(
            brand.name, brand.own, len(readings), hits, cited[brand.name],
            hits / everything if everything else 0.0,
            sum(places) / len(places) if places else None,
            *wilson(hits, len(readings)),
        ))
    return sorted(stats, key=lambda s: (-s.mentioned, s.name))


def by_engine(readings: list[Reading], brand: str) -> dict[str, tuple[int, int]]:
    """For each engine: answers naming the brand, and answers in total."""
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for reading in readings:
        counts[reading.answer.engine][0] += brand in reading.order
        counts[reading.answer.engine][1] += 1
    return {engine: (hit, total) for engine, (hit, total) in sorted(counts.items())}


def gaps(readings: list[Reading], own: str) -> list[Gap]:
    """Prompts where a competitor is named or cited and you are neither, busiest first."""
    found: dict[str, tuple[list[str], Counter]] = {}
    for reading in readings:
        present = set(reading.order) | set(reading.cited)
        if present and own not in present:
            engines, rivals = found.setdefault(reading.answer.prompt, ([], Counter()))
            if reading.answer.engine not in engines:
                engines.append(reading.answer.engine)
            rivals.update(present)
    result = [Gap(p, engines, [n for n, _ in rivals.most_common()]) for p, (engines, rivals) in found.items()]
    return sorted(result, key=lambda g: (-len(g.engines), -len(g.competitors), g.prompt))


def top_sources(readings: list[Reading], limit: int = 5) -> list[tuple[str, int]]:
    return Counter(host for r in readings for host in r.hosts).most_common(limit)

"""Deteksi tabrakan presisi antara segmen lintasan RK4 dan poligon rintangan."""

from __future__ import annotations

from dataclasses import dataclass

Point2D = tuple[float, float]


@dataclass(frozen=True)
class ObstacleHit:
    """Informasi tabrakan segmen lintasan pada sebuah rintangan."""

    ratio: float        # Parameter interpolasi t dalam [0, 1] sepanjang segmen p1 -> p2
    point: Point2D      # Koordinat dunia (x, y) titik benturan
    obstacle_name: str  # Nama rintangan yang tertabrak


def _cross(ax: float, ay: float, bx: float, by: float) -> float:
    return ax * by - ay * bx


def segment_intersection_ratio(
    p1: Point2D, p2: Point2D, q1: Point2D, q2: Point2D
) -> float | None:
    """Kembalikan rasio t in [0, 1] pada segmen p1->p2 jika memotong q1->q2."""
    rx, ry = p2[0] - p1[0], p2[1] - p1[1]
    sx, sy = q2[0] - q1[0], q2[1] - q1[1]
    denom = _cross(rx, ry, sx, sy)
    if abs(denom) < 1e-12:
        return None
    qpx, qpy = q1[0] - p1[0], q1[1] - p1[1]
    t = _cross(qpx, qpy, sx, sy) / denom
    u = _cross(qpx, qpy, rx, ry) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return t
    return None


def point_in_polygon(pt: Point2D, polygon: tuple[Point2D, ...]) -> bool:
    """Ray-casting check apakah titik (x, y) berada di dalam poligon tertutup."""
    x, y = pt
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-15) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def check_segment_obstacles(
    p1: Point2D,
    p2: Point2D,
    obstacles: tuple[tuple[str, tuple[Point2D, ...]], ...],
) -> ObstacleHit | None:
    """Cari benturan paling awal segmen p1->p2 terhadap daftar poligon rintangan."""
    best_hit: ObstacleHit | None = None
    for name, poly in obstacles:
        n = len(poly)
        if n < 3:
            continue
        for i in range(n):
            q1 = poly[i]
            q2 = poly[(i + 1) % n]
            ratio = segment_intersection_ratio(p1, p2, q1, q2)
            if ratio is not None:
                if best_hit is None or ratio < best_hit.ratio:
                    hx = p1[0] + ratio * (p2[0] - p1[0])
                    hy = p1[1] + ratio * (p2[1] - p1[1])
                    best_hit = ObstacleHit(ratio, (hx, hy), name)
        # Cadangan bila p2 langsung jatuh di dalam poligon (langkah h besar)
        if best_hit is None and point_in_polygon(p2, poly):
            best_hit = ObstacleHit(1.0, p2, name)
    return best_hit

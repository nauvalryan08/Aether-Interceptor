"""Persistensi progres bintang & skor terbaik tiap misi ke JSON lokal."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from config import SAVES_DIR


@dataclass
class MissionProgress:
    """Catatan capaian terbaik pemain pada satu sektor."""

    stars: int = 0
    best_score: int = 0
    best_offset_m: float | None = None
    completed: bool = False


class ProgressStore:
    """Pengelola simpan/muat progres misi di saves/progress.json."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (SAVES_DIR / "progress.json")
        self.records: dict[int, MissionProgress] = {}
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            self.records = {}
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.records = {}
            for key, val in raw.items():
                mid = int(key)
                self.records[mid] = MissionProgress(
                    stars=int(val.get("stars", 0)),
                    best_score=int(val.get("best_score", 0)),
                    best_offset_m=val.get("best_offset_m"),
                    completed=bool(val.get("completed", False)),
                )
        except Exception:
            self.records = {}

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = {str(k): asdict(v) for k, v in sorted(self.records.items())}
            self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass

    def get(self, mission_id: int) -> MissionProgress:
        return self.records.get(mission_id, MissionProgress())

    def record_result(self, mission_id: int, stars: int, score: int, offset_m: float) -> None:
        cur = self.get(mission_id)
        updated = MissionProgress(
            stars=max(cur.stars, stars),
            best_score=max(cur.best_score, score),
            best_offset_m=(
                offset_m
                if cur.best_offset_m is None
                else min(cur.best_offset_m, offset_m)
            ),
            completed=cur.completed or stars >= 2,
        )
        self.records[mission_id] = updated
        self.save()

    def total_stars(self) -> int:
        return sum(rec.stars for rec in self.records.values())

    def reset_all(self) -> None:
        self.records = {}
        self.save()

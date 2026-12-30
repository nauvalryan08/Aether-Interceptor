"""Efek suara prosedural ringan (tanpa file audio eksternal) dengan fallback aman."""

from __future__ import annotations

import array
import math

import pygame as pg


class SoundFX:
    """Generator & pemutar suara prosedural menggunakan pygame.mixer."""

    def __init__(self) -> None:
        self.enabled: bool = True
        self.ready: bool = False
        self.sounds: dict[str, pg.mixer.Sound] = {}
        try:
            if not pg.mixer.get_init():
                pg.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._build_sounds()
            self.ready = True
        except Exception:
            self.ready = False

    def _tone(
        self,
        freq_start: float,
        freq_end: float,
        duration: float,
        volume: float = 0.22,
        waveform: str = "sine",
    ) -> pg.mixer.Sound:
        sr = 22050
        n = int(sr * duration)
        buf = array.array("h")
        phase = 0.0
        for i in range(n):
            frac = i / max(1, n - 1)
            freq = freq_start + (freq_end - freq_start) * frac
            phase += math.tau * freq / sr
            if waveform == "square":
                raw = 1.0 if math.sin(phase) >= 0 else -1.0
            elif waveform == "tri":
                raw = 2.0 * abs(2.0 * ((phase / math.tau) % 1.0) - 1.0) - 1.0
            else:
                raw = math.sin(phase)
            # Smooth attack & exponential decay envelope
            env = min(1.0, i / max(1, int(sr * 0.01))) * ((1.0 - frac) ** 1.6)
            sample = int(max(-32767, min(32767, raw * env * volume * 32767)))
            buf.append(sample)
        return pg.mixer.Sound(buffer=buf.tobytes())

    def _chord(self, freqs: tuple[float, ...], duration: float, volume: float = 0.22) -> pg.mixer.Sound:
        sr = 22050
        n = int(sr * duration)
        buf = array.array("h")
        for i in range(n):
            frac = i / max(1, n - 1)
            t = i / sr
            val = sum(math.sin(math.tau * f * t) for f in freqs) / len(freqs)
            env = min(1.0, i / max(1, int(sr * 0.015))) * ((1.0 - frac) ** 1.3)
            buf.append(int(max(-32767, min(32767, val * env * volume * 32767))))
        return pg.mixer.Sound(buffer=buf.tobytes())

    def _build_sounds(self) -> None:
        self.sounds["click"] = self._tone(680.0, 920.0, 0.055, 0.14, "sine")
        self.sounds["lock"] = self._tone(880.0, 1320.0, 0.09, 0.14, "tri")
        self.sounds["launch"] = self._tone(340.0, 110.0, 0.22, 0.24, "tri")
        self.sounds["direct_hit"] = self._chord((523.25, 659.25, 783.99, 1046.5), 0.42, 0.24)
        self.sounds["near_hit"] = self._chord((440.0, 554.37), 0.28, 0.20)
        self.sounds["miss"] = self._tone(180.0, 85.0, 0.24, 0.20, "sine")
        self.sounds["obstacle"] = self._tone(140.0, 60.0, 0.28, 0.24, "square")

    def toggle(self) -> None:
        self.enabled = not self.enabled

    def play(self, name: str) -> None:
        if self.ready and self.enabled and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass

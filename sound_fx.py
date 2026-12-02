"""Small procedural retro sound bank; no external audio assets are required."""

import math
import random
from array import array

import pygame


class SoundBank:
    SAMPLE_RATE = 22050

    def __init__(self) -> None:
        self.muted = False
        self.available = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(self.SAMPLE_RATE, -16, 1, 512)
                pygame.mixer.init(
                    frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512
                )
            self.available = True
            self._build_sounds()
        except (pygame.error, OSError) as exc:
            print(f"Audio unavailable; continuing silently: {exc}")

    @staticmethod
    def _wave(kind, phase):
        if kind == "square":
            return 1.0 if math.sin(phase) >= 0 else -1.0
        if kind == "saw":
            return 2.0 * ((phase / math.tau) % 1.0) - 1.0
        if kind == "triangle":
            return (2.0 / math.pi) * math.asin(math.sin(phase))
        return math.sin(phase)

    def _tone(self, duration, start_hz, end_hz=None, kind="sine", volume=0.35,
              attack=0.01, release=0.08, noise=0.0, sub=0.0):
        count = max(1, int(self.SAMPLE_RATE * duration))
        end_hz = start_hz if end_hz is None else end_hz
        samples = array("h")
        phase = 0.0
        sub_phase = 0.0
        for i in range(count):
            t = i / self.SAMPLE_RATE
            progress = i / max(1, count - 1)
            frequency = start_hz + (end_hz - start_hz) * progress
            phase += 2.0 * math.pi * frequency / self.SAMPLE_RATE
            sub_phase += 2.0 * math.pi * max(35.0, frequency * 0.5) / self.SAMPLE_RATE
            env = min(1.0, t / max(attack, 0.001))
            env *= min(1.0, (duration - t) / max(release, 0.001))
            value = self._wave(kind, phase)
            value += sub * math.sin(sub_phase)
            if noise:
                # The descending envelope softens this white-noise burst into a short effect.
                value += random.uniform(-1.0, 1.0) * noise
            value *= volume * env
            samples.append(max(-32767, min(32767, int(value * 32767))))
        return samples

    def _sequence(self, notes, gap=0.0):
        merged = array("h")
        for duration, start, end, wave, volume in notes:
            merged.extend(self._tone(duration, start, end, wave, volume))
            if gap:
                merged.extend(array("h", [0]) * int(self.SAMPLE_RATE * gap))
        return merged

    def _register(self, name, samples):
        if self.available:
            try:
                self.sounds[name] = pygame.mixer.Sound(buffer=samples.tobytes())
            except pygame.error as exc:
                print(f"Could not create sound '{name}': {exc}")

    def _build_sounds(self):
        effects = {
            "shoot": self._tone(0.12, 1050, 360, "square", 0.24, release=0.1),
            "shoot_fast": self._tone(0.085, 1500, 680, "square", 0.3, release=0.07),
            "hit": self._tone(0.055, 1250, 540, "triangle", 0.28, release=0.045, noise=0.12),
            "explode": self._tone(0.42, 170, 45, "saw", 0.36, release=0.4, noise=0.7, sub=0.65),
            "pickup": self._sequence([
                (0.09, 660, 660, "square", 0.19),
                (0.09, 830, 830, "square", 0.2),
                (0.13, 1047, 1047, "square", 0.22),
                (0.045, 180, 90, "triangle", 0.2),
            ]),
            "player_hurt": self._tone(0.32, 230, 70, "saw", 0.32, release=0.28, noise=0.12),
            "boss_alarm": self._sequence([
                (0.27, 740, 740, "square", 0.24),
                (0.27, 520, 520, "square", 0.24),
                (0.27, 740, 740, "square", 0.24),
                (0.42, 520, 360, "square", 0.26),
            ], gap=0.04),
            "gauge_ready": self._sequence([
                (0.16, 880, 880, "sine", 0.22),
                (0.16, 1175, 1175, "sine", 0.22),
                (0.25, 1568, 1568, "sine", 0.23),
            ]),
            "final_strike": self._tone(1.1, 75, 1200, "saw", 0.36, release=0.95, noise=0.2, sub=0.7),
            "victory": self._sequence([
                (0.17, 523, 523, "square", 0.22),
                (0.17, 659, 659, "square", 0.22),
                (0.17, 784, 784, "square", 0.23),
                (0.36, 1047, 1047, "square", 0.24),
            ], gap=0.025),
            "gameover": self._sequence([
                (0.24, 440, 350, "triangle", 0.24),
                (0.28, 330, 250, "triangle", 0.23),
                (0.4, 220, 110, "triangle", 0.23),
            ], gap=0.04),
        }
        for name, samples in effects.items():
            self._register(name, samples)

    def play(self, name):
        if not self.muted and self.available and name in self.sounds:
            self.sounds[name].play()

    def toggle_mute(self):
        self.muted = not self.muted
        if self.muted and self.available:
            pygame.mixer.stop()
        return self.muted

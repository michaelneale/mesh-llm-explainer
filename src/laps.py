from dataclasses import dataclass
from typing import Callable

from easing import linear, smoothstep
from shots import SHOTS
from timing import frame

MACHINES = 10


def _gentle_start(t):
    return smoothstep(t) * 0.35 + t * 0.65


@dataclass
class Lap:
    first: int
    last: int
    origin: float
    destination: float
    ease: Callable = linear

    def position(self, at_frame):
        progress = (at_frame - self.first) / (self.last - self.first)
        return self.origin + (self.destination - self.origin) * self.ease(progress)

    def visits(self):
        return [
            (stop, f)
            for f in range(self.first, self.last + 1)
            for stop in range(-1, 4 * MACHINES)
            if self.position(f - 1) < stop / MACHINES <= self.position(f)
        ]


EXPLAINED_LAP = Lap(
    frame("has to go through"), frame("back to the start", end=True) + 4, -0.035, 1, _gentle_start
)
COUNTED_LAP = Lap(frame("Ten machines") - 2, frame("ten trips", end=True) + 8, 1, 2, smoothstep)
FAST_LAPS = [
    Lap(start, start + 11, 2 + i, 3 + i)
    for i, start in enumerate(frame("On a fast network") + 10 + i * 14 for i in range(5))
]
SLOW_LAP = Lap(frame("On a slower one") + 4, SHOTS["laps"][1] + 4, 7, 7.86)

TRIP_FRAMES = [f for stop, f in COUNTED_LAP.visits() if stop > MACHINES]

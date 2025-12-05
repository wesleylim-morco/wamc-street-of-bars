from dataclasses import dataclass
from typing import Callable, List


@dataclass
class LDR:
    value: int = 50
    dusk_threshold: int = 30
    lights_on: bool = False

    def compute(self):
        self.lights_on = self.value <= self.dusk_threshold


@dataclass
class AirQuality:
    value: int = 50
    threshold_good: int = 50
    threshold_moderate: int = 100
    status: str = "Good"

    def compute(self):
        if self.value < self.threshold_good:
            self.status = "Good"
        elif self.value < self.threshold_moderate:
            self.status = "Moderate"
        else:
            self.status = "Unhealthy"


@dataclass
class Crowd:
    value: int = 0

    # more complex logic could be added here
    def compute(self):
        pass


class OwnerModel:
    def __init__(self):
        self.ldr = LDR()
        self.air = AirQuality()
        self.crowd = Crowd()

        self._observers: List[Callable] = []

    # ---------------------------------------------------------
    # OBSERVER REGISTRATION
    # ---------------------------------------------------------
    def add_observer(self, callback: Callable):
        if callback not in self._observers:
            self._observers.append(callback)

    def _notify(self):
        for callback in self._observers:
            callback()

    # ---------------------------------------------------------
    # SETTERS
    # ---------------------------------------------------------
    def set_ldr(self, value: int):
        self.ldr.value = value
        self.recompute()

    def set_dusk_threshold(self, threshold: int):
        self.ldr.dusk_threshold = threshold
        self.recompute()

    def set_air(self, value: int):
        self.air.value = value
        self.recompute()

    def set_crowd(self, value: int):
        self.crowd.value = value
        self.recompute()

    # ---------------------------------------------------------
    # COMPUTATION / NOTIFY
    # ---------------------------------------------------------
    def recompute(self):
        self.ldr.compute()
        self.air.compute()
        self._notify()

    @property
    def lights_on(self):
        return self.ldr.lights_on

    @property
    def air_status(self):
        return self.air.status

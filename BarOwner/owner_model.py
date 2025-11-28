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
    value: int = 60
    warn_threshold: int = 100
    alert_threshold: int = 150
    status: str = "Fresh"

    def compute(self):
        if self.value >= self.alert_threshold:
            self.status = "URGENT – Ventilate now!"
        elif self.value >= self.warn_threshold:
            self.status = "Open windows / ventilation recommended"
        else:
            self.status = "Fresh"


@dataclass
class Camera:
    crowd_count: int = 10
    incident_flag: bool = False

    @property
    def alert(self):
        return self.incident_flag or self.crowd_count > 100


class OwnerModel:
    def __init__(self):
        self.ldr = LDR()
        self.air = AirQuality()
        self.cam = Camera()
        self.observers: List[Callable[[], None]] = []

        #  DO NOT NOTIFY OBSERVERS YET — view not ready
        self.ldr.compute()
        self.air.compute()

    # Add observer
    def add_observer(self, fn: Callable[[], None]):
        self.observers.append(fn)

        # NEW FIX — when a controller subscribes, send initial update HERE
        fn()

    def _notify(self):
        for fn in self.observers:
            fn()

    # setters
    def set_ldr(self, value: int):
        self.ldr.value = value
        self.recompute()

    def set_air(self, value: int):
        self.air.value = value
        self.recompute()

    def set_camera(self, crowd=None, incident=None):
        if crowd is not None:
            self.cam.crowd_count = crowd
        if incident is not None:
            self.cam.incident_flag = incident
        self.recompute()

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

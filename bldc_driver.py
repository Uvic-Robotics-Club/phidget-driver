#!/usr/bin/env python3
"""
Phidget BLDC motor bring-up test (VINT Hub, port 1).
"""
import signal
import time
from dataclasses import dataclass

from Phidget22.Phidget import *
from Phidget22.PhidgetException import PhidgetException
from Phidget22.Devices.BLDCMotor import BLDCMotor


@dataclass
class MotorConfig:
    """Everything you might want to tune, kept out of the logic below."""
    hub_port: int = 1              # VINT Hub port the controller is plugged into (0-5)
    channel: int = 0               # 0 unless the board has multiple motor channels
    hub_serial: int = -1           # -1 = match any hub. Yours is 757580; set it if you ever have 2+ hubs
    current_limit_a: float = 0.5   # conservative; supply limit unknown. Only applied if the board supports it
    max_velocity: float = 0.4      # hard clamp on commanded velocity (0..1, fraction of full speed)
    acceleration: float = 0.5      # how fast velocity changes per second (0.5 = ~2 s from 0 to full)
    braking_strength: float = 1.0  # 0 = coast to a stop, 1 = full brake
    failsafe_ms: int = 1000        # board stops the motor if it hears nothing for this long
    attach_timeout_ms: int = 5000  # startup only: how long to wait for the device before giving up
    rescale_factor: float = 1 / 558 # 1.0 = raw commutations; current value was calibrated
    data_interval_ms: int = 100    # how often position/velocity updates arrive


class MotorDriver:
    """Controls one BLDC motor channel. For 4 motors, make 4 of these (one per hub port)."""

    def __init__(self, cfg: MotorConfig):
        self.cfg = cfg
        self.motor = BLDCMotor()   # one Phidget "channel" object = one motor

        # Tell the library WHICH device to open (addressing).
        self.motor.setHubPort(cfg.hub_port)
        self.motor.setChannel(cfg.channel)
        if cfg.hub_serial != -1:
            self.motor.setDeviceSerialNumber(cfg.hub_serial)

        # Register event handlers BEFORE opening, or you can miss the first attach event.
        self.motor.setOnAttachHandler(self._on_attach)
        self.motor.setOnDetachHandler(self._on_detach)
        self.motor.setOnErrorHandler(self._on_error)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def connect(self):
        """Open the channel and wait for the device. Raises PhidgetException on timeout."""
        self.motor.openWaitForAttachment(self.cfg.attach_timeout_ms)

    def close(self):
        """Safe shutdown: stop the motor if we can, then always release the channel."""
        try:
            # If the device never attached (or was unplugged), sending a command would
            # raise "Device not Attached" and hide the real error, so check first.
            if self.motor.getAttached():
                self.stop()
        except PhidgetException:
            pass
        finally:
            self.motor.close()

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------
    def set_velocity(self, v: float):
        """Command a velocity from - to +. Anything beyond +/-max_velocity is clamped,
        so a bad input can't exceed the speed limit you chose."""
        v = max(-self.cfg.max_velocity, min(self.cfg.max_velocity, v))
        self.motor.setTargetVelocity(v)
        self.heartbeat()

    def heartbeat(self):
        """Keep the failsafe from tripping without changing the velocity. Used in this bench test only."""
        if self.cfg.failsafe_ms > 0:
            self.motor.resetFailsafe()

    def stop(self):
        """Command zero velocity. Braking strength decides whether it brakes or coasts."""
        self.motor.setTargetVelocity(0)
        self.heartbeat()

    def wait(self, seconds: float, period: float = 0.2):
        """Sleep while keeping the failsafe fed."""
        t_end = time.time() + seconds
        while time.time() < t_end:
            self.heartbeat()
            time.sleep(period)

    # ------------------------------------------------------------------
    # Telemetry
    # ------------------------------------------------------------------
    def status(self) -> str:
        """Current state as a printable string. Velocity is a fraction of full speed (-1..1),
        position is in the board's units (depends on its rescale factor)."""
        m = self.motor
        return f"vel={m.getVelocity():+.2f}  pos={m.getPosition():.2f}"

    # ------------------------------------------------------------------
    # Event callbacks (called by the Phidget library, not by us)
    # ------------------------------------------------------------------
    def _on_attach(self, ch):
        """Fires on the first connection AND on every reconnect (cable bump, hub reboot).
        Settings are applied here so a reconnect never leaves the board on its defaults."""
        print(f"Attached: {ch.getDeviceName()} (serial {ch.getDeviceSerialNumber()})")
        self._configure(ch)

    def _on_detach(self, ch):
        """Fires when the device disappears while we're running.
        For now just a print. In reality: flag a fault, publish a diagnostic,
        and stop commanding."""
        print("Detached")

    def _on_error(self, ch, code, description):
        """Board-reported errors (overcurrent, overtemperature, etc). Print for now,
        later route these into diagnostics."""
        print(f"Phidget error {code}: {description}")

    def _configure(self, ch):
        """Apply safe settings. Every setting is attempted independently, so a feature
        this board doesn't have prints a note instead of crashing the whole startup."""
        c = self.cfg

        def try_set(name, fn):
            try:
                fn()
                print(f"  set {name}")
            except (PhidgetException, AttributeError) as e:
                print(f"  note: {name} not applied ({getattr(e, 'details', e)})")

        # Order matters: safety limits first, so they're active before any velocity command.
        try_set("current limit", lambda: ch.setCurrentLimit(c.current_limit_a))
        try_set("acceleration", lambda: ch.setAcceleration(c.acceleration))
        try_set("braking strength", lambda: ch.setTargetBrakingStrength(c.braking_strength))

        if c.failsafe_ms > 0:
            try_set("failsafe", lambda: ch.enableFailsafe(c.failsafe_ms))

        try_set("rescale factor", lambda: ch.setRescaleFactor(c.rescale_factor))
        try_set("data interval", lambda: ch.setDataInterval(c.data_interval_ms))


def main():
    TEST_VELOCITY = 0.4   # actual speed is still clamped by cfg.max_velocity
    RUN_SECONDS = 4
    SETTLE_SECONDS = 1.5  # time to decelerate/brake after the stop command

    driver = MotorDriver(MotorConfig())

    # Ctrl+C sets a flag instead of killing the script mid-command, so the stop
    # sequence below still runs and the motor gets stopped.
    running = True
    def handle_sigint(sig, frame):
        nonlocal running
        running = False
    signal.signal(signal.SIGINT, handle_sigint)

    try:
        driver.connect()

        print(f"Ramping to {TEST_VELOCITY}")
        driver.set_velocity(TEST_VELOCITY)   # acceleration setting ramps this up gradually

        t_end = time.time() + RUN_SECONDS
        while running and time.time() < t_end:
            driver.heartbeat()               # keep the failsafe happy during the test
            print(driver.status())
            time.sleep(0.25)

        print("Stopping")
        driver.stop()

        # Keep heartbeating while the motor settles: a plain sleep longer than
        # failsafe_ms would trip the failsafe (error 4108).
        t_end = time.time() + SETTLE_SECONDS
        while time.time() < t_end:
            driver.heartbeat()
            time.sleep(0.25)
        print(driver.status())               # velocity should read ~0

    except PhidgetException as e:
        # e.code / e.details give the real reason (e.g. access denied, no matching device)
        print(f"Phidget exception {e.code}: {e.details}")
    finally:
        driver.close()                       # always runs, even after errors or Ctrl+C


if __name__ == "__main__":
    main()
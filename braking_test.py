#!/usr/bin/env python3
"""braking_diagnosis.py: why did braking 1.0 coast farther than braking 0?

For every (acceleration, braking strength) pair it measures:
  - coast distance after the stop command (rotations, corrected for the 100 ms
    position-update lag)
  - time until the rotor stops moving
  - the braking strength the BOARD reports after the stop (vs the target we set)
Trials are interleaved so warm-up and order effects don't bias one setting.

Needs the MotorDriver with wait()/heartbeat() from bldc_driver.py.
Watch the bench supply voltage: braking can push it up (regeneration).
"""
import math
import time

from bldc_driver import MotorDriver, MotorConfig

ACCELERATIONS = [0.5, 5.0]
BRAKING = [0.0, 0.5, 1.0]
TRIALS = 3
RUN_V = 0.4
RUN_S = 2.5          # time to reach steady speed
SETTLE_S = 3.0       # time to come to rest
WHEEL_DIAMETER_M = 0.250

pos_events = []      # (monotonic time, position) from the board's PositionChange event
brake_events = []    # (monotonic time, reported braking strength)


def attach_listeners(motor):
    """Record board events. The handlers run on the library's thread."""
    def on_pos(ch, position):
        pos_events.append((time.monotonic(), position))

    def on_brake(ch, strength):
        brake_events.append((time.monotonic(), strength))

    for setter, fn in (("setOnPositionChangeHandler", on_pos),
                       ("setOnBrakingStrengthChangeHandler", on_brake)):
        try:
            getattr(motor, setter)(fn)
        except AttributeError:
            print(f"note: {setter} not available on this library/board")


def position_at(t_stop):
    """Estimate the position at the moment of the stop command. Reported positions lag
    by up to one data interval (100 ms), so extrapolate the last second of steady motion."""
    window = [e for e in pos_events if t_stop - 1.0 <= e[0] <= t_stop]
    if len(window) < 2:
        return None
    (t0, p0), (t1, p1) = window[0], window[-1]
    slope = (p1 - p0) / (t1 - t0)
    return p1 + slope * (t_stop - t1)


def one_trial(driver, accel, bs):
    m = driver.motor
    pos_events.clear()
    brake_events.clear()

    m.setAcceleration(accel)
    m.setTargetBrakingStrength(bs)

    driver.set_velocity(RUN_V)
    driver.wait(RUN_S)

    t_stop = time.monotonic()
    p_stop = position_at(t_stop)
    driver.stop()
    driver.wait(SETTLE_S)

    final = m.getPosition()
    coast = None if p_stop is None else final - p_stop

    # time to rest = last position event that still differed from the final position
    moving = [t for t, p in pos_events if t >= t_stop and abs(p - final) > 0.002]
    t_rest = (max(moving) - t_stop) if moving else 0.0

    reported = m.getBrakingStrength()
    changes = [(round(t - t_stop, 2), v) for t, v in brake_events if t >= t_stop]
    return coast, t_rest, reported, changes


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def main():
    driver = MotorDriver(MotorConfig())
    attach_listeners(driver.motor)       # before connect, like the other handlers
    circ = math.pi * WHEEL_DIAMETER_M
    results = {}    # (accel, bs) -> list of trial tuples

    try:
        driver.connect()

        # Drive mode (coast vs forced braking) may exist on this board. Print it if so.
        try:
            print("Drive mode:", driver.motor.getDriveMode())
        except Exception as e:
            print(f"Drive mode not available ({type(e).__name__})")

        for trial_no in range(TRIALS):                    # interleaved on purpose
            for accel in ACCELERATIONS:
                for bs in BRAKING:
                    r = one_trial(driver, accel, bs)
                    results[(accel, bs)] = results.get((accel, bs), []) + [r]
                    coast = "n/a" if r[0] is None else f"{r[0]:.3f}"
                    print(f"trial {trial_no + 1}  accel={accel:<4} brake={bs:<3} "
                          f"coast={coast} rot  rest_in={r[1]:.2f}s  "
                          f"board_reports_brake={r[2]}  brake_events={r[3]}")
    finally:
        driver.close()

    print("\n accel  brake   coast (rot)   coast (mm)   time to rest (s)   board-reported brake")
    for (accel, bs), trials in sorted(results.items()):
        c = mean([t[0] for t in trials])
        tr = mean([t[1] for t in trials])
        rep = sorted({t[2] for t in trials})
        print(f" {accel:<5}  {bs:<4}   {c:8.3f}      {c * circ * 1000:7.0f}      "
              f"{tr:8.2f}           {rep}")


if __name__ == "__main__":
    main()
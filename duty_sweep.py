import time
from bldc_driver import MotorDriver, MotorConfig

DUTIES = [0.05, 0.10, 0.15, 0.20, 0.30, 0.40]
SETTLE_S = 1.5       # let the acceleration ramp finish
MEASURE_S = 2.0
MOVING_THRESHOLD = 0.02   # rot/s below this counts as "not moving"


def main():
    driver = MotorDriver(MotorConfig())
    rows = []
    try:
        driver.connect()
        for d in DUTIES:
            driver.set_velocity(d)
            driver.wait(SETTLE_S)
            p0, t0 = driver.motor.getPosition(), time.time()
            driver.wait(MEASURE_S)
            p1, t1 = driver.motor.getPosition(), time.time()
            rows.append((d, (p1 - p0) / (t1 - t0)))
        driver.stop()
        driver.wait(1.5)
    finally:
        driver.close()

    print("\n duty   rot/s   rot/s per 1.0 duty")
    for d, rps in rows:
        print(f" {d:4.2f}  {rps:6.3f}   {rps / d:6.2f}")
    moving = [d for d, rps in rows if abs(rps) > MOVING_THRESHOLD]
    print(f"\nLowest duty that moved the motor: {min(moving) if moving else 'none'}")


if __name__ == "__main__":
    main()
import time
from bldc_driver import MotorDriver, MotorConfig


def run_phase(driver, v, seconds=2.0):
    start = driver.motor.getPosition()
    driver.set_velocity(v)
    driver.wait(seconds)
    driver.stop()
    driver.wait(1.5)                       # let it settle
    return driver.motor.getPosition() - start


def main():
    driver = MotorDriver(MotorConfig())
    try:
        driver.connect()
        fwd = run_phase(driver, +0.3)
        rev = run_phase(driver, -0.3)
        print(f"forward : {fwd:+.3f} rot")
        print(f"reverse : {rev:+.3f} rot")
        print(f"net     : {fwd + rev:+.3f} rot (close to 0 if symmetric)")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
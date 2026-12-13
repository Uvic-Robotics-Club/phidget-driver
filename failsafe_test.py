"""Usage:  python failsafe_test.py crash   |   python failsafe_test.py hang

crash: the process is SIGKILLed mid-run (no cleanup). The motor should stop by
       itself within about failsafe_ms (1 s).
hang:  the process stays alive but stops heartbeating. The motor should stop in
       about 1 s and you should see error 4108. Afterwards we try to command it
       again to see whether the board accepts commands once failsafe has tripped.
"""
import os
import signal
import sys
import time

from Phidget22.PhidgetException import PhidgetException
from bldc_driver import MotorDriver, MotorConfig


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "crash"
    driver = MotorDriver(MotorConfig())
    try:
        driver.connect()
        print("Spinning at 0.3 for 3 s. Watch the motor.")
        driver.set_velocity(0.3)
        driver.wait(3)

        if mode == "crash":
            print("Simulating a crash NOW (SIGKILL). Motor should stop within ~1 s.")
            sys.stdout.flush()
            os.kill(os.getpid(), signal.SIGKILL)   # no finally block runs

        elif mode == "hang":
            print("Simulating a hang NOW: no heartbeats for 4 s.")
            time.sleep(4)                          # failsafe should trip at ~1 s
            print("Trying to command the motor again after the trip...")
            try:
                driver.set_velocity(0.3)
                print("  accepted: the board recovered without reopening the channel")
            except PhidgetException as e:
                print(f"  rejected ({e.code}: {e.details}): the channel must be reopened")
            driver.wait(1.5)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
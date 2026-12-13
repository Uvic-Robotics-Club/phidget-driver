from bldc_driver import MotorDriver, MotorConfig
import math, time

WHEEL_DIAMETER_M = 0.250   # <- your measured value; adjust after verification

d = MotorDriver(MotorConfig(failsafe_ms=0, braking_strength=0.0,
                            rescale_factor=1/558))
try:
    d.connect()
    start = d.motor.getPosition()
    print("Roll the wheel by hand. Ctrl+C to stop.")
    while True:
        rot = d.motor.getPosition() - start
        print(f"rotations={rot:+.3f}   distance={rot * math.pi * WHEEL_DIAMETER_M:+.3f} m")
        time.sleep(0.2)
except KeyboardInterrupt:
    pass
finally:
    d.close()
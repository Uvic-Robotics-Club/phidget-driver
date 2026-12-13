from bldc_driver import MotorDriver, MotorConfig

# Failsafe off and braking off so the shaft turns freely by hand
d = MotorDriver(MotorConfig(failsafe_ms=0, braking_strength=0.0))
try:
    d.connect()
    results = []
    for i in range(3):
        input(f"Turn {i+1}: mark the wheel, press Enter, then rotate it exactly 1 full turn by hand")
        start = d.motor.getPosition()
        input("Press Enter when you've completed exactly 1 turn")
        results.append(abs(d.motor.getPosition() - start))
    avg = sum(results) / len(results)
    print(f"counts per wheel rotation: {avg:.1f}  ->  rescale_factor = {1/avg:.6f}")
finally:
    d.close()    # runs even on Ctrl+C
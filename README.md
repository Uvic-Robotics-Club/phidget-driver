# Phidget BLDC Drive Bring-up

Bench bring-up scripts for the rover's drive motors: a Phidget brushless DC controller on a VINT Hub, driven from Python with the Phidget22 library. Used to find the API calls, safe settings and calibration values before building the ROS2 drive stack.

## Hardware
- **Motor controller:** [Brushless DC Motor Phidget (DCC1100_0)](https://www.phidgets.com/?prodid=1013), connected through a 6-port VINT Hub (USB to the host)
- **Motor:** [NEMA23 Brushless Motor with 47:1 Gearbox (DCM4110_1)](https://www.phidgets.com/?prodid=1345): 24 V, 4 poles, hall sensors, gear ratio about 46.66:1

## Setup
Windows + WSL setup, Jetson/Docker notes and bench test results: [link to setup page](https://github.com/Uvic-Robotics-Club/phidget-driver/wiki/setup-phidget-motor)

## Key values
- `rescale_factor = 1/558` (position in wheel rotations). This matches the expected 6 hall transitions x 2 pole pairs x 46.66 gear ratio, about 560.
- `max_velocity = 0.4`, `acceleration = 0.5`, `braking_strength = 1.0`, `failsafe_ms = 1000`, `data_interval_ms = 100`
- Wheel diameter 250 mm is provisional (ruler measurement). Re-measure under load.

## Known limits of this board
- No software current limit. Use the power supply's limit.
- Velocity is a duty cycle (-1 to 1), not RPM.
- Position updates at most every 100 ms and is relative to when the channel opened.
- Stop distance is set by the acceleration setting. Braking strength showed no effect unloaded.

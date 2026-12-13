from Phidget22.Devices.TemperatureSensor import TemperatureSensor

t = TemperatureSensor()
t.setHubPort(1)
t.setChannel(0)
t.openWaitForAttachment(5000)
print(f"Board temperature: {t.getTemperature():.1f} C")
t.close()
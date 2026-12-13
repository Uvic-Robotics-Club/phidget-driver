import time
from Phidget22.Devices.Manager import Manager

def on_attach(manager, ch):
    print(f"{ch.getChannelClassName():20} hub_serial={ch.getDeviceSerialNumber()} "
          f"port={ch.getHubPort()} channel={ch.getChannel()} name={ch.getDeviceName()}")

m = Manager()
m.setOnAttachHandler(on_attach)
m.open()
time.sleep(3)
m.close()
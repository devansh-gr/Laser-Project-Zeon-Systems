from pipettelazerdetector import SensorHub, Sensor

hub = SensorHub()
hub.add_sensor(Sensor('tip', type='digital', backend='advantech',
                       device='USB-4750,BID#0', port=0, bit=0))

hub.connect()
print(hub.read('tip'))
hub.disconnect()

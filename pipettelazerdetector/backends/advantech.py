import sys
sys.path.append('/opt/advantech/examples/Python')

from .base import BackendBase


class AdvantechBackend(BackendBase):
    """Advantech USB DAQ backend using DAQNavi InstantDiCtrl."""

    def __init__(self):
        self._ctrls = {}

    def connect(self) -> None:
        pass  # connections are opened lazily on first read

    def disconnect(self) -> None:
        for ctrl in self._ctrls.values():
            ctrl.dispose()
        self._ctrls.clear()

    def _ctrl(self, device: str):
        if device not in self._ctrls:
            from Automation.BDaq.InstantDiCtrl import InstantDiCtrl
            self._ctrls[device] = InstantDiCtrl(device)
        return self._ctrls[device]

    def read(self, sensor) -> object:
        from Automation.BDaq.BDaqApi import BioFailed
        device = sensor.config.get('device', 'USB-4750,BID#0')
        port   = sensor.config.get('port', 0)
        bit    = sensor.config.get('bit', 0)

        ret, data = self._ctrl(device).readAny(port, 1)
        if BioFailed(ret):
            raise IOError(f"Advantech read failed on {device}: {ret.value:#x}")

        return (data[0] >> bit) & 1 if sensor.type == 'digital' else data[0]

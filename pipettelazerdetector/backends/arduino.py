from .base import BackendBase


class ArduinoBackend(BackendBase):
    """Arduino serial backend. Not yet implemented."""

    def connect(self) -> None:
        raise NotImplementedError("Arduino backend not yet implemented")

    def disconnect(self) -> None:
        raise NotImplementedError("Arduino backend not yet implemented")

    def read(self, sensor) -> object:
        raise NotImplementedError("Arduino backend not yet implemented")

from .base import BackendBase


class RPiBackend(BackendBase):
    """Raspberry Pi GPIO backend. Not yet implemented."""

    def connect(self) -> None:
        raise NotImplementedError("RPi GPIO backend not yet implemented")

    def disconnect(self) -> None:
        raise NotImplementedError("RPi GPIO backend not yet implemented")

    def read(self, sensor) -> object:
        raise NotImplementedError("RPi GPIO backend not yet implemented")

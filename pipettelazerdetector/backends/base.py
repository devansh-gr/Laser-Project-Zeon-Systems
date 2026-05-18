from abc import ABC, abstractmethod


class BackendBase(ABC):
    @abstractmethod
    def connect(self) -> None:
        """Open connection to hardware."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection and release resources."""

    @abstractmethod
    def read(self, sensor) -> object:
        """Read current value from sensor."""

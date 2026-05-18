from .advantech import AdvantechBackend
from .arduino   import ArduinoBackend
from .rpi       import RPiBackend

REGISTRY = {
    'advantech': AdvantechBackend,
    'arduino':   ArduinoBackend,
    'rpi':       RPiBackend,
}

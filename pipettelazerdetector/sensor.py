class Sensor:
    """A physical sensor with a name, type, backend, and backend-specific config."""

    def __init__(self, name: str, *, type: str, backend: str, **config):
        self.name    = name
        self.type    = type    # 'digital' | 'analog'
        self.backend = backend # 'advantech' | 'arduino' | 'rpi'
        self.config  = config

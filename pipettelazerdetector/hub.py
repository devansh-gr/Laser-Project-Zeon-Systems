import csv
import time
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from .sensor import Sensor
from .backends import REGISTRY


class SensorHub:
    """Unified interface for reading industrial sensors across multiple backends."""

    def __init__(self):
        self._sensors:  dict[str, Sensor] = {}
        self._backends: dict[str, object] = {}

    def add_sensor(self, sensor: Sensor) -> None:
        """Register a sensor. Instantiates its backend if not already present."""
        self._sensors[sensor.name] = sensor
        if sensor.backend not in self._backends:
            cls = REGISTRY.get(sensor.backend)
            if cls is None:
                raise ValueError(f"Unknown backend: {sensor.backend!r}")
            self._backends[sensor.backend] = cls()

    def connect(self) -> None:
        """Connect all registered backends."""
        for backend in self._backends.values():
            backend.connect()

    def disconnect(self) -> None:
        """Disconnect all backends and release resources."""
        for backend in self._backends.values():
            backend.disconnect()
        self._backends.clear()

    def read(self, sensor_name: str) -> object:
        """Return the current value of a sensor."""
        sensor = self._sensors[sensor_name]
        return self._backends[sensor.backend].read(sensor)

    def stream(self, sensor_name: str, callback: Callable, interval: float = 0.1):
        """Read a sensor in a background thread, calling callback(name, value, timestamp).

        Returns a stop callable. Call it to halt the stream.
        """
        stop = threading.Event()

        def _run():
            while not stop.is_set():
                value = self.read(sensor_name)
                ts    = datetime.now().isoformat(timespec='milliseconds')
                callback(sensor_name, value, ts)
                stop.wait(interval)

        threading.Thread(target=_run, daemon=True).start()
        return stop.set

    def log(self, sensor_name: str, csv_path: str, interval: float = 0.1):
        """Stream sensor readings to a CSV file (timestamp, sensor, value).

        Returns a stop callable. Call it to halt logging and close the file.
        """
        path = Path(csv_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        f      = open(path, 'w', newline='')
        writer = csv.writer(f)
        writer.writerow(['timestamp', 'sensor', 'value'])

        def _cb(name, value, ts):
            writer.writerow([ts, name, value])
            f.flush()

        stop_stream = self.stream(sensor_name, _cb, interval)

        def _stop():
            stop_stream()
            f.close()

        return _stop

    def plot(self, sensor_name: str, window_secs: int = 30, interval_ms: int = 100) -> None:
        """Show a live time series plot of a sensor. Blocks until the window is closed."""
        from collections import deque
        import matplotlib.pyplot as plt
        import matplotlib.animation as animation

        sensor  = self._sensors[sensor_name]
        maxpts  = int(window_secs * 1000 / interval_ms)
        t_buf   = deque(maxlen=maxpts)
        v_buf   = deque(maxlen=maxpts)
        t0      = time.time()

        fig, ax = plt.subplots(figsize=(13, 4))
        fig.patch.set_facecolor('#1e1e2e')
        ax.set_facecolor('#1e1e2e')

        line,  = ax.step([], [], color='#89b4fa', linewidth=2, where='post')
        badge  = ax.text(0.01, 0.92, '', transform=ax.transAxes,
                         fontsize=13, fontweight='bold', va='top')

        is_digital = sensor.type == 'digital'
        if is_digital:
            ax.set_ylim(-0.3, 1.3)
            ax.set_yticks([0, 1])
            ax.set_yticklabels(['0', '1'], color='#cdd6f4')

        ax.set_xlabel('Elapsed time (s)', color='#cdd6f4')
        ax.set_title(f'{sensor_name}  [{sensor.backend}]', color='#cdd6f4', fontsize=13)
        ax.tick_params(colors='#cdd6f4')
        for sp in ax.spines.values():
            sp.set_edgecolor('#45475a')
        ax.grid(axis='y', color='#45475a', linestyle='--', alpha=0.5)
        plt.tight_layout()

        def _update(_):
            val     = self.read(sensor_name)
            elapsed = time.time() - t0
            t_buf.append(elapsed)
            v_buf.append(val)
            line.set_data(list(t_buf), list(v_buf))
            ax.set_xlim(max(0.0, elapsed + 1 - window_secs), elapsed + 1)
            if is_digital:
                badge.set_text(f'● {val}')
                badge.set_color('#a6e3a1' if val else '#f38ba8')
            return line, badge

        animation.FuncAnimation(fig, _update, interval=interval_ms,
                                 blit=True, cache_frame_data=False)
        plt.show()

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *_):
        self.disconnect()

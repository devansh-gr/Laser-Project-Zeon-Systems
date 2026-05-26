#!/usr/bin/env python3
"""Q4X live plot: reads the Arduino CSV serial stream (timestamp_ms,voltage,
raw_adc) in a background thread, shows a rolling time-series, and logs every
sample to a timestamped CSV.

The Q4X gray-wire analog output is a linear scaling of the distance the sensor
shows on its display. Fill in the two calibration points below to plot in mm;
until then the plot stays in volts.
"""
import os
import csv
import sys
import time
import signal
import threading
from datetime import datetime
from collections import deque

import serial
from serial.tools import list_ports
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# ── config ───────────────────────────────────────────────────────────────────
BAUD        = 115200
WINDOW_SECS = 30      # seconds of history shown in the rolling window
REDRAW_MS   = 50      # plot refresh interval (~20 fps); data still logged at 100 Hz

# ── calibration: volts → distance (mm) ───────────────────────────────────────
# The analog output is linear, so two measured points define the whole mapping.
# Procedure: put the target at a known distance, read the steady voltage off
# this plot (or the sensor display), record both; repeat at a second distance.
# Then set CALIBRATED = True and fill in the two points.
CALIBRATED = False
CAL_P1 = (0.0, 0.0)     # (voltage, distance_mm) at point 1
CAL_P2 = (10.0, 100.0)  # (voltage, distance_mm) at point 2


def volts_to_mm(v):
    (v1, d1), (v2, d2) = CAL_P1, CAL_P2
    slope = (d2 - d1) / (v2 - v1)
    return d1 + (v - v1) * slope


# ── serial port discovery ────────────────────────────────────────────────────
def find_port():
    ports = list_ports.comports()
    for p in ports:
        desc = (p.description or '').lower()
        if 'arduino' in desc or 'acm' in desc or 'usb serial' in desc:
            return p.device
    for p in ports:
        if 'ttyACM' in p.device or 'ttyUSB' in p.device:
            return p.device
    return None


# ── shared state between reader thread and plot ──────────────────────────────
maxpts = int(WINDOW_SECS * 1000 / 10)   # data arrives at ~100 Hz (10 ms period)
t_buf = deque(maxlen=maxpts)
y_buf = deque(maxlen=maxpts)
lock = threading.Lock()
running = {'on': True}
stats = {'count': 0, 'min': float('inf'), 'max': float('-inf')}


def reader_thread(ser, writer, csvfile, t0):
    while running['on']:
        try:
            raw = ser.readline().decode('ascii', errors='replace').strip()
        except serial.SerialException:
            break
        if not raw:
            continue
        parts = raw.split(',')
        if len(parts) != 3:
            continue
        try:
            arduino_ms = int(parts[0])
            voltage = float(parts[1])
            raw_adc = int(parts[2])
        except ValueError:
            continue  # header or partial line

        value = volts_to_mm(voltage) if CALIBRATED else voltage
        elapsed = time.time() - t0
        host_ts = datetime.now().isoformat(timespec='milliseconds')
        writer.writerow([host_ts, arduino_ms, f'{voltage:.4f}', raw_adc])
        csvfile.flush()

        with lock:
            t_buf.append(elapsed)
            y_buf.append(value)
            stats['count'] += 1
            stats['min'] = min(stats['min'], value)
            stats['max'] = max(stats['max'], value)


def main():
    port = find_port()
    if port is None:
        print("No serial port found. Is the Arduino plugged in?", file=sys.stderr)
        sys.exit(1)
    try:
        ser = serial.Serial(port, BAUD, timeout=1)
    except serial.SerialException as e:
        print(f"Could not open {port}: {e}", file=sys.stderr)
        sys.exit(1)

    time.sleep(2)            # let the Arduino reset after the port opens
    ser.reset_input_buffer()

    out_path = datetime.now().strftime('q4x_log_%Y-%m-%d_%H%M%S.csv')
    csvfile = open(out_path, 'w', newline='')
    writer = csv.writer(csvfile)
    writer.writerow(['host_timestamp', 'arduino_ms', 'voltage', 'raw_adc'])

    units = 'mm' if CALIBRATED else 'V'
    t0 = time.time()

    t = threading.Thread(
        target=reader_thread, args=(ser, writer, csvfile, t0), daemon=True
    )
    t.start()

    # ── plot setup (matches tip_monitor.py styling) ──────────────────────────
    fig, ax = plt.subplots(figsize=(13, 5))
    fig.patch.set_facecolor('#1e1e2e')
    ax.set_facecolor('#1e1e2e')

    line, = ax.plot([], [], color='#89b4fa', linewidth=1.8)
    val_text = ax.text(
        0.01, 0.95, '', transform=ax.transAxes,
        fontsize=14, fontweight='bold', va='top', color='#f9e2af'
    )

    label = 'Distance (mm)' if CALIBRATED else 'Output (V)  — uncalibrated, raw voltage'
    ax.set_xlabel('Elapsed time (s)', color='#cdd6f4')
    ax.set_ylabel(label, color='#cdd6f4')
    ax.set_title('Q4X Laser Sensor — live', color='#cdd6f4', fontsize=14)
    ax.tick_params(colors='#cdd6f4')
    for spine in ax.spines.values():
        spine.set_edgecolor('#45475a')
    ax.grid(color='#45475a', linestyle='--', alpha=0.4)
    plt.tight_layout()

    def update(_frame):
        with lock:
            if not t_buf:
                return line, val_text
            xs = list(t_buf)
            ys = list(y_buf)
            last = ys[-1]
            ymin, ymax = stats['min'], stats['max']

        line.set_data(xs, ys)
        x_end = xs[-1] + 1
        ax.set_xlim(max(0.0, x_end - WINDOW_SECS), x_end)
        if ymax > ymin:
            pad = (ymax - ymin) * 0.1 or 0.1
            ax.set_ylim(ymin - pad, ymax + pad)
        val_text.set_text(f'{last:.3f} {units}')
        return line, val_text

    ani = animation.FuncAnimation(
        fig, update, interval=REDRAW_MS, blit=False, cache_frame_data=False
    )

    print(f"Connected to {port} @ {BAUD} baud")
    print(f"Plotting live ({units}). Logging to {out_path}")
    print("Close the window or press Ctrl+C to stop.\n")

    signal.signal(signal.SIGINT, lambda *_: running.update(on=False) or plt.close('all'))

    try:
        plt.show()
    finally:
        running['on'] = False
        time.sleep(0.2)
        ser.close()
        csvfile.close()
        print(f"\nStopped. {stats['count']} samples saved to {out_path}")


if __name__ == '__main__':
    main()

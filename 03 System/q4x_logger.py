#!/usr/bin/env python3
"""Q4X serial logger: reads CSV lines from the Arduino, logs them to a
timestamped file, and shows a live terminal display. Ctrl+C prints a summary.

Voltage-to-mm calibration is not done yet, so distance is reported as raw
voltage for now."""
import sys
import csv
import time
import signal
from datetime import datetime

import serial
from serial.tools import list_ports

BAUD = 115200


def find_port():
    ports = list_ports.comports()
    # Prefer an Arduino-like device by description, fall back to first ACM/USB.
    for p in ports:
        desc = (p.description or '').lower()
        if 'arduino' in desc or 'acm' in desc or 'usb serial' in desc:
            return p.device
    for p in ports:
        if 'ttyACM' in p.device or 'ttyUSB' in p.device:
            return p.device
    return None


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

    # Give the Arduino a moment to reset after the serial connection opens.
    time.sleep(2)
    ser.reset_input_buffer()

    out_path = datetime.now().strftime('q4x_log_%Y-%m-%d_%H%M%S.csv')
    csvfile = open(out_path, 'w', newline='')
    writer = csv.writer(csvfile)
    writer.writerow(['host_timestamp', 'arduino_ms', 'voltage', 'raw_adc'])

    print(f"Connected to {port} @ {BAUD} baud")
    print(f"Logging to {out_path}  —  press Ctrl+C to stop\n")

    count = 0
    start = time.time()
    last_rate_t = start
    last_rate_count = 0
    rate = 0.0
    vmin = float('inf')
    vmax = float('-inf')
    vsum = 0.0

    running = {'on': True}

    def stop(_sig, _frame):
        running['on'] = False

    signal.signal(signal.SIGINT, stop)

    try:
        while running['on']:
            raw_line = ser.readline().decode('ascii', errors='replace').strip()
            if not raw_line:
                continue
            parts = raw_line.split(',')
            if len(parts) != 3:
                continue
            try:
                arduino_ms = int(parts[0])
                voltage = float(parts[1])
                raw_adc = int(parts[2])
            except ValueError:
                # Header line or partial read — skip.
                continue

            host_ts = datetime.now().isoformat(timespec='milliseconds')
            writer.writerow([host_ts, arduino_ms, f'{voltage:.4f}', raw_adc])

            count += 1
            vsum += voltage
            vmin = min(vmin, voltage)
            vmax = max(vmax, voltage)

            now = time.time()
            if now - last_rate_t >= 0.5:
                rate = (count - last_rate_count) / (now - last_rate_t)
                last_rate_t = now
                last_rate_count = count

            sys.stdout.write(
                f"\r  distance: {voltage:6.3f} V   "
                f"rate: {rate:5.1f} Hz   "
                f"total: {count}        "
            )
            sys.stdout.flush()
    finally:
        ser.close()
        csvfile.close()

        duration = time.time() - start
        print("\n\n── summary ─────────────────────────")
        print(f"  duration:  {duration:.1f} s")
        print(f"  readings:  {count}")
        if count:
            print(f"  min:       {vmin:.4f} V")
            print(f"  max:       {vmax:.4f} V")
            print(f"  avg:       {vsum / count:.4f} V")
        print(f"  saved to:  {out_path}")


if __name__ == '__main__':
    main()

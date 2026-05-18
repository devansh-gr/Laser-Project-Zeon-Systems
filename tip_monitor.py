#!/usr/bin/env python3
import sys, os, csv, time, signal
from datetime import datetime
from collections import deque

import matplotlib.pyplot as plt
import matplotlib.animation as animation

sys.path.append('/opt/advantech/examples/Python')
from Automation.BDaq.InstantDiCtrl import InstantDiCtrl
from Automation.BDaq.BDaqApi import BioFailed

DEVICE      = 'USB-4750,BID#0'
CSV_PATH    = os.path.expanduser('~/Desktop/tip_detection_log.csv')
WINDOW_SECS = 30    # seconds of history shown in rolling window
POLL_MS     = 100   # milliseconds between reads (10 Hz)

# ── device ──────────────────────────────────────────────────────────────────
ctrl = InstantDiCtrl(DEVICE)

def read_idi0():
    ret, data = ctrl.readAny(0, 1)
    if BioFailed(ret):
        return None
    return (data[0] >> 0) & 1

# ── CSV ──────────────────────────────────────────────────────────────────────
os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
csvfile = open(CSV_PATH, 'w', newline='')
writer  = csv.writer(csvfile)
writer.writerow(['timestamp', 'idi0', 'state'])

# ── rolling buffers ──────────────────────────────────────────────────────────
maxpts = int(WINDOW_SECS * 1000 / POLL_MS)
t_buf  = deque(maxlen=maxpts)
v_buf  = deque(maxlen=maxpts)
t0     = time.time()

# ── plot setup ───────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(13, 4))
fig.patch.set_facecolor('#1e1e2e')
ax.set_facecolor('#1e1e2e')

line, = ax.step([], [], color='#89b4fa', linewidth=2, where='post')
status_text = ax.text(
    0.01, 0.92, '', transform=ax.transAxes,
    fontsize=13, fontweight='bold', va='top'
)

ax.set_ylim(-0.3, 1.3)
ax.set_yticks([0, 1])
ax.set_yticklabels(['0  — TIP DETECTED', '1  — NO TIP'], color='#cdd6f4', fontsize=11)
ax.set_xlabel('Elapsed time (s)', color='#cdd6f4')
ax.set_title('Q4X Tip Sensor  |  USB-4750 IDI0', color='#cdd6f4', fontsize=13)
ax.tick_params(colors='#cdd6f4')
for spine in ax.spines.values():
    spine.set_edgecolor('#45475a')
ax.grid(axis='y', color='#45475a', linestyle='--', alpha=0.5)
ax.axhline(0.5, color='#45475a', linestyle=':', alpha=0.4)

plt.tight_layout()

# ── animation ────────────────────────────────────────────────────────────────
def update(_frame):
    val = read_idi0()
    if val is None:
        return line, status_text

    elapsed = time.time() - t0
    ts      = datetime.now().isoformat(timespec='milliseconds')
    state   = 'tip_detected' if val == 0 else 'no_tip'

    t_buf.append(elapsed)
    v_buf.append(val)

    writer.writerow([ts, val, state])
    csvfile.flush()

    line.set_data(list(t_buf), list(v_buf))
    x_end = elapsed + 1
    ax.set_xlim(max(0.0, x_end - WINDOW_SECS), x_end)

    if val == 0:
        status_text.set_text('● TIP DETECTED')
        status_text.set_color('#f38ba8')   # red
    else:
        status_text.set_text('● NO TIP')
        status_text.set_color('#a6e3a1')   # green

    return line, status_text


ani = animation.FuncAnimation(
    fig, update, interval=POLL_MS, blit=True, cache_frame_data=False
)

# ── run ───────────────────────────────────────────────────────────────────────
print(f"Monitoring IDI0 — press Ctrl+C to stop. Logging to {CSV_PATH}")
try:
    plt.show()
except KeyboardInterrupt:
    pass
finally:
    ani.event_source.stop()
    ctrl.dispose()
    csvfile.close()
    print(f"Stopped. {len(t_buf)} samples saved to {CSV_PATH}")

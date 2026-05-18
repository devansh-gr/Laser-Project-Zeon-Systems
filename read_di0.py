#!/usr/bin/env python3
import sys, os
sys.path.append('/opt/advantech/examples/Python')

from Automation.BDaq.InstantDiCtrl import InstantDiCtrl
from Automation.BDaq.BDaqApi import AdxEnumToString, BioFailed
from Automation.BDaq import ErrorCode

DEVICE = 'USB-4750,BID#0'

ctrl = InstantDiCtrl(DEVICE)

# Port 0 contains IDI0-IDI7 (bits 0-7); IDI0 is bit 0
ret, data = ctrl.readAny(0, 1)

if BioFailed(ret):
    err = AdxEnumToString("ErrorCode", ret.value, 256)
    print(f"Error {ret.value:#x}: {err}")
    ctrl.dispose()
    sys.exit(1)

port0 = data[0]
idi0  = (port0 >> 0) & 1
print(f"Port 0 raw = {port0:#04x}  |  IDI0 = {idi0}")

ctrl.dispose()

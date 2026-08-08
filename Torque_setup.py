"""
Leadshine EL7-RS400P - ONE-TIME SETUP SCRIPT
AC Servo Driver: Leadshine EL7-RS400P
AC Servo Motor: Leadshine ELM1H-0400MA60F

Run this ONCE to switch the drive into Torque control mode.

After running this:
  1. POWER-CYCLE THE DRIVE (turn off, wait a few seconds, turn back on)
  2. Then use el7_run_motor.py for all normal operation.

You do NOT need to run this script again unless the control mode
gets changed back to something else later.
"""

import minimalmodbus
import serial
import time

# ---------------- USER CONFIG ----------------
PORT = "COM5"        # set to your actual COM port (Device Manager)
SLAVE_ADDRESS = 1    # P05.31 default = 1
BAUDRATE = 115200    
PARITY = serial.PARITY_NONE   # P05.29 default = 5 -> no parity
STOPBITS = 2                  # P05.29 default = 5 -> 2 stop bits

REG_CONTROL_MODE = 0x0003   # P00.01 - 0=Position, 1=Velocity, 2=Torque
REG_AUX_FUNCTION = 0x0033   # P00.25 - Auxiliary function (save/reset/etc.)
SAVE_TO_EEPROM = 0x2211     # Value that triggers "Save parameter to EEPROM"


def connect():
    inst = minimalmodbus.Instrument(PORT, SLAVE_ADDRESS)
    inst.serial.baudrate = BAUDRATE
    inst.serial.bytesize = 8
    inst.serial.parity = PARITY
    inst.serial.stopbits = STOPBITS
    inst.serial.timeout = 0.5
    inst.mode = minimalmodbus.MODE_RTU
    inst.clear_buffers_before_each_transaction = True
    return inst


def main():
    inst = connect()
    try:
        
        current_mode = inst.read_register(REG_CONTROL_MODE, functioncode=0x03)
        print(f"Current P00.01 = {current_mode}")
        time.sleep(0.2)

        inst.write_register(REG_CONTROL_MODE, 2, functioncode=0x06)
        print("P00.01 written = 2 (Torque mode).")
        time.sleep(0.2)

        # Without this, the write above only lives in RAM and reverts on
        # power-cycle. This is the "Save parameter to EEPROM" command from
        # the manual's P00.25 Auxiliary function table.
        inst.write_register(REG_AUX_FUNCTION, SAVE_TO_EEPROM, functioncode=0x06)
        print("P00.25 written = 0x2211 (Save to EEPROM).")

        print("Now POWER-CYCLE THE DRIVE, then run el7_run_torque_test.py.")
    finally:
        inst.serial.close()


if __name__ == "__main__":
    main()
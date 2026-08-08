"""
AC Servo Driver: EL7-RS400P
AC Servo Motor: ELM1H-0400MA60F
Install once:
    pip install minimalmodbus pyserial
"""

import minimalmodbus
import serial
import logging

PORT = "COM5"        # set to your actual COM port (Device Manager)
SLAVE_ADDRESS = 1    # matches P05.31 
BAUDRATE = 115200
PARITY = serial.PARITY_NONE
STOPBITS = 2
BYTESIZE = 8

# ---------------- ENABLE RAW BYTE-LEVEL DEBUG ----------------
logging.basicConfig()
logging.getLogger("minimalmodbus").setLevel(logging.DEBUG)

# Register we'll try to read - P00.01 Control Mode Settings, addr 0x0003
# This is a simple 16-bit READ, function code 0x03
# Open any serial terminal on your PC and set the baud rate to 115200 before running this code
TEST_REGISTER = 0x0003


def connect():
    inst = minimalmodbus.Instrument(PORT, SLAVE_ADDRESS)
    inst.serial.baudrate = BAUDRATE
    inst.serial.bytesize = BYTESIZE
    inst.serial.parity = PARITY
    inst.serial.stopbits = STOPBITS
    inst.serial.timeout = 0.5
    inst.mode = minimalmodbus.MODE_RTU
    inst.clear_buffers_before_each_transaction = True
    return inst


def main():
    print(f"Opening {PORT} @ {BAUDRATE}bps, parity={PARITY}, stopbits={STOPBITS}, "
          f"slave address={SLAVE_ADDRESS}")
    inst = connect()
    try:
        print(f"Attempting to READ register 0x{TEST_REGISTER:04X} (P00.01 control mode)...")
        value = inst.read_register(TEST_REGISTER, functioncode=0x03)
        print(f"SUCCESS. P00.01 current value = {value}")
    except minimalmodbus.NoResponseError:
        print("FAILED: No response at all from the drive.")
        print("Look at the DEBUG output above this line:")
        print("  - If you see 'Write to port' bytes but no 'Read from port' bytes,")
        print("    the request went out but nothing came back -> wiring/hardware issue")
        print("    (A/B swapped, GND missing, wrong slave address, drive not powered,")
        print("    or drive's actual P05.29/30/31 don't match what's set above).")
        print("  - If you don't even see 'Write to port' bytes, the port itself isn't")
        print("    transmitting -> wrong COM port, driver issue, or adapter problem.")
    except Exception as e:
        print(f"FAILED with a different error: {type(e).__name__}: {e}")
    finally:
        inst.serial.close()


if __name__ == "__main__":
    main()
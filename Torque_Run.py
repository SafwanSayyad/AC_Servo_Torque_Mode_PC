"""
Leadshine EL7-RS400P - TORQUE MODE, HAND-FEEL TEST
AC Servo Driver: Leadshine EL7-RS400P
AC Servo Motor: Leadshine ELM1H-0400MA60F

Steps through a few low, safe torque levels, holding each for several
seconds, so you can physically grab the shaft and feel the difference in
resistance at each level - confirming torque mode is actually working.

PREREQUISITE: Torque_setup.py must have already been run once,
followed by a power cycle, so P00.01 = 2 (Torque mode).

SAFETY NOTE: A velocity limit (P03.21) is set so that even with nothing
resisting the shaft, it cannot spin faster than VELOCITY_LIMIT_RPM. Keep
this LOW while hand-testing - if you let go of the shaft, it WILL start
spinning up to that limit, so don't set it high while your hand is near it.

Register map (from manual, Class 3 torque parameters):
  P00.26 (0x0035) - Simulated I/O, bit4 = DI5 = SRV-ON
  P03.17 (0x0323) - Torque command source. Set to 2 to use P03.22 directly
                    over RS485 (instead of the analog TRQR input).
  P03.21 (0x032B) - Velocity limit in torque mode, r/min. Safety clamp -
                    caps max speed even with unopposed torque.
  P03.22 (0x032D) - Torque command, % of rated torque, range 0-300.

Install once:
    pip install minimalmodbus pyserial
"""

import minimalmodbus
import serial
import time

# ---------------- USER CONFIG ----------------
PORT = "COM5"        # set to your actual COM port
SLAVE_ADDRESS = 1
BAUDRATE = 115200
PARITY = serial.PARITY_NONE
STOPBITS = 2

VELOCITY_LIMIT_RPM = 30     # SAFETY CLAMP - keep low while hand-testing
HOLD_SECONDS = 6            # how long to hold each torque level
TORQUE_STEPS_PERCENT = [5, 10, 20]   # increasing steps to feel the difference

# ---------------- REGISTER MAP ----------------
REG_SIMULATED_IO = 0x0035
DI5_SRV_ON_BIT = 1 << 4

REG_TORQUE_SOURCE = 0x0323   # P03.17
REG_VELOCITY_LIMIT = 0x032B  # P03.21
REG_TORQUE_COMMAND = 0x032D  # P03.22

TORQUE_SOURCE_RS485 = 2      # P03.17 = 2 means "use P03.22 as torque command"


def write_register_retry(inst, address, value, retries=3, delay=0.15, **kwargs):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            inst.write_register(address, value, **kwargs)
            return
        except Exception as e:
            last_error = e
            print(f"    (write to 0x{address:04X} failed, attempt {attempt}/{retries}: {e})")
            time.sleep(delay)
    raise last_error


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


def servo_on(inst):
    write_register_retry(inst, REG_SIMULATED_IO, DI5_SRV_ON_BIT, functioncode=0x06)


def servo_off(inst):
    write_register_retry(inst, REG_SIMULATED_IO, 0x0000, functioncode=0x06)


def set_torque(inst, percent):
    write_register_retry(inst, REG_TORQUE_COMMAND, percent, functioncode=0x06, signed=True)


def main():
    inst = connect()
    try:
        # Warm-up read
        inst.read_register(REG_TORQUE_SOURCE, functioncode=0x03)
        time.sleep(0.2)

        # One-time-per-session config: use P03.22 as the torque source,
        # and clamp max speed for safety
        write_register_retry(inst, REG_TORQUE_SOURCE, TORQUE_SOURCE_RS485, functioncode=0x06)
        time.sleep(0.1)
        write_register_retry(inst, REG_VELOCITY_LIMIT, VELOCITY_LIMIT_RPM, functioncode=0x06)
        time.sleep(0.1)

        # Start at 0 torque before enabling, then enable
        set_torque(inst, 0)
        time.sleep(0.1)
        servo_on(inst)
        time.sleep(0.3)

        print(f"Servo enabled. Velocity limit = {VELOCITY_LIMIT_RPM} rpm (safety clamp).\n")

        for pct in TORQUE_STEPS_PERCENT:
            print(f"Setting torque = {pct}% of rated torque, holding for {HOLD_SECONDS}s...")
            print("  -> Try holding/twisting the shaft by hand now and feel the resistance.")
            set_torque(inst, pct)
            time.sleep(HOLD_SECONDS)

        print("\nTest sequence complete. Setting torque back to 0.")
        set_torque(inst, 0)
        time.sleep(0.5)

    finally:
        set_torque(inst, 0)
        time.sleep(0.1)
        servo_off(inst)
        print("Servo disabled.")
        inst.serial.close()


if __name__ == "__main__":
    main()
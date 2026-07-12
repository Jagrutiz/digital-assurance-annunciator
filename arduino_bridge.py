import json
import os
import time
import serial

BASE_DIR    = "C:\\Users\\panka\\OneDrive\\Desktop\\annunciator"
STATUS_FILE = os.path.join(BASE_DIR, "led_status.json")

ALARM_ORDER = [
    "PRESSURE HIGH",
    "TEMPERATURE HIGH",
    "FLOW RATE LOW",
    "VOLTAGE DROP",
    "LEVEL CRITICAL",
    "SPEED FAULT",
    "PH LEVEL",
    "VIBRATION"
]

def connect_serial():
    for port in ["COM8", "COM9", "COM12", "COM13"]:
        try:
            print(f"Trying {port}...")
            ser = serial.Serial(port, 9600, timeout=3)
            time.sleep(2)
            ser.write(b"RESET\n")
            time.sleep(0.5)
            print(f"✅ Connected on {port}!")
            return ser
        except Exception as e:
            print(f"  {port} failed: {e}")
    return None

def send_all_commands(ser, led_status):
    try:
        # Reset all first
        ser.write(b"RESET\n")
        time.sleep(0.5)

        # Track which groups have faults
        g1_fault   = False
        g2_fault   = False
        any_fault  = False

        # Send fault channel commands
        for i, alarm in enumerate(ALARM_ORDER):
            status = led_status.get(alarm, "NORMAL")
            state  = 1 if status == "ALARM" else 0
            cmd    = f"LED:{i}:{state}\n"
            ser.write(cmd.encode())
            time.sleep(0.3)

            if status == "ALARM":
                any_fault = True
                print(f"  CH{i+1} {alarm} → 🔴 LED ON")
                # Determine group from status file
                if i < 4:  # CH1-4 = G1
                    g1_fault = True
                else:       # CH5-8 = G2
                    g2_fault = True
            else:
                print(f"  CH{i+1} {alarm} → ⚫ LED OFF")

        # Send relay commands based on faults
        time.sleep(0.2)
        ser.write(
            f"RELAY:G1:{1 if g1_fault else 0}\n".encode())
        time.sleep(0.2)
        ser.write(
            f"RELAY:G2:{1 if g2_fault else 0}\n".encode())
        time.sleep(0.2)
        ser.write(
            f"RELAY:RB:{1 if any_fault else 0}\n".encode())
        time.sleep(0.2)
        ser.write(
            f"RELAY:HOOT:{1 if any_fault else 0}\n".encode())
        time.sleep(0.2)

        print("✅ All commands sent to Proteus!")

    except Exception as e:
        print(f"Send error: {e}")

def display_status(led_status):
    print("\n" + "="*55)
    print("   GIC PUNE — ANNUNCIATOR STATUS")
    print("="*55)
    for i, alarm in enumerate(ALARM_ORDER):
        status = led_status.get(alarm, "NORMAL")
        icon   = "🔴 FAULT " if status == "ALARM" else "🟢 NORMAL"
        print(f"  CH{i+1} {icon} | {alarm}")
    print("="*55 + "\n")

def main():
    print("="*55)
    print("  GIC PUNE — ARDUINO BRIDGE v2.0")
    print("  8 Channels + 4 Relay Outputs")
    print("="*55)
    print("\n⚠️  Make sure:")
    print("  1. VSPE running (COM8 pair active)")
    print("  2. Proteus running with ▶ Play pressed")
    print("  3. COMPIM set to COM9, baud 9600\n")

    ser = connect_serial()

    if ser:
        print("✅ Connected! Proteus LEDs update automatically!\n")
    else:
        print("⚠️  No connection — display mode only\n")

    print(f"📁 Watching: {STATUS_FILE}\n")

    last_data = {}
    while True:
        try:
            if os.path.exists(STATUS_FILE):
                with open(STATUS_FILE) as f:
                    data = json.load(f)
                if data != last_data:
                    print("🔄 New test results!")
                    display_status(data)
                    if ser:
                        print("📡 Sending to Arduino...")
                        send_all_commands(ser, data)
                    last_data = data
        except Exception as e:
            pass
        time.sleep(1)

if __name__ == "__main__":
    main()
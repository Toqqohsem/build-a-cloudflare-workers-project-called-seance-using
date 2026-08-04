import os
import json
import time
import argparse
import asyncio
from board import all_symbols, coord, BOARD_WIDTH, BOARD_HEIGHT
import serial
from dotenv import load_dotenv

load_dotenv()

class Calibrator:
    def __init__(self, port, baud, dry_run=False):
        self.port = port
        self.baud = baud
        self.dry_run = dry_run
        self.ser = None
        self.calibration_path = os.path.join(os.path.dirname(__file__), "calibration.json")
        self.offsets = self.load_existing_offsets()
        
    def load_existing_offsets(self):
        if os.path.exists(self.calibration_path):
            try:
                with open(self.calibration_path, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_offsets(self):
        with open(self.calibration_path, "w") as f:
            json.dump(self.offsets, f, indent=2)

    def connect(self):
        if self.dry_run:
            print("[DRY-RUN] Simulating GRBL")
            return
        self.ser = serial.Serial(self.port, self.baud, timeout=1)
        time.sleep(2)
        self.ser.write(b"\x18\n") # Reset
        time.sleep(1)
        self.ser.write(b"$X\n") # Unlock
        self.ser.write(b"$H\n") # Home
        print("Homing...")
        self.wait_for_idle()

    def send_gcode(self, cmd):
        if self.dry_run:
            print(f"  G-CODE: {cmd}")
            return
        self.ser.write(f"{cmd}\n".encode())
        self.ser.readline()

    def wait_for_idle(self):
        if self.dry_run: return
        while True:
            self.ser.write(b"?")
            res = self.ser.readline().decode()
            if "Idle" in res: break
            time.sleep(0.1)

    def jog_to(self, x, y):
        self.send_gcode(f"G1 F1200 X{x:.2f} Y{y:.2f}")
        self.wait_for_idle()

    def calibrate(self):
        symbols = all_symbols()
        print("\nOUIJA BOARD CALIBRATION TOOL")
        print("----------------------------")
        print("ARROWS: nudge 1mm | SHIFT+ARROWS: nudge 5mm")
        print("ENTER: accept & next | S: skip | Q: save & quit\n")

        import sys
        import tty
        import termios

        def getch():
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(sys.stdin.fileno())
                ch = sys.stdin.read(1)
                if ch == '\x1b': # Escape sequence
                    ch += sys.stdin.read(2)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            return ch

        for sym in symbols:
            base_x, base_y = coord(sym)
            # Remove previous offset from coordinate to get back to "raw" for this loop
            # But the 'coord' function already applies existing offsets. 
            # To handle re-calibration, we subtract existing if it exists.
            existing = self.offsets.get(sym, {"dx": 0, "dy": 0})
            raw_x = base_x - existing.get("dx", 0)
            raw_y = base_y - existing.get("dy", 0)
            
            dx, dy = existing.get("dx", 0), existing.get("dy", 0)
            
            print(f"Calibrating symbol: {sym}")
            
            while True:
                self.jog_to(raw_x + dx, raw_y + dy)
                print(f"\r  Position for {sym}: X={raw_x+dx:.1f} Y={raw_y+dy:.1f} (Offset: dx={dx:.1f}, dy={dy:.1f})      ", end="")
                
                key = getch()
                
                # Handling arrow keys (Standard ANSI)
                step = 1
                if key == 'q' or key == 'Q':
                    self.save_offsets()
                    print("\nQuit. Offsets saved.")
                    return
                elif key == 's' or key == 'S':
                    print("\nSkipped.")
                    break
                elif key == '\r' or key == '\n':
                    self.offsets[sym] = {"dx": dx, "dy": dy}
                    self.save_offsets()
                    print("\nSaved.")
                    break
                
                # Basic arrow key detection (Linux/Mac)
                # Note: Shift+Arrows often send different codes depending on terminal
                # We'll treat uppercase WASD or JIKL as Shift alternatives for compatibility
                
                if key == '\x1b[A': # Up
                    dy += 1
                elif key == '\x1b[B': # Down
                    dy -= 1
                elif key == '\x1b[C': # Right
                    dx += 1
                elif key == '\x1b[D': # Left
                    dx -= 1
                # Simple Shift detection for common terminals (treating W/A/S/D as shift)
                elif key == 'W': dy += 5
                elif key == 'S': dy -= 5
                elif key == 'D': dx += 5
                elif key == 'A': dx -= 5

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=os.getenv("SERIAL_PORT"))
    parser.add_argument("--baud", type=int, default=int(os.getenv("SERIAL_BAUD", 115200)))
    parser.add_argument("--dry-run", action="store_true", default=os.getenv("DRY_RUN") == "true")
    args = parser.parse_args()
    
    c = Calibrator(args.port, args.baud, args.dry_run)
    c.connect()
    try:
        c.calibrate()
    except KeyboardInterrupt:
        c.save_offsets()
        print("\nInterrupted. Progress saved.")

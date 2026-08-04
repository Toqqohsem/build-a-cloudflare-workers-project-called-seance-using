import os
import time
import json
import math
import random
import serial
import asyncio
import websockets
import argparse
from dotenv import load_dotenv
from board import coord

load_dotenv()

# Motion Constants - SLOWER for magnet stability
TRAVEL_FEED = 1000  # Reduced from 1200
SLOW_FEED = 350    # Reduced from 400
SLOW_DIST = 40     # Increased from 30
SETTLE_CIRCLE_D = 6
DWELL_LETTER_1 = 0.6
DWELL_LETTER_2 = 0.4
FINAL_PAUSE = 1.5

class GrblBridge:
    def __init__(self, port, baud, dry_run=False):
        self.port = port
        self.baud = baud
        self.dry_run = dry_run or (os.getenv("NO_HARDWARE") == "true")
        self.ser = None
        self.current_pos = (240.0, 300.0) 
        self.is_aborted = False

    def connect_serial(self):
        if self.dry_run:
            print(f"[SIMULATOR] Starting with mock GRBL")
            return "GRBL 1.1h [Simulator]"
        
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=1)
            time.sleep(2) 
            self.ser.write(b"\x18\n")
            time.sleep(1)
            banner = self.ser.readline().decode().strip()
            self.send_command("$X")
            self.send_command("$H")
            self.wait_for_idle()
            return banner
        except Exception as e:
            print(f"Hardware connection failed: {e}. Switching to SIMULATOR mode.")
            self.dry_run = True
            return "GRBL 1.1h [Fallback]"

    def send_command(self, cmd):
        if self.dry_run:
            if not cmd.startswith('?'): print(f"  G-CODE: {cmd}")
            return "ok"
        self.ser.write(f"{cmd}\n".encode())
        res = self.ser.readline().decode().strip()
        return res

    def wait_for_idle(self):
        if self.dry_run:
            time.sleep(0.3)
            return
        while True:
            self.ser.write(b"?")
            status = self.ser.readline().decode().strip()
            if "Idle" in status: break
            time.sleep(0.05)

    def move_to(self, target_x, target_y, is_letter=False):
        if self.is_aborted: return
        self.wait_for_idle() # ENSURE IDLE BEFORE STARTING NEXT MOVE
        
        start_x, start_y = self.current_pos
        dx, dy = target_x - start_x, target_y - start_y
        dist = math.sqrt(dx**2 + dy**2)
        if dist < 0.1: return

        px, py = -dy / dist, dx / dist
        offset = random.uniform(8, 25) * random.choice([1, -1])
        mid_x, mid_y = start_x + dx/2 + px*offset, start_y + dy/2 + py*offset

        self.send_command(f"G1 F{TRAVEL_FEED} X{mid_x:.2f} Y{mid_y:.2f}")
        self.wait_for_idle() # WAIT FOR MIDPOINT
        
        if dist > SLOW_DIST:
            r = (dist - SLOW_DIST) / dist
            self.send_command(f"G1 X{start_x + dx*r:.2f} Y{start_y + dy*r:.2f}")
            self.wait_for_idle()
            
        self.send_command(f"G1 F{SLOW_FEED} X{target_x:.2f} Y{target_y:.2f}")
        self.wait_for_idle() # WAIT FOR TARGET
        
        if is_letter: self.perform_possession(target_x, target_y)
        self.current_pos = (target_x, target_y)

    def perform_possession(self, x, y):
        self.send_command(f"G4 P{DWELL_LETTER_1}")
        self.send_command(f"G2 I{SETTLE_CIRCLE_D/2} J0 F{SLOW_FEED}")
        self.wait_for_idle()
        self.send_command(f"G4 P{DWELL_LETTER_2}")

    def abort(self):
        self.is_aborted = True
        if not self.dry_run:
            self.ser.write(b"!")
            time.sleep(0.1)
            self.ser.write(b"\x18\n")
        self.is_aborted = False
        self.move_to(*coord("REST"))

async def run_bridge(args):
    bridge = GrblBridge(args.port, args.baud, args.dry_run)
    banner = bridge.connect_serial()
    backoff = 1
    while True:
        try:
            print(f"Connecting to {args.url}... (Attempt with backoff {backoff}s)")
            async with websockets.connect(args.url, ping_interval=20, ping_timeout=10) as ws:
                backoff = 1
                await ws.send(json.dumps({"type": "ready", "firmware": banner}))
                async for message in ws:
                    data = json.loads(message)
                    if data["type"] == "ping":
                        await ws.send(json.dumps({"type": "pong"}))
                        continue
                    if data["type"] == "spell":
                        letters, answer_id = data["letters"], data.get("answerId")
                        last_letter = None
                        for i, char in enumerate(letters):
                            if bridge.is_aborted: break
                            target = coord(char)
                            if char == last_letter: bridge.move_to(target[0]+15, target[1]+15)
                            bridge.move_to(*target, is_letter=True)
                            await ws.send(json.dumps({"type": "progress", "answerId": answer_id, "index": i}))
                            last_letter = char
                        if not bridge.is_aborted:
                            time.sleep(FINAL_PAUSE)
                            bridge.move_to(*coord("GOODBYE"))
                            bridge.move_to(*coord("REST"))
                            await ws.send(json.dumps({"type": "done", "answerId": answer_id}))
                    elif data["type"] == "abort": bridge.abort()
                    elif data["type"] == "home": bridge.send_command("$H")
        except Exception as e:
            print(f"WebSocket Error: {e}. Retrying in {backoff}s...")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("WORKER_URL"))
    parser.add_argument("--port", default=os.getenv("SERIAL_PORT"))
    parser.add_argument("--baud", type=int, default=int(os.getenv("SERIAL_BAUD", 115200)))
    parser.add_argument("--dry-run", action="store_true", default=os.getenv("DRY_RUN") == "true")
    args = parser.parse_args(); asyncio.run(run_bridge(args))

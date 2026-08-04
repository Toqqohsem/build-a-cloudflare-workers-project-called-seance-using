import json
import os
import math

# DEFAULT BOARD GEOMETRY
BOARD_WIDTH = 480
BOARD_HEIGHT = 320

ARC_CENTER_X = 240
ARC_CENTER_Y = -120

# LETTERS A-M (Top Arc)
ARC_1_RADIUS = 380
ARC_1_START_ANGLE = 118
ARC_1_END_ANGLE = 62
ARC_1_SYMBOLS = "ABCDEFGHIJKLM"

# LETTERS N-Z (Bottom Arc)
ARC_2_RADIUS = 300
ARC_2_START_ANGLE = 115
ARC_2_END_ANGLE = 65
ARC_2_SYMBOLS = "NOPQRSTUVWXYZ"

# DIGITS 1-0
DIGITS_Y = 95
DIGITS_X_START = 90
DIGITS_X_END = 390
DIGITS_SYMBOLS = "1234567890"

# FIXED POINTS
FIXED_SYMBOLS = {
    "YES": (55, 285),
    "NO": (425, 285),
    "GOODBYE": (240, 40),
    "REST": (240, 300),
    " ": (240, 160)
}

def _calculate_coordinates():
    coords = {}
    
    # Calculate Arc 1 (A-M)
    count1 = len(ARC_1_SYMBOLS)
    for i, char in enumerate(ARC_1_SYMBOLS):
        angle_deg = ARC_1_START_ANGLE + (ARC_1_END_ANGLE - ARC_1_START_ANGLE) * (i / (count1 - 1))
        angle_rad = math.radians(angle_deg)
        x = ARC_CENTER_X + ARC_1_RADIUS * math.cos(angle_rad)
        y = ARC_CENTER_Y + ARC_1_RADIUS * math.sin(angle_rad)
        coords[char] = (x, y)
        
    # Calculate Arc 2 (N-Z)
    count2 = len(ARC_2_SYMBOLS)
    for i, char in enumerate(ARC_2_SYMBOLS):
        angle_deg = ARC_2_START_ANGLE + (ARC_2_END_ANGLE - ARC_2_START_ANGLE) * (i / (count2 - 1))
        angle_rad = math.radians(angle_deg)
        x = ARC_CENTER_X + ARC_2_RADIUS * math.cos(angle_rad)
        y = ARC_CENTER_Y + ARC_2_RADIUS * math.sin(angle_rad)
        coords[char] = (x, y)
        
    # Calculate Digits
    count_digits = len(DIGITS_SYMBOLS)
    for i, char in enumerate(DIGITS_SYMBOLS):
        x = DIGITS_X_START + (DIGITS_X_END - DIGITS_X_START) * (i / (count_digits - 1))
        coords[char] = (x, DIGITS_Y)
        
    coords.update(FIXED_SYMBOLS)
    
    # Load Calibration and Global Offsets
    calibration_path = os.path.join(os.path.dirname(__file__), "calibration.json")
    global_dx, global_dy = 0, 0
    offsets = {}
    
    if os.path.exists(calibration_path):
        try:
            with open(calibration_path, "r") as f:
                data = json.load(f)
                global_dx = data.get("global_dx", 0)
                global_dy = data.get("global_dy", 0)
                offsets = data.get("symbols", data) # Support both legacy and new format
        except:
            pass

    # Apply global and per-symbol offsets
    for sym in coords:
        x, y = coords[sym]
        sym_offset = offsets.get(sym, {}) if isinstance(offsets.get(sym), dict) else {}
        dx = sym_offset.get("dx", 0)
        dy = sym_offset.get("dy", 0)
        coords[sym] = (round(x + global_dx + dx, 2), round(y + global_dy + dy, 2))
            
    return coords

_COORDS_CACHE = _calculate_coordinates()

def coord(symbol: str) -> tuple[float, float]:
    s = symbol.upper()
    if s in _COORDS_CACHE:
        return _COORDS_CACHE[s]
    raise ValueError(f"Unknown symbol: {symbol}")

def all_symbols() -> list[str]:
    return list(_COORDS_CACHE.keys())

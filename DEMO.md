# Seance Demo Guide

## Safety Features

1. **AI Fallback**: If Llama-3 takes >6s or fails, the worker picks from `src/scripted.ts:FALLBACK_ANSWERS`.
2. **Demo Mode**: Set `DEMO_MODE=true` in Cloudflare (Wrangler/Dashboard) to use keyword-matched scripted answers.
3. **No-Hardware Mode**: Set `NO_HARDWARE=true` in `bridge/.env` to run the bridge without a GRBL controller.
4. **Panic Button**: Press **'P'** on the web page to abort all motion, home the machine, and reset state.

## Run Sheet

### 1. Setup
- Ensure bridge is connected to wifi and serial.
- Open the web UI on the projector.
- Check the status dot (Green = Bridge connected).

### 2. Normal Demo
- Ask: "Is anyone there?"
- The board should respond naturally via Llama-3.

### 3. Scripted Demo (The "Safe" Way)
- Set `DEMO_MODE=true`.
- Ask questions containing: "name", "future", "hello".
- The spirit will answer with the predefined creepy responses.

### 4. Emergency
- If the gantry crashes or the audience gets weird:
- Press **'P'** on the laptop keyboard.
- The machine will stop immediately and return to home/rest.

## Scripted Mappings (`src/scripted.ts`)
- `name` -> ZOZO, MAMA, BELIAL...
- `future` -> SUDDENLY, WITH FIRE...
- `hello` -> WE SEE YOU...
- `default` -> WATCHING, LEAVE, COLD...

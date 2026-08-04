# Seance Bridge Protocol

This document defines the WebSocket communication between the Cloudflare Worker ("The Brain") and the local Python motor bridge.

## Connection
The bridge connects to: `wss://<worker-url>/ws/bridge`

## Worker to Bridge Messages (JSON)

### `spell`
Tells the bridge to spell out a series of letters.
```json
{
  "type": "spell",
  "letters": ["H", "E", "L", "L", "O"],
  "answerId": "uuid-v4-string"
}
```

### `goto`
Moves the planchette to a specific designated target (e.g., "GOODBYE", "YES", "NO").
```json
{
  "type": "goto",
  "target": "GOODBYE"
}
```

### `home`
Moves the planchette to its resting/home position.
```json
{
  "type": "home"
}
```

### `abort`
Immediately stops all current movement and clears the queue.
```json
{
  "type": "abort"
}
```

---

## Bridge to Worker Messages (JSON)

### `ready`
Sent when the bridge first connects or resets.
```json
{
  "type": "ready",
  "firmware": "v1.0.0"
}
```

### `progress`
Sent after each letter is successfully reached.
```json
{
  "type": "progress",
  "answerId": "uuid-v4-string",
  "index": 2
}
```

### `done`
Sent when the entire sequence for an `answerId` is complete.
```json
{
  "type": "done",
  "answerId": "uuid-v4-string"
}
```

### `error`
Sent if a motor fault or other hardware error occurs.
```json
{
  "type": "error",
  "message": "Stepper driver overheat"
}
```

# Seance: Physical Ouija Board Brain

Cloudflare Worker backend for a physical Ouija board gantry.

## Setup

1.  **Install dependencies**:
    ```bash
    npm install
    ```

2.  **Login to Cloudflare**:
    ```bash
    npx wrangler login
    ```

3.  **Run locally**:
    ```bash
    npm run dev
    ```

4.  **Deploy**:
    ```bash
    npm run deploy
    ```

## Testing

### Health Check
Check if the bridge is connected and the system is ready.
```bash
curl https://seance.<your-subdomain>.workers.dev/health
```

### Ask a Question
Send a text question to the oracle.
```bash
curl -X POST https://seance.<your-subdomain>.workers.dev/ask \
     -H "Content-Type: application/json" \
     -d '{"question": "Is anyone there?"}'
```

### Stop / Abort
Stop the current movement.
```bash
curl -X POST https://seance.<your-subdomain>.workers.dev/stop
```

## Endpoints

- `GET /health`: Returns system status and bridge connection state.
- `POST /ask`: Send JSON `{"question": "..."}` to get a reply.
- `POST /ask/audio`: Send raw audio bytes (Whisper) to get a reply.
- `POST /stop`: Aborts movement.
- `WS /ws/bridge`: WebSocket for the physical motor bridge.
- `WS /ws/viewer`: WebSocket for browser-based monitoring.

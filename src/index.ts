import { DurableObject } from "cloudflare:workers";
import { Hono } from "hono";
import { SessionState, SessionStatus, WorkerToBridgeMessage, BridgeMessage, Env } from "./types";
import { askOracle, transcribeAudio } from "./oracle";

export class App extends DurableObject {
  private app: Hono<{ Bindings: Env }>;
  private bridgeSockets = new Set<WebSocket>();
  private viewerSockets = new Set<WebSocket>();

  constructor(public ctx: DurableObjectState, public env: Env) {
    super(ctx, env);

    this.app = new Hono<{ Bindings: Env }>();

    this.app.get("/health", async (c) => {
      const state = await this.getState();
      return c.json({
        ok: true,
        bridgeConnected: this.bridgeSockets.size > 0,
        status: state.status,
      });
    });

    this.app.post("/ask", async (c) => {
      const { question } = await c.req.json<{ question: string }>();
      if (!question) return c.json({ error: "No question provided" }, 400);

      await this.updateState({ status: "thinking", currentQuestion: question });

      try {
        const result = await askOracle(this.env.AI, question);
        const answerId = crypto.randomUUID();

        await this.updateState({
          currentAnswer: result.answer,
          letterQueue: result.letters,
        });

        this.updateState({ status: "spelling", letterQueue: result.letters });
        this.broadcastToBridges({ type: "spell", letters: result.letters, answerId });

        return c.json({
          answer: result.answer,
          letters: result.letters,
          answerId,
        });
      } catch (e: any) {
        return c.json({ error: e.message }, 500);
      }
    });

    this.app.post("/ask/audio", async (c) => {
      const audio = await c.req.arrayBuffer();
      if (audio.byteLength === 0) return c.json({ error: "No audio provided" }, 400);

      try {
        const question = await transcribeAudio(this.env.AI, audio);
        await this.updateState({ status: "thinking", currentQuestion: question });

        const result = await askOracle(this.env.AI, question);
        const answerId = crypto.randomUUID();

        await this.updateState({
          currentAnswer: result.answer,
          letterQueue: result.letters,
        });

        this.updateState({ status: "spelling", letterQueue: result.letters });
        this.broadcastToBridges({ type: "spell", letters: result.letters, answerId });

        return c.json({
          question,
          answer: result.answer,
          letters: result.letters,
          answerId,
        });
      } catch (e: any) {
        return c.json({ error: e.message }, 500);
      }
    });

    this.app.post("/stop", async (c) => {
      this.broadcastToBridges({ type: "abort" });
      await this.updateState({ status: "idle", letterQueue: [] });
      return c.json({ ok: true });
    });

    this.app.all("/ws/bridge", (c) => this.handleBridgeUpgrade(c.req.raw));
    this.app.all("/ws/viewer", (c) => this.handleViewerUpgrade(c.req.raw));
  }

  async fetch(request: Request): Promise<Response> {
    return this.app.fetch(request);
  }

  private async getState(): Promise<SessionState> {
    const status = (await this.ctx.storage.get<SessionStatus>("status")) || "idle";
    const currentQuestion = (await this.ctx.storage.get<string>("currentQuestion")) || "";
    const currentAnswer = (await this.ctx.storage.get<string>("currentAnswer")) || "";
    const letterQueue = (await this.ctx.storage.get<string[]>("letterQueue")) || [];
    
    return {
      status,
      currentQuestion,
      currentAnswer,
      letterQueue,
      connectedBridges: this.bridgeSockets.size,
    };
  }

  private async updateState(updates: Partial<SessionState>) {
    for (const [key, value] of Object.entries(updates)) {
      if (key !== "connectedBridges") {
        await this.ctx.storage.put(key, value);
      }
    }
    const state = await this.getState();
    this.broadcastToViewers({ type: "state", state });
  }

  private handleBridgeUpgrade(request: Request): Response {
    const upgradeHeader = request.headers.get("Upgrade");
    if (upgradeHeader !== "websocket") {
      return new Response("Expected Upgrade: websocket", { status: 426 });
    }

    const [client, server] = new WebSocketPair();
    server.accept();

    this.bridgeSockets.add(server);
    this.updateState({ connectedBridges: this.bridgeSockets.size });

    server.addEventListener("message", async (msg) => {
      try {
        const data = JSON.parse(msg.data as string) as BridgeMessage;
        await this.handleBridgeMessage(data);
      } catch (e) {
        console.error("Bridge message error", e);
      }
    });

    server.addEventListener("close", () => {
      this.bridgeSockets.delete(server);
      this.updateState({ connectedBridges: this.bridgeSockets.size });
    });

    return new Response(null, { status: 101, webSocket: client });
  }

  private handleViewerUpgrade(request: Request): Response {
    const upgradeHeader = request.headers.get("Upgrade");
    if (upgradeHeader !== "websocket") {
      return new Response("Expected Upgrade: websocket", { status: 426 });
    }

    const [client, server] = new WebSocketPair();
    server.accept();

    this.viewerSockets.add(server);
    
    // Send initial state
    this.getState().then(state => {
      server.send(JSON.stringify({ type: "state", state }));
    });

    server.addEventListener("close", () => {
      this.viewerSockets.delete(server);
    });

    return new Response(null, { status: 101, webSocket: client });
  }

  private async handleBridgeMessage(msg: BridgeMessage) {
    if (msg.type === "done") {
      await this.updateState({ status: "idle", letterQueue: [] });
    } else if (msg.type === "error") {
      await this.updateState({ status: "idle" });
    }
    this.broadcastToViewers({ type: "bridge_event", ...msg });
  }

  private broadcastToBridges(msg: WorkerToBridgeMessage) {
    const payload = JSON.stringify(msg);
    for (const ws of this.bridgeSockets) {
      try {
        ws.send(payload);
      } catch (e) {
        this.bridgeSockets.delete(ws);
      }
    }
  }

  private broadcastToViewers(msg: any) {
    const payload = JSON.stringify(msg);
    for (const ws of this.viewerSockets) {
      try {
        ws.send(payload);
      } catch (e) {
        this.viewerSockets.delete(ws);
      }
    }
  }
}

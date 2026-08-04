export type SessionStatus = "idle" | "listening" | "thinking" | "spelling";

export interface SessionState {
  status: SessionStatus;
  currentQuestion: string;
  currentAnswer: string;
  letterQueue: string[];
  connectedBridges: number;
}

export type BridgeMessage =
  | { type: "ready"; firmware: string }
  | { type: "progress"; answerId: string; index: number }
  | { type: "done"; answerId: string }
  | { type: "error"; message: string };

export type WorkerToBridgeMessage =
  | { type: "spell"; letters: string[]; answerId: string }
  | { type: "goto"; target: string }
  | { type: "home" }
  | { type: "abort" };

export interface Env {
  AI: any;
}

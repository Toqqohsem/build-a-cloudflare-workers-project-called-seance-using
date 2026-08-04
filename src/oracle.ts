import { SPIRIT_PROMPT } from "./spirit";

export async function transcribeAudio(ai: any, audio: ArrayBuffer): Promise<string> {
  const response = await ai.run("@cf/openai/whisper", {
    audio: [...new Uint8Array(audio)],
  });
  return response.text;
}

export async function askOracle(ai: any, question: string): Promise<{ answer: string; letters: string[] }> {
  const response: any = await ai.run("@cf/meta/llama-3.1-8b-instruct", {
    messages: [
      { role: "system", content: SPIRIT_PROMPT },
      { role: "user", content: question },
    ],
  });

  const rawAnswer = response.response || response.text || "SILENCE";
  const sanitized = sanitizeAnswer(rawAnswer);
  
  return {
    answer: rawAnswer,
    letters: sanitized.split(""),
  };
}

function sanitizeAnswer(text: string): string {
  // Uppercase and strip everything not A-Z, 0-9, or space
  let sanitized = text.toUpperCase().replace(/[^A-Z0-9 ]/g, "");
  
  // Truncate to 24 characters
  sanitized = sanitized.substring(0, 24).trim();
  
  if (sanitized.length === 0) {
    return "SILENCE";
  }
  
  return sanitized;
}

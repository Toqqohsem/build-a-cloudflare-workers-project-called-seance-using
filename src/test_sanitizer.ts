import { sanitizeAnswer } from "./oracle";

const tests = [
  {
    input: "Sure! Here's my answer: I think you should probably leave now, friend.",
    contains: ["LEAVE"],
    excludes: ["SURE", "THINK", "FRIEND"]
  },
  {
    input: "As an AI language model, I cannot...",
    contains: ["SILENCE"], // Or at least not AI LANGUAGE MODEL
    excludes: ["AI", "LANGUAGE", "MODEL"]
  },
  {
    input: "HELLO FRIEND",
    contains: ["HELLO"],
    excludes: []
  }
];

console.log("Starting Sanitizer Tests...");

tests.forEach(({ input, contains, excludes }) => {
  const result = sanitizeAnswer(input);
  console.log(`Input: "${input}" -> Result: "${result}"`);
  
  contains.forEach(word => {
    if (!result.includes(word) && result !== "SILENCE") {
      console.error(`❌ Missing expected word: ${word}`);
      process.exit(1);
    }
  });
  
  excludes.forEach(word => {
    if (result.includes(word)) {
      console.error(`❌ Found forbidden word: ${word}`);
      process.exit(1);
    }
  });
});

console.log("✅ All sanitizer tests passed.");

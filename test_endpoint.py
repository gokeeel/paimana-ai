"""Debug why content chunks are not flowing through the backend SSE."""
import os, httpx, json
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path("backend/.env"))
key = os.getenv("GROQ_API_KEY", "")

print("=== RAW GROQ STREAM — showing ALL chunk fields ===\n")

content_parts = []
reasoning_parts = []
other_fields = set()

with httpx.Client(timeout=30) as client:
    with client.stream(
        "POST", "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.1-8b-instant",
            "messages": [
                {"role": "system", "content": "You are PAIMANA-AI. Be brief."},
                {"role": "user", "content": "how many projects are at high risk?"}
            ],
            "stream": True,
            "max_tokens": 80,
            "temperature": 0.2,
        },
    ) as resp:
        for line in resp.iter_lines():
            if not line or not line.startswith("data: "): continue
            raw = line[6:]
            if raw == "[DONE]": break
            try:
                d = json.loads(raw)
                choices = d.get("choices", [])
                if not choices: continue
                delta = choices[0].get("delta", {})
                finish = choices[0].get("finish_reason")

                # Log every non-empty field in delta
                for k, v in delta.items():
                    if v:
                        other_fields.add(k)
                        if k == "content":
                            content_parts.append(v)
                        elif k == "reasoning":
                            reasoning_parts.append(str(v)[:20])

                if finish:
                    print(f"finish_reason={finish}")
            except: pass

print(f"Delta field types seen: {other_fields}")
print(f"Reasoning chunks: {len(reasoning_parts)}")
print(f"Content chunks: {len(content_parts)}")
print(f"Content: {''.join(content_parts)}")

# Now test: does the issue happen when system prompt is very long?
print("\n=== TEST WITH LONG SYSTEM PROMPT ===")
long_system = "You are PAIMANA-AI. " + ("Context data: X " * 200) + "Be brief."

content2 = []
with httpx.Client(timeout=30) as client:
    with client.stream(
        "POST", "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.1-8b-instant",
            "messages": [
                {"role": "system", "content": long_system},
                {"role": "user", "content": "how many projects are at high risk?"}
            ],
            "stream": True,
            "max_tokens": 80,
            "temperature": 0.2,
        },
    ) as resp:
        print(f"HTTP Status: {resp.status_code}")
        for line in resp.iter_lines():
            if not line or not line.startswith("data: "): continue
            raw = line[6:]
            if raw == "[DONE]": break
            try:
                d = json.loads(raw)
                choices = d.get("choices", [])
                if not choices: continue
                delta = choices[0].get("delta", {})
                c = delta.get("content", "")
                if c: content2.append(c)
            except: pass

print(f"Content chunks with long prompt: {len(content2)}")
print(f"Content: {''.join(content2)}")

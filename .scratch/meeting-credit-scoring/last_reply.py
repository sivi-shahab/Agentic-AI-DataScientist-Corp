#!/usr/bin/env python3
"""Print the final assistant text of a role's session once its turn has ended.

Usage: last_reply.py <role> <min_user_turns>
Exits 2 if the turn is still running (last record is not a finished assistant text turn).
"""
import json
import sys
from pathlib import Path

PROJECT = Path("/root/.claude/projects/-root-AI-DS-Factory-neon-ds-factory")


def transcript(role: str) -> Path:
    hits = [p for p in PROJECT.glob("*.jsonl") if f'"customTitle":"{role}"' in p.read_text(encoding="utf-8", errors="ignore")]
    return max(hits, key=lambda p: p.stat().st_mtime)


def main() -> int:
    role, min_turns = sys.argv[1], int(sys.argv[2])
    recs = [json.loads(line) for line in transcript(role).read_text(encoding="utf-8").splitlines() if line.strip()]
    msgs = [r for r in recs if r.get("type") in ("user", "assistant") and not r.get("isSidechain")]
    user_prompts = [m for m in msgs if m["type"] == "user" and isinstance(m["message"].get("content"), str)]
    if len(user_prompts) < min_turns:
        return 2
    last = msgs[-1] if msgs else None
    if not last or last["type"] != "assistant" or last["message"].get("stop_reason") not in ("end_turn", "stop_sequence"):
        return 2
    # Collect assistant text blocks after the last real user prompt.
    idx = max(i for i, m in enumerate(msgs) if m["type"] == "user" and isinstance(m["message"].get("content"), str))
    texts = []
    for m in msgs[idx + 1:]:
        if m["type"] == "assistant":
            for block in m["message"].get("content", []):
                if block.get("type") == "text" and block["text"].strip():
                    texts.append(block["text"].strip())
    print("\n\n".join(texts))
    return 0


if __name__ == "__main__":
    sys.exit(main())

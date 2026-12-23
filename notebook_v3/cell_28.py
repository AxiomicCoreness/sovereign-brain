# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import json
from pathlib import Path

WORK = Path("/work")
OUT_FILE = WORK / "prepared_sft.jsonl"

# Candidate source files visible in your /work directory
CANDIDATE_FILES = [
    WORK / "deepinfer_drive_sft.jsonl",
    WORK / "deepinfer_moe_chain.jsonl",
    WORK / "2026-10-30-cl-lessons.jsonl",
    WORK / "2026-10-30-ledger-dynamics.jsonl",
    WORK / "router_trace.jsonl",
]

# Also catch any other .jsonl files in /work just in case
all_jsonl = list(dict.fromkeys([*CANDIDATE_FILES, *sorted(WORK.glob("*.jsonl"))]))

def extract_pair(row: dict):
    """Normalize common SFT / chat / trace JSON schemas into (prompt, answer)."""
    # 1. Direct key pairs
    prompt_keys = ("prompt", "instruction", "question", "input", "query", "user", "context", "problem")
    answer_keys = ("answer", "output", "response", "completion", "target", "assistant", "solution", "reply")

    p_val = next((row[k] for k in prompt_keys if isinstance(row.get(k), str) and row[k].strip()), None)
    a_val = next((row[k] for k in answer_keys if isinstance(row.get(k), str) and row[k].strip()), None)

    # Combine instruction + input if both exist
    if isinstance(row.get("instruction"), str) and isinstance(row.get("input"), str) and row["input"].strip():
        p_val = f"{row['instruction'].strip()}\n\n{row['input'].strip()}"

    if p_val and a_val:
        return p_val.strip(), a_val.strip()

    # 2. Chat / messages format: [{"role": "user", "content": ...}, {"role": "assistant", "content": ...}]
    msgs = row.get("messages") or row.get("conversations")
    if isinstance(msgs, list):
        user_parts, asst_parts = [], []
        for m in msgs:
            if not isinstance(m, dict):
                continue
            role = (m.get("role") or m.get("from") or "").lower()
            text = m.get("content") or m.get("value") or m.get("text") or ""
            if isinstance(text, str) and text.strip():
                if role in ("user", "human", "system"):
                    user_parts.append(text.strip())
                elif role in ("assistant", "gpt", "bot", "model"):
                    asst_parts.append(text.strip())
        if user_parts and asst_parts:
            return "\n\n".join(user_parts), "\n\n".join(asst_parts)

    # 3. Single 'text' field (split if formatted with ### Response: or similar)
    if isinstance(row.get("text"), str) and "### Response:" in row["text"]:
        parts = row["text"].split("### Response:", 1)
        if parts[0].strip() and parts[1].strip():
            return parts[0].replace("### Instruction:", "").strip(), parts[1].strip()

    return None

converted = []
seen_prompts = set()

for path in all_jsonl:
    if not path.is_file() or path == OUT_FILE:
        continue

    file_count = 0
    sample_keys = None
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue

            if not isinstance(row, dict):
                continue
            if sample_keys is None:
                sample_keys = list(row.keys())

            pair = extract_pair(row)
            if pair:
                prompt, answer = pair
                if prompt not in seen_prompts:
                    seen_prompts.add(prompt)
                    converted.append({"prompt": prompt, "answer": answer, "source": path.name})
                    file_count += 1

    print(f"{path.name}: extracted {file_count} usable rows (keys={sample_keys})")

if not converted:
    raise RuntimeError("No usable rows found in any /work/*.jsonl file. Check the printed keys above.")

with open(OUT_FILE, "w", encoding="utf-8") as f:
    for item in converted:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

print(f"\nSaved {len(converted)} total prompt/answer rows to {OUT_FILE}")
print("Sample row:", json.dumps(converted[0], indent=2)[:400])

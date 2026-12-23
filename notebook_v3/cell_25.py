# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 4. Tokenize & Mask Prompts - template built from scratch
# ============================================================
MAX_SEQ_LEN = globals().get("MAX_SEQ_LEN", 1024)

DS_BOS = "<｜begin▁of▁sentence｜>"
DS_EOS = "<｜end▁of▁sentence｜>"
IM_START = "<|im_start|>"
IM_END = "<|im_end|>"

def token_id(tok, token):
    idx = token.convert_tokens_to_ids(token)
    if idx is None or idx == tok.unk_token_id:
        return None
    return idx

DS_BOS_ID, DS_EOS_ID = token_id(token, DS_BOS), token_id(token, DS_EOS)
IM_START_ID, IM_END_ID = token_id(token, IM_START), token_id(token, IM_END)

FORCE_STYLE = None

if FORCE_STYLE:
    STYLE = FORCE_STYLE
elif DS_BOS_ID is not None and DS_EOS_ID is not None:
    STYLE = "deepseek"
elif IM_START_ID is not None and IM_END_ID is not None:
    STYLE = "im_start"
else:
    raise RuntimeError("tokenizer has neither DeepSeek nor im_start control tokens")

print(f"chat template: {STYLE}")

def _enc(text):
    return token.encode(text, add_special_tokens=False)

def _default_system_block():
    if STYLE != "im_start":
        return ""
    probe = token.apply_chat_template([{"role": "user", "content": "x"}],
                                    tokenize=False, add_generation_prompt=False)
    end = probe.find(IM_END)
    if probe.startswith(IM_START + "system") and end != -1:
        return probe[:end + len(IM_END) + 1]
    return ""

DEFAULT_SYSTEM = _default_system_block()
if DEFAULT_SYSTEM:
    print(f"default system turn: {DEFAULT_SYSTEM.splitlines()[0][:60]} ...")

def build_segments(msgs, style):
    segs = []

    if style == "deepseek":
        segs.append(([DS_BOS_ID], False))
        for m in msgs:
            role, content = m["role"], m["content"]
            if role == "system":
                segs += [(_enc("System: "), False), (_enc(content), False), (_enc("\n\n"), False)]
            elif role == "user":
                segs += [(_enc("User: "), False), (_enc(content), False), (_enc("\n\n"), False)]
            else:
                segs += [(_enc("Assistant: "), False),
                         (_enc(content), True),
                         ([DS_EOS_ID], True)]
        return segs

    if not msgs or msgs[0].get("role") != "system":
        segs.append((_enc(DEFAULT_SYSTEM), False))

    for m in msgs:
        role, content = m["role"], m["content"]
        answer = role == "assistant"
        segs += [([IM_START_ID], False),
                 (_enc(role + "\n"), False),
                 (_enc(content), answer),
                 ([IM_END_ID], answer),
                 (_enc("\n"), False)]
    return segs

def encode(msgs):
    ids, labels = [], []
    for chunk, supervised in build_segments(msgs, STYLE):
        ids.extend(chunk)
        labels.extend(chunk if supervised else [-100] * len(chunk))

    ids, labels = ids[:MAX_SEQ_LEN], labels[:MAX_SEQ_LEN]
    if not any(lab != -100 for lab in labels):
        return None
    return {"input_ids": ids, "labels": labels, "attention_mask": [1] * len(ids)}

if STYLE == "im_start":
    probe = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    ref = tok.apply_chat_template(probe, tokenize=True, add_generation_prompt=False)
    mine = encode(probe)["input_ids"]
    print(f"  cross-check vs tokenizer template: {'identical' if ref == mine else 'DIFFERS'}")
    if ref != mine:
        print(f"    tokenizer: {ref}")
        print(f"    built    : {mine}")

def encode_split(convs, name):
    out, skipped = [], 0
    for m in convs:
        e = encode(m)
        if e is None:
            skipped += 1
            continue
        out.append(e)
    print(f"  {name:<5} {len(convs):3d} conversations -> {len(out):3d} sequences ({skipped} dropped)")
    return out

print("\nTokenizing datasets...")
train_encoded = encode_split(train_convs, "train")
eval_encoded = encode_split(eval_convs, "eval")

if not train_encoded:
    raise RuntimeError("no usable training sequences - check cell 2")

sample = train_encoded[0]
kept = [i for i, lab in enumerate(sample["labels"]) if lab != -100]
print(f"\nSanity Check: {len(kept)} unmasked tokens out of {len(sample['labels'])} total.")
print("\nFirst supervised span:")
print(tok.decode(sample["input_ids"][kept[0]:kept[-1] + 1])[:400])

lens = [len(x["input_ids"]) for x in train_encoded]
print(f"\nTokens/conversation: mean {sum(lens) / len(lens):.0f} | max {max(lens)} (cap {MAX_SEQ_LEN})")

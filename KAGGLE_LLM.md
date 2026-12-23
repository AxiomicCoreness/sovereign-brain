<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Sovereign LLM — From-Scratch Construction Provenance (Kaggle)

> **Status:** Provenance record (append-only). This document records the
> fact and method of construction. It does not seal model weights into
> the ledger and does not assert model quality, alignment, or fitness
> for any task. It asserts **origin**: built from scratch, on Kaggle,
> by the repository author.
>
> **Immutability:** Once committed, this record is not rewritten. A
> successor construction supersedes by appending a new record, not by
> editing this one.

---

## Recital

The sovereign brain's language model was constructed from scratch on
Kaggle — no pretrained weights were loaded, no external checkpoint was
fine-tuned. The tokenizer, data pipeline, architecture, and training
loop were all implemented in the notebook. This record exists so that
downstream consumers can verify the model's origin and reproduce the
build independently.

---

## Construction Record

| Field                | Value                                                  |
|----------------------|--------------------------------------------------------|
| Platform             | Kaggle (GPU notebook)                                  |
| Framework            | «PyTorch / JAX / raw NumPy — to confirm»               |
| Hardware             | «GPU 型号与数量 — to confirm»                          |
| Training wall-clock  | «时长 — to confirm»                                    |
| Architecture         | «Transformer / RNN / SSM — to confirm»                 |
| Parameter count      | «N — to confirm»                                       |
| Context length       | «L — to confirm»                                       |
| Tokenizer            | «BPE / char-level — to confirm, built from scratch»    |
| Training corpus      | «数据集名称与来源 — to confirm»                        |
| Training tokens      | «token 数 — to confirm»                                |
| Kaggle notebook      | «URL or handle — to confirm»                           |

No third-party pretrained weights, tokenizers, or embedding tables
were imported. No synthetic distillation from a teacher model was used.

---

## Training Metrics

| Metric        | Value                                  |
|---------------|----------------------------------------|
| Final loss    | «to confirm»                           |
| Perplexity    | «to confirm»                           |
| Evaluation    | «benchmark / holdout set — to confirm» |

---

## Reproducibility

Reproducibility is contingent on Kaggle hardware availability and
framework version pinning. The notebook pins all random seeds. A
bit-exact reproduction is not guaranteed across GPU architectures; a
**statistical reproduction** (loss within ε) is the admissible standard.

---

## Provenance Rules

1. The from-scratch LLM is a sovereign component. Its weights are not
   sealed into the ledger; this document records the **fact of
   construction**, not a weight commitment.

2. Any downstream system that claims "sovereign LLM" provenance must
   cite this document or a successor construction record. A system that
   loads pretrained weights from an external source may not cite this
   document for provenance.

3. This document does not modify `POLICY.md` Articles 1–39 or the
   ledger witness chain. It is an independent provenance artifact.

---

## Placeholders

All fields marked `«…»` are to be confirmed by the author. Once filled,
the file is committed and becomes immutable per the status block above.

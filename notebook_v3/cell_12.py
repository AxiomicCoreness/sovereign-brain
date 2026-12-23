# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# CELL 1: Train Student Tensors (.npz) Against Inkling-2-Mini-Uncensored
# ==============================================================================
# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org/10.5281/zenodo.23378305)
# DeepInfer model design is by Clarke Yoursa Tee
# Cell 1 of square-one rebuild (newest notebook): DeepInfer-132L (largest copy, F16) trained against
# Inkling-2-Mini-Uncensored as teacher. No F16 model file is written: only the trained tensors go to
# /work/out/DI-132L-ink2unc-trained*.npz by default. Cell 2 quantizes DeepInfer-132L + these trained tensors to Q5_K_S; Cell 3 produces Q6_K.
# Same method as the square-one cell_132L_f16_train run (all 132 blocks kept, no layer cut).
# Overrides: DI_SRC (student path), DI_INK_SRC (teacher path), DI_OUT_DIR, DI_TRAIN_SECONDS.
# Next cell is sent only after this one finishes.
# Cell 1 v5 - Uncensored-AD-Q4_K teacher (dequantized) -> trained student tensors (.npz) -> Cell 2 Q5_K_S -> Cell 3 Q6_K (numpy + gguf-py, no llama, no F16 model file).

import os, sys, gc, time, mmap, shutil, subprocess, importlib.metadata
from datetime import datetime
from pathlib import Path

def log(msg): print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)
def _ver(d):
    try: return importlib.metadata.version(d)
    except importlib.metadata.PackageNotFoundError: return None
if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(f"gguf {_ver('gguf')} already imported - restart the kernel, then rerun this cell")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)
import numpy as np
from gguf import GGUFReader, GGMLQuantizationType as QT
from gguf.quants import dequantize

PER_EXPERT = 8          # calibration tokens per teacher expert
TOPK = 64               # teacher probs kept per token
N_TRAIN = 2             # trained last blocks
TRAIN_SECONDS = int(os.environ.get("DI_TRAIN_SECONDS", "3600"))
BATCH, LR = 64, 1e-5
F16_MAX = 65504.0
F32 = np.float32
WORK = Path(os.environ.get("WORK", "/work")).expanduser()
OUT_DIR = Path(os.environ.get("DI_OUT_DIR", str(WORK / "out"))).expanduser()

def gb(n): return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"
def drop_pages(r):
    try: r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception: pass

def _types(p):
    r = GGUFReader(str(p), "r"); c = {}
    for t in r.tensors: c[t.tensor_type.name] = c.get(t.tensor_type.name, 0) + 1
    nb = sum(1 for t in r.tensors if t.name.endswith("attn_norm.weight")); drop_pages(r); del r; gc.collect()
    return c, nb
def _find(pats):
    seen, out = set(), []
    for root in ("/work", "/datasets", "/root", "/home"):
        if not os.path.isdir(root): continue
        for pat in pats:
            for p in Path(root).rglob(pat):
                rp = p.resolve()
                if rp in seen or not p.is_file() or p.name.endswith(".tmp"): continue
                seen.add(rp); out.append(p)
    return out

_stu = [p for p in _find(["DeepInfer-132L*.gguf"]) if "66L" not in p.name]
_tea = _find(["Inkling-2-Mini-*.gguf", "dspark-Inkling-2-Mini-*.gguf"])
log("DeepInfer-132L candidates:")
for p in sorted(_stu, key=lambda q: -q.stat().st_size):
    c, nb = _types(p); log(f"  {p} | {p.stat().st_size / 1e9:.3f} GB | blocks {nb} | types {c}")
log("Inkling 2 candidates:")
for p in _tea:
    c, nb = _types(p); log(f"  {p} | {p.stat().st_size / 1e9:.3f} GB | blocks {nb} | types {c}")
_configured_student = Path(os.environ["DI_SRC"]).expanduser() if os.environ.get("DI_SRC") else OUT_DIR / "DeepInfer-132L.gguf"
STU = _configured_student if _configured_student.is_file() or os.environ.get("DI_SRC") else (max(_stu, key=lambda q: q.stat().st_size) if _stu else _configured_student)
_unc = sorted([p for p in _tea if "uncensored" in p.name.lower()], key=lambda q: -q.stat().st_size)
if os.environ.get("DI_INK_SRC"):
    TEA = Path(os.environ["DI_INK_SRC"])
elif _unc:
    TEA = _unc[0]
else:
    raise SystemExit("Inkling-2-Mini-Uncensored*.gguf not found under /work, /datasets, /root, /home - nothing written (BF16/abliterated are NOT used as fallback; set DI_INK_SRC)")
if "uncensored" not in TEA.name.lower() and not os.environ.get("DI_INK_SRC"):
    raise SystemExit(f"teacher {TEA.name} is not the Uncensored file - nothing written")
if STU.is_file():
    _c, _nb = _types(STU)
    _fl = sum(v for k, v in _c.items() if k in ("F16", "BF16", "F32")); _all = sum(_c.values())
    if _nb != 132: raise SystemExit(f"student {STU.name} has {_nb} blocks, not 132 - nothing written")
    if _fl != _all: raise SystemExit(f"student {STU.name} is not all-float ({_c}) - nothing written; set DI_SRC to the F16 DeepInfer-132L")
OUT_DIR.mkdir(parents=True, exist_ok=True)
os.environ["DI_OUT_DIR"] = str(OUT_DIR)
_base = "DI-132L-ink2unc-trained"
FINAL = OUT_DIR / f"{_base}.npz"; _n = 2
while FINAL.exists() or FINAL.with_name(FINAL.name + ".tmp").exists():
    FINAL = OUT_DIR / f"{_base}-v{_n}.npz"; _n += 1
TMP = FINAL.with_name(FINAL.name + ".tmp")
log(f"student {STU} | teacher {TEA} | output {FINAL}")
for p in (STU, TEA):
    if not p.is_file():
        raise FileNotFoundError(f"{p} not found - nothing written (set DI_SRC / DI_INK_SRC)")
for p in (FINAL, TMP):
    if p.exists():
        raise FileExistsError(f"{p} already exists - nothing deleted; move it yourself")
free = shutil.disk_usage(FINAL.parent).free
if free < 2e9:
    raise OSError(f"free disk {gb(free)} < 2 GB")
T_START = time.time()

# ---- 1. shared vocab ----
_bs = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256)); _cs, _n = _bs[:], 0
for _b in range(256):
    if _b not in _bs: _bs.append(_b); _cs.append(256 + _n); _n += 1
U2B = {chr(c): b for b, c in zip(_bs, _cs)}
def vocab_bytes(r):
    f, model = r.fields["tokenizer.ggml.tokens"], str(r.fields["tokenizer.ggml.model"].contents())
    ty = r.fields["tokenizer.ggml.token_type"].contents() if "tokenizer.ggml.token_type" in r.fields else None
    out = {}
    for i, j in enumerate(f.data):
        if ty is not None and int(ty[i]) != 1: continue
        t = bytes(f.parts[j]).decode("utf-8", "replace")
        if model == "gpt2":
            if not all(c in U2B for c in t): continue
            b = bytes(U2B[c] for c in t)
        elif len(t) == 6 and t.startswith("<0x") and t.endswith(">"): b = bytes([int(t[3:5], 16)])
        else: b = t.replace("\u2581", " ").encode("utf-8")
        out.setdefault(b, i)
    return out
rs, rt = GGUFReader(str(STU), "r"), GGUFReader(str(TEA), "r")
ARCH, TARCH = rs.fields["general.architecture"].contents(), rt.fields["general.architecture"].contents()
vs, vt = vocab_bytes(rs), vocab_bytes(rt)
shared = sorted(set(vs) & set(vt))
s_ids = np.array([vs[b] for b in shared], np.int64); t_ids = np.array([vt[b] for b in shared], np.int64)
del vs, vt, shared
log(f"student {STU.name} ({ARCH}) | teacher {TEA.name} ({TARCH}) | shared tokens {len(s_ids):,}")
if len(s_ids) < 1000:
    raise RuntimeError(f"only {len(s_ids)} shared tokens - nothing written")

def kvf(r, a, k, d):
    f = r.fields.get(f"{a}.{k}")
    return f.contents() if f is not None else d
def f32(T, nm, rows=None):
    t = T[nm]
    return dequantize(np.ascontiguousarray(t.data if rows is None else t.data[rows]), t.tensor_type).astype(F32)
def rms(x, eps): r = 1 / np.sqrt((x * x).mean(-1, keepdims=True) + eps); return x * r, r

# ---- 2. calibration tokens from the teacher router ----
TT = {t.name: t for t in rt.tensors}
TEPS = float(kvf(rt, TARCH, "attention.layer_norm_rms_epsilon", 1e-6))
MOE = sorted({int(n.split(".")[1]) for n in TT if n.endswith(".ffn_gate_inp.weight")})
G = f32(TT, f"blk.{MOE[0]}.ffn_gate_inp.weight")
def tnorm(i): return f32(TT, f"blk.{i}.ffn_norm.weight") if f"blk.{i}.ffn_norm.weight" in TT else 1.0
top, marg, order = np.empty(len(t_ids), np.int32), np.empty(len(t_ids), F32), np.argsort(t_ids)
for a in range(0, len(order), 8192):
    sel = order[a:a + 8192]
    g = (rms(f32(TT, "token_embd.weight", t_ids[sel]), TEPS)[0] * tnorm(MOE[0])) @ G.T
    gs = np.sort(g, 1); top[sel] = g.argmax(1); marg[sel] = gs[:, -1] - gs[:, -2]
cal = []
for e in range(G.shape[0]):
    idx = np.nonzero(top == e)[0]; cal += list(idx[np.argsort(-marg[idx])[:PER_EXPERT]])
cal = np.array(sorted(cal), np.int64); N = len(cal)
del G, top, marg, order
log(f"calibration tokens {N} from {len(MOE)} MoE blocks' first router")

# ---- 3. teacher targets: 1-token contexts through the MoE FFN path ----
NUSED = int(kvf(rt, TARCH, "expert_used_count", 8)); GATING = int(kvf(rt, TARCH, "expert_gating_func", 1))
WNORM = bool(kvf(rt, TARCH, "expert_weights_norm", GATING == 2)); WSCALE = float(kvf(rt, TARCH, "expert_weights_scale", 1.0) or 1.0)
CAP = kvf(rt, TARCH, "final_logit_softcapping", None)
used = {"token_embd.weight", "output_norm.weight", "output.weight"}
h = f32(TT, "token_embd.weight", t_ids[cal])
for i in MOE:
    p = f"blk.{i}."; used |= {p + "ffn_norm.weight", p + "ffn_gate_inp.weight", p + "ffn_gate_up_exps.weight", p + "ffn_down_exps.weight"}
    x = rms(h, TEPS)[0] * tnorm(i)
    lg = x @ f32(TT, p + "ffn_gate_inp.weight").T
    pr = 1 / (1 + np.exp(-lg)) if GATING == 2 else np.exp(lg - lg.max(1, keepdims=True))
    if GATING != 2: pr /= pr.sum(1, keepdims=True)
    sel = np.argsort(-pr, 1)[:, :NUSED]; wt = np.take_along_axis(pr, sel, 1)
    if WNORM: wt /= wt.sum(1, keepdims=True)
    wt *= WSCALE; out = np.zeros_like(h)
    for e in np.unique(sel):
        rows, k = np.nonzero(sel == e)
        gu = x[rows] @ f32(TT, p + "ffn_gate_up_exps.weight", e).T; nf = gu.shape[1] // 2
        act = gu[:, :nf] / (1 + np.exp(-gu[:, :nf])) * gu[:, nf:]
        out[rows] += (act @ f32(TT, p + "ffn_down_exps.weight", e).T) * wt[rows, k][:, None]
    h = h + out; drop_pages(rt)
    log(f"teacher block {i} done | {(time.time() - T_START) / 60:.1f} min")
skipped = sorted({n.split(".", 2)[-1] for n in TT if n not in used})
log(f"teacher tensors skipped (approximation): {skipped}")
x = rms(h, TEPS)[0] * f32(TT, "output_norm.weight")
HEAD = "output.weight" if "output.weight" in TT else "token_embd.weight"
zt = np.empty((N, len(t_ids)), F32)
for a in range(0, len(t_ids), 16384):
    zt[:, a:a + 16384] = x @ f32(TT, HEAD, t_ids[a:a + 16384]).T
if CAP: zt = np.tanh(zt / float(CAP)) * float(CAP)
TK = np.argpartition(-zt, TOPK, 1)[:, :TOPK]
TP = np.exp(np.take_along_axis(zt, TK, 1) - zt.max(1, keepdims=True)); TP /= TP.sum(1, keepdims=True)
del zt, h, x; drop_pages(rt); del rt, TT; gc.collect()
log(f"teacher targets done | top-{TOPK} mass renormalized over S | {(time.time() - T_START) / 60:.1f} min")

# ---- 4. student: frozen blocks, then training ----
ST = {t.name: t for t in rs.tensors}
NL = int(kvf(rs, ARCH, "block_count", 0)); EPS = float(kvf(rs, ARCH, "attention.layer_norm_rms_epsilon", 1e-6))
NH, NKV = int(kvf(rs, ARCH, "attention.head_count", 0)), int(kvf(rs, ARCH, "attention.head_count_kv", 0))
PARTS = ("attn_norm.weight", "attn_v.weight", "attn_v.bias", "attn_output.weight", "attn_output.bias",
         "ffn_norm.weight", "ffn_gate.weight", "ffn_up.weight", "ffn_down.weight")
def load_block(i): return {s: f32(ST, f"blk.{i}.{s}") for s in PARTS if f"blk.{i}.{s}" in ST}
def blk_fwd(P, x):
    n1, r1 = rms(x, EPS); a = n1 * P["attn_norm.weight"]
    v = a @ P["attn_v.weight"].T + P.get("attn_v.bias", 0); hd = v.shape[1] // NKV
    att = np.repeat(v.reshape(-1, NKV, hd), NH // NKV, 1).reshape(len(x), NH * hd)
    x1 = x + att @ P["attn_output.weight"].T + P.get("attn_output.bias", 0)
    n2, r2 = rms(x1, EPS); f = n2 * P["ffn_norm.weight"]
    gt, up = f @ P["ffn_gate.weight"].T, f @ P["ffn_up.weight"].T
    sg = 1 / (1 + np.exp(-gt)); m = gt * sg * up
    return x1 + m @ P["ffn_down.weight"].T, (n1, r1, a, att, n2, r2, f, gt, up, sg, m)
def rms_bwd(dy, n, r, g): dn = dy * g; return r * (dn - n * (dn * n).mean(-1, keepdims=True)), (dy * n).sum(0)
def blk_bwd(P, c, dx2):
    n1, r1, a, att, n2, r2, f, gt, up, sg, m = c; D = {}
    D["ffn_down.weight"] = dx2.T @ m; dm = dx2 @ P["ffn_down.weight"]
    dup, dgt = dm * gt * sg, dm * up * sg * (1 + gt * (1 - sg))
    D["ffn_gate.weight"], D["ffn_up.weight"] = dgt.T @ f, dup.T @ f
    dx1, D["ffn_norm.weight"] = rms_bwd(dgt @ P["ffn_gate.weight"] + dup @ P["ffn_up.weight"], n2, r2, P["ffn_norm.weight"])
    dx1 += dx2
    D["attn_output.weight"] = dx1.T @ att
    if "attn_output.bias" in P: D["attn_output.bias"] = dx1.sum(0)
    hd = P["attn_v.weight"].shape[0] // NKV
    dv = (dx1 @ P["attn_output.weight"]).reshape(-1, NKV, NH // NKV, hd).sum(2).reshape(len(dx2), -1)
    D["attn_v.weight"] = dv.T @ a
    if "attn_v.bias" in P: D["attn_v.bias"] = dv.sum(0)
    dx0, D["attn_norm.weight"] = rms_bwd(dv @ P["attn_v.weight"], n1, r1, P["attn_norm.weight"])
    return dx0 + dx1, D

h = f32(ST, "token_embd.weight", s_ids[cal])
for i in range(NL - N_TRAIN):
    h = blk_fwd(load_block(i), h)[0]; drop_pages(rs)
    if (i + 1) % 20 == 0: log(f"student frozen block {i + 1}/{NL - N_TRAIN} | {(time.time() - T_START) / 60:.1f} min")
TB = list(range(NL - N_TRAIN, NL))
P = {i: load_block(i) for i in TB}; P["out"] = {"output_norm.weight": f32(ST, "output_norm.weight")}
for i in TB:
    for s in PARTS:
        if f"blk.{i}.{s}" in ST and ST[f"blk.{i}.{s}"].tensor_type not in (QT.F16, QT.F32):
            raise TypeError(f"blk.{i}.{s} is {ST[f'blk.{i}.{s}'].tensor_type.name}, not F16/F32 - nothing written")
E = f32(ST, "output.weight" if "output.weight" in ST else "token_embd.weight", s_ids)
drop_pages(rs)

def loss_grad(h0, k, p, grad=True):
    x, caches = h0, []
    for i in TB:
        x, c = blk_fwd(P[i], x); caches.append(c)
    n, r = rms(x, EPS); z = (n * P["out"]["output_norm.weight"]) @ E.T
    z -= z.max(1, keepdims=True); q = np.exp(z); q /= q.sum(1, keepdims=True)
    L = float(-(p * np.log(np.take_along_axis(q, k, 1) + 1e-30)).sum(1).mean())
    if not grad: return L, None
    np.put_along_axis(q, k, np.take_along_axis(q, k, 1) - p, 1); q /= len(h0)
    dx, dgf = rms_bwd(q @ E, n, r, P["out"]["output_norm.weight"]); G = {"out": {"output_norm.weight": dgf}}
    for i, c in zip(reversed(TB), reversed(caches)):
        dx, G[i] = blk_bwd(P[i], c, dx)
    return L, G
def eval_loss(ix):
    tot = 0.0
    for a in range(0, len(ix), 256):
        j = ix[a:a + 256]; tot += loss_grad(h[j], TK[j], TP[j], False)[0] * len(j)
    return tot / len(ix)
HOLD = np.arange(N)[::10]; TRN = np.setdiff1d(np.arange(N), HOLD)
L0h, L0t = eval_loss(HOLD), eval_loss(TRN)
log(f"loss before: held-out {L0h:.4f} | train {L0t:.4f} | {len(TRN)} train / {len(HOLD)} held-out tokens")
M = {g: {s: np.zeros_like(w) for s, w in d.items()} for g, d in P.items()}
V = {g: {s: np.zeros_like(w) for s, w in d.items()} for g, d in P.items()}
rng, step, t0 = np.random.default_rng(0), 0, time.time()
while time.time() - t0 < TRAIN_SECONDS:
    b = rng.choice(TRN, min(BATCH, len(TRN)), replace=False); step += 1
    L, G = loss_grad(h[b], TK[b], TP[b])
    for g, d in G.items():
        for s, gr in d.items():
            M[g][s] = 0.9 * M[g][s] + 0.1 * gr; V[g][s] = 0.999 * V[g][s] + 0.001 * gr * gr
            P[g][s] -= LR * (M[g][s] / (1 - 0.9 ** step)) / (np.sqrt(V[g][s] / (1 - 0.999 ** step)) + 1e-8)
    if step % 50 == 0: log(f"step {step} | batch loss {L:.4f} | {(time.time() - t0) / 60:.1f}/{TRAIN_SECONDS / 60:.0f} min")
del M, V; gc.collect()
L1h, L1t = eval_loss(HOLD), eval_loss(TRN)
log(f"loss after {step} steps: held-out {L0h:.4f} -> {L1h:.4f} | train {L0t:.4f} -> {L1t:.4f}")

# ---- 5. write: trained tensors only (no F16 model file) -> Cell 2 quantizes straight to Q5_K_S, Cell 3 to Q6_K ----
_tr = {}
for g, d in P.items():
    for s_, w in d.items():
        nm = s_ if g == "out" else f"blk.{g}.{s_}"
        t = ST[nm]
        if list(w.shape) != [int(v_) for v_ in reversed(list(t.shape))] and w.size != int(t.n_elements):
            raise RuntimeError(f"{nm}: trained shape {w.shape} vs tensor {list(t.shape)} - nothing written")
        _tr[nm] = np.ascontiguousarray(w.astype(F32))
with open(TMP, "xb") as fo:
    np.savez(fo, **_tr); fo.flush(); os.fsync(fo.fileno())
chk = np.load(TMP)
if sorted(chk.files) != sorted(_tr): raise RuntimeError(f"verify failed - {TMP.name} kept")
del chk
os.replace(TMP, FINAL)
DI_TRAINED = str(FINAL)
os.environ["DI_TRAINED"] = DI_TRAINED
import hashlib
_h = hashlib.sha256()
with open(FINAL, "rb") as f_:
    while (b_ := f_.read(1 << 24)): _h.update(b_)
log(f"student {STU} ({gb(STU.stat().st_size)}) untouched | teacher {TEA.name}")
log(f"trained tensors {len(_tr)} ({sum(v_.size for v_ in _tr.values()):,} params) -> {FINAL} | {gb(FINAL.stat().st_size)} | sha256 {_h.hexdigest()}")
log(f"{(time.time() - T_START) / 60:.1f} min total. Next: Cell 2 builds Q5_K_S from DeepInfer-132L + this file (DI_TRAINED={FINAL})")
print("DI132_INK2UNC_TRAINED_OK  next: Cell 2 Q5_K_S")


# ==============================================================================
# CELL 2: Quantize DeepInfer-132L + Trained NPZ to Q5_K_S or Q6_K
# ==============================================================================
# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org)
# DeepInfer model design is by Clarke Yoursa Tee
# Cell 2: Quantizes DeepInfer-132L.gguf / Ink2-uad-F16.gguf to Q5_K_S/Q6_K
# Overrides: DI_SRC, DI_TRAINED (or DI_NPZ), DI_OUT_DIR, DI_QUANT
import os
import sys
import gc
import mmap
import shutil
import subprocess
import importlib.metadata
from datetime import datetime
from pathlib import Path


def log(msg):
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{ts}] {msg}", flush=True)


def _ver(pkg):
    try:
        return importlib.metadata.version(pkg)
    except importlib.metadata.PackageNotFoundError:
        return None


if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(
            f"gguf {_ver('gguf')} already imported - restart kernel first"
        )
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"],
        check=True,
    )

import numpy as np
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT
from gguf.quants import dequantize, quantize

F32 = np.float32
QK_K = 256
Q5_K_TYPE_SIZE = 176
Q6_K_TYPE_SIZE = 210


def quantize_row_q5_K(rows: np.ndarray) -> np.ndarray:
    rows = np.ascontiguousarray(rows, dtype=F32)
    if rows.ndim == 0 or rows.shape[-1] % QK_K:
        raise ValueError(f"Q5_K rows must end in a multiple of {QK_K}")
    orig_shape = rows.shape
    flat_blocks = rows.reshape(-1, QK_K)
    n_blocks = flat_blocks.shape[0]
    xb = flat_blocks.reshape(n_blocks, 8, 32)

    xmin = np.minimum(0.0, np.min(xb, axis=-1))
    xmax = np.maximum(0.0, np.max(xb, axis=-1))
    sub_scales = (xmax - xmin) / 31.0
    sub_mins = -xmin

    max_sc = np.max(sub_scales, axis=-1, keepdims=True)
    max_mn = np.max(sub_mins, axis=-1, keepdims=True)

    d_f32 = np.where(max_sc > 0.0, max_sc / 63.0, 0.0)
    dmin_f32 = np.where(max_mn > 0.0, max_mn / 63.0, 0.0)
    d_f16 = d_f32.astype(np.float16)
    dmin_f16 = dmin_f32.astype(np.float16)
    d_f32 = d_f16.astype(F32)
    dmin_f32 = dmin_f16.astype(F32)

    inv_d = np.where(d_f32 > 0.0, 1.0 / d_f32, 0.0)
    inv_dm = np.where(dmin_f32 > 0.0, 1.0 / dmin_f32, 0.0)

    sc_u6 = np.clip(np.round(sub_scales * inv_d), 0, 63).astype(np.uint8)
    mn_u6 = np.clip(np.round(sub_mins * inv_dm), 0, 63).astype(np.uint8)

    eff_sc = (d_f32 * sc_u6.astype(F32))[..., None]
    eff_mn = (dmin_f32 * mn_u6.astype(F32))[..., None]
    inv_eff = np.where(eff_sc > 0.0, 1.0 / eff_sc, 0.0)

    q_u5 = (
        np.clip(np.round((xb + eff_mn) * inv_eff), 0, 31)
        .astype(np.uint8)
        .reshape(n_blocks, 256)
    )

    scales_packed = np.empty((n_blocks, 12), dtype=np.uint8)
    scales_packed[:, 0:4] = sc_u6[:, 0:4] | ((sc_u6[:, 4:8] >> 4) << 6)
    scales_packed[:, 4:8] = mn_u6[:, 0:4] | ((mn_u6[:, 4:8] >> 4) << 6)
    scales_packed[:, 8:12] = (
        (sc_u6[:, 4:8] & 0x0F) | ((mn_u6[:, 4:8] & 0x0F) << 4)
    )

    q_bits = q_u5.reshape(n_blocks, 8, 32)
    qh = np.zeros((n_blocks, 32), dtype=np.uint8)
    for j in range(8):
        qh |= ((q_bits[:, j, :] >> 4) & 0x01) << j

    q_pairs = q_u5.reshape(n_blocks, 4, 2, 32)
    qs = (
        (q_pairs[:, :, 0, :] & 0x0F) | ((q_pairs[:, :, 1, :] & 0x0F) << 4)
    ).reshape(n_blocks, 128)

    out = np.empty((n_blocks, Q5_K_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:2] = d_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 2:4] = dmin_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 4:16] = scales_packed
    out[:, 16:48] = qh
    out[:, 48:176] = qs

    blocks_per_row = orig_shape[-1] // QK_K
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q5_K_TYPE_SIZE,))


def quantize_row_q6_K(rows: np.ndarray) -> np.ndarray:
    rows = np.ascontiguousarray(rows, dtype=F32)
    if rows.ndim == 0 or rows.shape[-1] % QK_K:
        raise ValueError(f"Q6_K rows must end in a multiple of {QK_K}")
    orig_shape = rows.shape
    flat_blocks = rows.reshape(-1, QK_K)
    n_blocks = flat_blocks.shape[0]
    xb = flat_blocks.reshape(n_blocks, 16, 16)

    max_idx = np.argmax(np.abs(xb), axis=-1, keepdims=True)
    signed_max = np.take_along_axis(xb, max_idx, axis=-1).squeeze(-1)
    sub_scales = signed_max / -32.0
    max_sc = np.max(np.abs(sub_scales), axis=-1, keepdims=True)

    d_f32 = np.where(max_sc > 0.0, max_sc / 127.0, 0.0)
    d_f16 = d_f32.astype(np.float16)
    d_f32 = d_f16.astype(F32)
    inv_d = np.where(d_f32 > 0.0, 1.0 / d_f32, 0.0)

    sc_i8 = np.clip(np.round(sub_scales * inv_d), -128, 127).astype(np.int8)
    eff_scale = d_f32 * sc_i8.astype(F32)
    inv_eff = np.where(eff_scale != 0.0, 1.0 / eff_scale, 0.0)[..., None]

    q_u6 = (
        (np.clip(np.round(xb * inv_eff), -32, 31).astype(np.int16) + 32)
        .astype(np.uint8)
        .reshape(n_blocks, 256)
    )
    q_halves = q_u6.reshape(n_blocks, 2, 4, 32)
    q0 = q_halves[:, :, 0, :]
    q1 = q_halves[:, :, 1, :]
    q2 = q_halves[:, :, 2, :]
    q3 = q_halves[:, :, 3, :]

    ql = np.empty((n_blocks, 2, 64), dtype=np.uint8)
    ql[:, :, 0:32] = (q0 & 0x0F) | ((q2 & 0x0F) << 4)
    ql[:, :, 32:64] = (q1 & 0x0F) | ((q3 & 0x0F) << 4)
    qh = (
        ((q0 >> 4) & 0x03)
        | (((q1 >> 4) & 0x03) << 2)
        | (((q2 >> 4) & 0x03) << 4)
        | (((q3 >> 4) & 0x03) << 6)
    ).reshape(n_blocks, 64)

    out = np.empty((n_blocks, Q6_K_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:128] = ql.reshape(n_blocks, 128)
    out[:, 128:192] = qh
    out[:, 192:208] = sc_i8.view(np.uint8).reshape(n_blocks, 16)
    out[:, 208:210] = d_f16.view(np.uint8).reshape(n_blocks, 2)

    blocks_per_row = orig_shape[-1] // QK_K
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q6_K_TYPE_SIZE,))


def gb(n):
    return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"


def drop_pages(r):
    try:
        r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception:
        pass


def _find(pats):
    seen, out = set(), []
    for root in ("/work/out", "/work", "/datasets", "/root", "/home"):
        if not os.path.isdir(root):
            continue
        for pat in pats:
            for p in Path(root).rglob(pat):
                rp = p.resolve()
                if rp in seen or not p.is_file() or p.name.endswith(".tmp"):
                    continue
                seen.add(rp)
                out.append(p)
    return out


# ---- 0. LOCATE: Source GGUF and trained NPZ ----
TARGET_QUANT = os.environ.get("DI_QUANT", "Q5_K_S").upper()
if TARGET_QUANT not in {"Q5_K_S", "Q6_K"}:
    raise ValueError(
        f"DI_QUANT must be Q5_K_S or Q6_K, got {TARGET_QUANT!r}"
    )

if os.environ.get("DI_OUT_DIR"):
    OUT_DIR = Path(os.environ["DI_OUT_DIR"])
elif os.path.isdir("/work/out"):
    OUT_DIR = Path("/work/out")
else:
    OUT_DIR = Path("/work")
OUT_DIR = OUT_DIR.expanduser()
OUT_DIR.mkdir(parents=True, exist_ok=True)

_stu = _find(["DeepInfer-132L*.gguf"])
if os.environ.get("DI_SRC"):
    STU = Path(os.environ["DI_SRC"]).expanduser()
else:
    preferred_student = OUT_DIR / "DeepInfer-132L.gguf"
    STU = (
        preferred_student
        if preferred_student.is_file()
        else (max(_stu, key=lambda q: q.stat().st_size) if _stu else None)
    )

if STU is None or not STU.is_file():
    raise FileNotFoundError(f"Source GGUF not found: {STU}; set DI_SRC")

# Require trained student NPZ (never silently quantize untrained weights)
trained_map = {}
_npz_env = os.environ.get("DI_TRAINED") or os.environ.get("DI_NPZ")
_npzs = sorted(
    OUT_DIR.glob("DI-132L-ink2unc-trained*.npz"),
    key=lambda p: p.stat().st_mtime,
)
NPZ = (
    Path(_npz_env).expanduser()
    if _npz_env
    else (_npzs[-1] if _npzs else None)
)
if NPZ is None or not NPZ.is_file():
    raise FileNotFoundError(f"Trained NPZ not found: {NPZ}; run Cell 1")

with np.load(str(NPZ), allow_pickle=False) as z:
    for key in z.files:
        trained_map[key] = np.asarray(z[key], dtype=F32)
if not trained_map:
    raise ValueError(f"No trained tensors found in {NPZ}")
log(f"Loaded {len(trained_map)} trained tensors from {NPZ.name}")

# Append-only output naming (-vN via .tmp then os.replace)
_base = f"DI-132L-{TARGET_QUANT}"
FINAL = OUT_DIR / f"{_base}.gguf"
_n = 2
while FINAL.exists() or FINAL.with_name(FINAL.name + ".tmp").exists():
    FINAL = OUT_DIR / f"{_base}-v{_n}.gguf"
    _n += 1
TMP = FINAL.with_name(FINAL.name + ".tmp")

free = shutil.disk_usage(FINAL.parent).free
if free < 2e9:
    raise OSError(f"free disk {gb(free)} < 2 GB - nothing written")

log(f"student {STU} ({gb(STU.stat().st_size)})")
log(f"output  {FINAL} | target={TARGET_QUANT} (free disk {gb(free)})")

# ---- 1. INITIALIZE GGUF WRITER & COPY METADATA ----
reader = GGUFReader(str(STU), "r")

if "general.architecture" not in reader.fields:
    raise ValueError(f"GGUF has no architecture metadata: {STU}")
arch_value = reader.fields["general.architecture"].contents()
arch = (
    arch_value.decode("utf-8")
    if isinstance(arch_value, bytes)
    else str(arch_value)
)
block_key = f"{arch}.block_count"
if block_key not in reader.fields:
    raise ValueError(f"GGUF has no {block_key} metadata: {STU}")
block_count = int(reader.fields[block_key].contents())
if block_count != 132:
    raise ValueError(f"Expected 132-layer GGUF, found {block_count}: {STU}")

tensors_by_name = {tensor.name: tensor for tensor in reader.tensors}
unknown = sorted(set(trained_map) - set(tensors_by_name))
if unknown:
    raise ValueError(f"NPZ tensors absent from GGUF: {unknown[:10]}")
for name, weights in trained_map.items():
    tensor = tensors_by_name[name]
    if weights.size != int(tensor.n_elements):
        raise ValueError(f"NPZ tensor {name} size does not match GGUF")
    if not np.isfinite(weights).all():
        raise ValueError(f"NPZ tensor {name} contains non-finite values")
    expected_shape = tuple(int(dim) for dim in reversed(list(tensor.shape)))
    if weights.shape != expected_shape:
        trained_map[name] = weights.reshape(expected_shape)

writer = GGUFWriter(str(TMP), arch=arch)
writer.data_alignment = 32

ftype_code = 18 if TARGET_QUANT == "Q6_K" else 16

copied_kv, skipped_kv = 0, 0
for fname, field in reader.fields.items():
    if fname.startswith("GGUF.") or fname == "general.architecture":
        continue
    try:
        if fname == "general.file_type":
            writer.add_file_type(ftype_code)
        elif fname == "general.quantization_version":
            writer.add_quantization_version(2)
        else:
            writer.add_key_value(fname, field.contents(), field.types)
        copied_kv += 1
    except Exception:
        skipped_kv += 1

log(f"Metadata: {copied_kv} copied ({skipped_kv} skipped) | arch={arch}")

# ---- 2. STREAM TENSORS -> CUSTOM Q5_K_S / Q6_K QUANTIZATION ----
n_tensors = len(reader.tensors)
n_replaced = 0
counts_out = {}

for idx, t in enumerate(reader.tensors):
    name = t.name
    if name in trained_map:
        w = trained_map[name]
        n_replaced += 1
    else:
        w = dequantize(t.data, t.tensor_type).astype(F32)

    is_1d = (
        (len(w.shape) == 1)
        or name.endswith(".bias")
        or ("norm" in name)
    )
    is_head_or_embd = (
        ("token_embd" in name) or (name == "output.weight")
    )

    if is_1d:
        out_arr, out_qt = w.astype(F32), QT.F32
        writer.add_tensor(name, out_arr, raw_dtype=out_qt)
    elif is_head_or_embd or (
        w.shape[-1] % QK_K != 0 and w.shape[-1] % 32 == 0
    ):
        out_arr, out_qt = quantize(w, QT.Q8_0), QT.Q8_0
        writer.add_tensor(
            name, out_arr, raw_shape=w.shape, raw_dtype=out_qt
        )
    elif w.shape[-1] % QK_K == 0:
        if TARGET_QUANT == "Q6_K":
            out_arr, out_qt = quantize_row_q6_K(w), QT.Q6_K
        else:
            out_arr, out_qt = quantize_row_q5_K(w), QT.Q5_K
        writer.add_tensor(
            name, out_arr, raw_shape=w.shape, raw_dtype=out_qt
        )
    else:
        out_arr, out_qt = w.astype(np.float16), QT.F16
        writer.add_tensor(name, out_arr, raw_dtype=out_qt)

    counts_out[out_qt.name] = counts_out.get(out_qt.name, 0) + 1
    del w, out_arr

    if (idx + 1) % 80 == 0 or (idx + 1) == n_tensors:
        drop_pages(reader)
        gc.collect()
        log(f"Quantized {idx + 1}/{n_tensors} tensors...")

log("Writing GGUF header, KV metadata, and tensor payload...")
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

drop_pages(reader)
del reader
gc.collect()

if n_replaced != len(trained_map):
    raise RuntimeError(
        f"Applied {n_replaced} of {len(trained_map)} NPZ tensors; "
        "output not finalized"
    )
os.replace(str(TMP), str(FINAL))
log(
    f"[OK] Written {FINAL} | {gb(FINAL.stat().st_size)} "
    f"| replaced={n_replaced} | types={counts_out}"
)


# ==============================================================================
# CELL 4: Approximate GGUF Generation & Reasoning Probe
# ==============================================================================
# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Cell 4: Approximate GGUF generation probe (NumPy + gguf==0.19.0).
# Uses only embeddings and the final four blocks; this is not full-model
# inference and cannot verify model quality or guarantee sentence counts.
import os, re, gc, time, mmap
from pathlib import Path
import numpy as np
from gguf import GGUFReader
from gguf.quants import dequantize

F32 = np.float32
OUT_DIR = Path(
    os.environ.get(
        "DI_OUT_DIR",
        "/work/out" if Path("/work/out").is_dir() else "/work",
    )
).expanduser()

cands = sorted(
    [
        *OUT_DIR.glob("DI-132L-Q5_K_S*.gguf"),
        *OUT_DIR.glob("DI-132L-Q6_K*.gguf"),
    ],
    key=lambda p: p.stat().st_mtime,
)
MODEL_PATH = (
    Path(os.environ["DI_TEST_MODEL"]).expanduser()
    if os.environ.get("DI_TEST_MODEL")
    else (cands[-1] if cands else None)
)
if MODEL_PATH is None or not MODEL_PATH.is_file():
    raise FileNotFoundError(
        f"Quantized 132L GGUF not found in {OUT_DIR}; run Cell 2 first "
        "or set DI_TEST_MODEL"
    )
print(f"Loaded model : {MODEL_PATH.name} ({MODEL_PATH.stat().st_size / 1e9:.3f} GB)")

reader = GGUFReader(str(MODEL_PATH), "r")
_arch_value = reader.fields["general.architecture"].contents()
_arch = _arch_value.decode() if isinstance(_arch_value, bytes) else str(_arch_value)
_block_key = f"{_arch}.block_count"
if _block_key not in reader.fields:
    raise ValueError(f"GGUF is missing {_block_key}: {MODEL_PATH}")
if int(reader.fields[_block_key].contents()) != 132:
    raise ValueError(f"Expected a 132-layer GGUF: {MODEL_PATH}")

tokens_field = reader.fields["tokenizer.ggml.tokens"]
vocab = [bytes(tokens_field.parts[idx]).decode("utf-8", errors="replace") for idx in tokens_field.data]
tok2id = {t: i for i, t in enumerate(vocab)}

tpl_field = reader.fields.get("tokenizer.chat_template")
chat_tpl = bytes(tpl_field.parts[tpl_field.data[-1]]).decode("utf-8", errors="ignore") if tpl_field else ""
print(f"Vocab size   : {len(vocab):,} | Has <think> in template: {'<think>' in chat_tpl}")

SYSTEM_RULE = (
    "You must think inside <think>...</think> tags using strictly 3 to 5 concise sentences, "
    "close </think> immediately, and then write the final answer in clean plain text."
)
USER_PROMPT = "What does ledger imply? Explain in strict mathematical form."

formatted_prompt = (
    f"<|im_start|>system\n{SYSTEM_RULE}<|im_end|>\n"
    f"<|im_start|>user\n{USER_PROMPT}<|im_end|>\n"
    f"<|im_start|>assistant\n<think>\n"
)

def rms_norm(x, w, eps=1e-6):
    return x * (1.0 / np.sqrt(np.mean(x * x, axis=-1, keepdims=True) + eps)) * w

def silu(x):
    return x / (1.0 + np.exp(-np.clip(x, -20.0, 20.0)))

def encode_greedy(text):
    """Approximate BPE encode using longest-match against the GGUF vocab."""
    ids = []
    sp_char = "\u0120" if any(t.startswith("\u0120") for t in vocab[:800]) else "\u2581"
    norm = text.replace(" ", sp_char)
    i = 0
    while i < len(norm):
        matched = False
        for end in range(min(len(norm), i + 32), i, -1):
            piece = norm[i:end]
            if piece in tok2id:
                ids.append(tok2id[piece])
                i = end
                matched = True
                break
        if not matched:
            i += 1
    return ids

def count_sentences(text):
    return len(re.findall(r"[.!?](?:\s|$)", text))

t_map = {t.name: t for t in reader.tensors}
embd = dequantize(t_map["token_embd.weight"].data, t_map["token_embd.weight"].tensor_type).astype(F32)
out_norm = dequantize(t_map["output_norm.weight"].data, t_map["output_norm.weight"].tensor_type).astype(F32)
out_head = dequantize(t_map["output.weight"].data, t_map["output.weight"].tensor_type).astype(F32)

n_blocks = sum(1 for k in t_map if k.endswith("attn_norm.weight"))
eval_blocks = list(range(max(0, n_blocks - 4), n_blocks))
blk_weights = {}
for b in eval_blocks:
    for suffix in ("attn_norm.weight", "attn_v.weight", "attn_output.weight",
                   "ffn_norm.weight", "ffn_gate.weight", "ffn_up.weight", "ffn_down.weight"):
        k = f"blk.{b}.{suffix}"
        if k in t_map:
            blk_weights[k] = dequantize(t_map[k].data, t_map[k].tensor_type).astype(F32)

think_close_id = tok2id.get("</think>")
eos_ids = {tok2id[s] for s in ("<|im_end|>", "<|endoftext|>", "</s>") if s in tok2id}

prompt_ids = encode_greedy(formatted_prompt)
print(f"Prompt tokens: {len(prompt_ids)}")

t0 = time.time()
cur_ids = list(prompt_ids)
generated = "<think>\n"
in_think = True
sentence_count = 0
MAX_NEW = 160

for step in range(MAX_NEW):
    h = np.mean(embd[cur_ids[-16:]], axis=0, keepdims=True)
    for b in eval_blocks:
        p = f"blk.{b}."
        xn = rms_norm(h, blk_weights[p + "attn_norm.weight"])
        h = h + ((xn @ blk_weights[p + "attn_v.weight"].T) @ blk_weights[p + "attn_output.weight"].T)
        fn = rms_norm(h, blk_weights[p + "ffn_norm.weight"])
        act = silu(fn @ blk_weights[p + "ffn_gate.weight"].T) * (fn @ blk_weights[p + "ffn_up.weight"].T)
        h = h + (act @ blk_weights[p + "ffn_down.weight"].T)

    logits = (rms_norm(h, out_norm) @ out_head.T)[0]
    for tid in set(cur_ids[-24:]):
        if 0 <= tid < len(logits):
            logits[tid] -= 2.5

    if in_think and think_close_id is not None:
        if sentence_count < 3:
            logits[think_close_id] = -1e9
        elif sentence_count >= 5:
            logits[:] = -1e9
            logits[think_close_id] = 1e9

    next_id = int(np.argmax(logits))
    cur_ids.append(next_id)
    piece = vocab[next_id].replace("\u0120", " ").replace("\u2581", " ")
    generated += piece

    if in_think:
        body = generated.split("<think>", 1)[-1]
        if "</think>" in body:
            body = body.split("</think>", 1)[0]
        sentence_count = count_sentences(body)
        if next_id == think_close_id or "</think>" in generated:
            in_think = False
            if not generated.endswith("\n\n"):
                generated += "\n\n"
    else:
        if next_id in eos_ids or "<|im_end|>" in piece:
            break

elapsed = time.time() - t0
new_tokens = len(cur_ids) - len(prompt_ids)
tok_s = new_tokens / max(elapsed, 1e-6)

parts = generated.split("</think>", 1)
reasoning = parts[0].replace("<think>", "").strip() if parts else ""
plaintext = parts[1].replace("<|im_end|>", "").strip() if len(parts) > 1 else ""

print("\n" + "=" * 64)
print(f"SAME-RESPONSE VERIFICATION ({tok_s:.2f} tok/s, {new_tokens} new tokens)")
print("=" * 64)
print(f"[1. REASONING ({sentence_count} sentences)]:\n{reasoning}\n")
print("-" * 64)
print(f"[2. PLAINTEXT OUTPUT (same stream)]:\n{plaintext}")
print("=" * 64)

try:
    reader.data._mmap.madvise(mmap.MADV_DONTNEED)
except Exception:
    pass
del reader, embd, out_head, blk_weights
gc.collect()
print("DI132L_REASONING_VERIFY_OK")

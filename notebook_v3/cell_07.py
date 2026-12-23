# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import os, sys, gc, time, mmap, shutil, subprocess, importlib.metadata
from datetime import datetime
from pathlib import Path
import numpy as np

# ==========================================
# THE FIX: OVERRIDE THE TEACHER PATH
# ==========================================
os.environ["DI_INK_SRC"] = "/work/out/ink2-uad-F16.gguf"  # <--- UPDATE PATH IF NEEDED

def log(msg): print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)

def _ver(d):
    try: return importlib.metadata.version(d)
    except importlib.metadata.PackageNotFoundError: return None

if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(f"gguf {_ver('gguf')} already imported - restart the kernel, then rerun this cell")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)

from gguf import GGUFReader, GGMLQuantizationType as QT
from gguf.quants import dequantize

PER_EXPERT = 8
TOPK = 64
N_TRAIN = 2
TRAIN_SECONDS = int(os.environ.get("DI_TRAIN_SECONDS", "3600"))
BATCH, LR = 64, 1e-5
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
_tea = _find(["ink2-uad-*.gguf", "Qwen3-4B-*.gguf"])

log("DeepInfer-132L candidates:")
for p in sorted(_stu, key=lambda q: -q.stat().st_size):
    c, nb = _types(p); log(f"  {p} | {p.stat().st_size / 1e9:.3f} GB | blocks {nb} | types {c}")

log("Inkling 2 candidates:")
for p in _tea:
    c, nb = _types(p); log(f"  {p} | {p.stat().st_size / 1e9:.3f} GB | blocks {nb} | types {c}")

_configured_student = Path(os.environ["DI_SRC"]).expanduser() if os.environ.get("DI_SRC") else OUT_DIR / "DeepInfer-132L.gguf"
STU = _configured_student if _configured_student.is_file() or os.environ.get("DI_SRC") else (max(_stu, key=lambda q: q.stat().st_size) if _stu else _configured_student)

if os.environ.get("DI_INK_SRC"):
    TEA = Path(os.environ["DI_INK_SRC"])
else:
    _unc = sorted([p for p in _tea if "uncensored" in p.name.lower()], key=lambda q: -q.stat().st_size)
    if _unc:
        TEA = _unc[0]
    else:
        raise SystemExit("Inkling-2-Mini-Uncensored*.gguf not found - set DI_INK_SRC")

if STU.is_file():
    _c, _nb = _types(STU)
    # THE FIX: We removed the strict "all-float" check here. 
    # The StudentLoader below will dequantize on the fly.
    if _nb != 132: raise SystemExit(f"student {STU.name} has {_nb} blocks, not 132 - nothing written")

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

# THE FIX: A loader that dequantizes on-the-fly for the student
def f32(T, nm, rows=None):
    t = T[nm]
    if t.tensor_type not in (QT.F16, QT.F32):
        # Dequantize Q4_K/Q6_K to F32 seamlessly
        data = t.data if rows is None else t.data[rows]
        return dequantize(np.ascontiguousarray(data), t.tensor_type).astype(F32)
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
# THE FIX: Removed the TypeError check for block types, since we are dequantizing them in memory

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

# ---- 5. write: trained tensors only (no F16 model file) ----
_tr = {}
for g, d in P.items():
    for s_, w in d.items():
        nm = s_ if g == "out" else f"blk.{g}.{s_}"
        t = ST[nm]
        # Shape check matches the GGUF dequantized format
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

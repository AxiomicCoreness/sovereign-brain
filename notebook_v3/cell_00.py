# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Copyright (c) 2026 Clarke Yoursa Tee
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org/10.5281/zenodo.23378305)
# DeepInfer model design is by Clarke Yoursa Tee
# Cell Q8think v3d (cell_q8think_qwen3_v3d) = v3c with ONLY inserted comment lines in KaTeX notation next to the code they describe,
#   plus an appended KATEX_MACROS dict and a read-only self-check print at the very end. Every v3c line (so every v3b / v3 line) is kept
#   in order; the computation is exactly v3c's. Software stack this mirrors: Deepnote CPU Basic (2 vCPU / 5 GB), Python 3.10 (checked
#   with a real 3.10 py_compile), numpy, gguf-py 0.19.0, no llama / torch. Files stay in the same layout: /work/out for inputs/outputs,
#   <out>/sovereign-status/ for the liveness sidecar. Macros used below (defined in KATEX_MACROS at the end):
#   $\RMS(x)=\sqrt{\tfrac1D\sum_i x_i^2+\varepsilon}$, $\softmax(z)_j=e^{z_j}/\sum_k e^{z_k}$, $\LSE(z)=\log\sum_k e^{z_k}$,
#   $\silu(g)=g\,\sigma(g)$, $\sigma(g)=1/(1+e^{-g})$, $\round(v)=\operatorname{sign}(v)\lfloor |v|+\tfrac12\rfloor$ (half away from 0).
# Cell Q8think v3b (cell_q8think_qwen3_v3b) = v3 + a MEMORY CEILING ("kite ceiling"). Every v3 line below is kept as it was; v3b only
#   INSERTS lines marked "v3b:" (new definitions after a v3 one override it by name; v3 sections 15-16 are kept verbatim inside an
#   inert string literal and replaced by streaming versions). Why: the v3 run on Deepnote CPU Basic (2 vCPU / 5 GB) "exceeded memory
#   capacity" with no ceiling. What v3b adds (all env-tunable, defaults below are the real run):
#   * DI_MEM_CEIL_MB (default 3800): RSS (psutil, else /proc/self/status VmRSS) and cgroup working set (memory.current - inactive_file,
#     v2 or v1, when readable; effective ceiling = min(DI_MEM_CEIL_MB, 80% of memory.max)) are checked at every safe point.
#     > 85% of the ceiling: halve the micro-batch / row chunk / frozen sequence chunk, gc.collect(), drop the GGUF page cache, log.
#     > 95%: also write a checkpoint .npz (DI-132L-Q8think3-ckpt*.npz, v3 naming) and go straight to the smallest sizes.
#     MemoryError: gc, checkpoint, downshift, retry the unit of work (micro-batch / frozen chunk / tensor write) - never silent.
#     The effective batch is unchanged by a downshift (micro-batches accumulate the gradient with the full-batch normaliser).
#   * Frozen pass streams block by block (one dequantized block alive) through two disk-backed .npy ping-pong memmaps with a progress
#     file, so a killed kernel resumes at the next block; the final hidden cache keeps v3's file name + fingerprint (v3 caches are reused).
#   * Head/loss in row chunks of 256 (DI_ROW_CHUNK) with float32; the lean path never builds a (rows x 151936) matrix (online logsumexp,
#     two passes over 16384-wide vocab chunks); the fast path is only used while memory is comfortable.
#   * GGUF writer: pread -> write, fsync + posix_fadvise(DONTNEED) on source and .tmp every 256 MB (v3 kept the whole 4.3 GB source mmapped
#     and page-cached); verify compares passthrough samples in chunks. RSS peak is logged per phase (VmHWM).
#   * Resume: DI-132L-Q8think3-ckpt*.npz in the out dir (v3 naming, mem level stored in its meta) and a matching hidden cache.
#   Kept from v3: TRAIN_SECONDS 18000, 30-min + KeyboardInterrupt + error checkpoints, <|im_end|> x8, Deepinfer-qwen3-132L-Q8_0-v2.gguf
#   (next free name), DI_THREADS=2, no llama install. Extra env: DI_MEM_CEIL_MB, DI_MEM_CGROUP (0 = ignore cgroup), DI_ROW_CHUNK,
#   DI_FROZEN_SEQS (sequences per frozen forward chunk, 24), DI_MEM_AS_MB (opt-in RLIMIT_AS, 0 = off).
# Cell Q8think v3c (cell_q8think_qwen3_v3c) = v3b + the <|im_end|> ROOT-CAUSE FIX + interrupt-safe checkpoints. Insert-only on v3b (every
#   v3b line, and so every v3 line, is kept); v3c lines are marked "v3c:". Diagnosis on the real v8 source (box, v3b code paths):
#   * all 104 sequences end in <|im_end|> (none truncated: sequences > DI_MAX_LEN are dropped, never cut) and the stop row has weight 8;
#   * the metric is right (p(<|im_end|>) at the stop ~4e-8, rank ~105000 of 151936; the model puts p ~0.42 on <|endoftext|> 151643 there);
#   * root cause: output.weight row 151645 is an UNTRAINED placeholder (norm 0.790, the same vector family as <|im_start|> and the unused
#     ids 151650..151935), so the trained blocks can never raise its logit (-2.9 vs +13.4 for <|endoftext|>) at LR 1e-5.
#   Fix: head rows <|im_end|> (151645) and <|endoftext|> (151643) of output.weight become trainable F32 rows (DI_HEAD_ROWS, default
#   "151645,151643"; LR x DI_HEAD_ROW_LR_MULT=10 via a scaled parameter). When the <|im_end|> row is a placeholder it starts from the
#   <|endoftext|> row (DI_IMEND_INIT=endoftext; "keep" = no init). Only those rows are written back into output.weight (Q8_0 row bytes
#   re-quantized in place, every other row byte-identical); the rows are also in the trained npz / checkpoints (head_row.<id>).
#   Checkpoints: SIGINT is held off while a checkpoint is written, the path is chosen before, 3 tries; a second Ctrl-C cannot lose it.
#   Hidden cache: the data and fingerprint are unchanged, so DI-132L-Q8think3-h-c58906bb2357.npy from the v3 run is reused as-is.
# Cell Q8think v3 (cell_q8think_qwen3_v3) - DeepInfer-132L: chain to the npz stack + <|im_end|> stop fine-tune -> Q8_0 landing.
# Built on cell_q8think_qwen3_v2 (same frozen-pass / top-block training / Q8_0 writer); changes are marked "v3:" below.
# Why v3: the box eval of Deepinfer-qwen3-132L-Q8_0.gguf (sha256 ac5d0791...259d978b) closed </think> ([522, 26865, 29])
#   and answered (42, 19) but never emitted <|im_end|> (151645): it looped (' $', 'Bingo!', repeated think cycles).
# Target layout (every sequence; prompt gets no loss):
#   open form  : <|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n{reasoning}</think>\n\n{answer}<|im_end|>
#   (the Qwen3 generation prompt already ends in "<think>\n"; v3 ALSO trains a variant whose prompt ends in "assistant\n"
#    and whose targets start with "<think>\n", so the opening tag is learned when a frontend does not prefill it)
# Loss weights (v3): <|im_end|> x8 (IM_W; this is the first post-answer position), "</think>\n\n" x2, opening "<think>\n" x2.
# 1. CHAIN (v3): start weights = the npz stack, base first then overlay, newest by mtime, sha256 of every loaded npz logged,
#    stored in every checkpoint's meta and in a .chain.json next to the GGUF:
#      base    DI-132L-ink2unc-trained*.npz   (blk.130/131 + output_norm, exact F32; DI_TRAINED overrides)
#      overlay DI-132L-Q8think-trained*.npz   (v2 Q8think trained tensors, /work/out) and, if newer, DI-132L-Q8think-ckpt*.npz
#    Overlay wins per tensor name. DI_CHAIN="a.npz:b.npz" sets the stack explicitly (first = base). Tensors of blocks that are
#    frozen in this run (index < NL-N_TRAIN) from the stack are applied in the frozen pass too. A rerun of THIS cell resumes
#    from its own newest checkpoint DI-132L-Q8think3-ckpt*.npz (the v2 checkpoints are only chain input, never overwritten).
# 2. Source GGUF stays /work/out/DI-132L-Q5_K_S-iPhone-verified-v8.gguf (read-only; DI_SRC). Frozen blocks 0..NL-N_TRAIN-1 come
#    from it; the stack supplies the trained top blocks. Output = next free Deepinfer-qwen3-132L-Q8_0-vN.gguf (-v2 when only
#    the first file exists), never overwritten, .tmp then os.replace; touched 2-D -> Q8_0, touched 1-D -> F32, rest passthrough.
# 3. Held-out (v3): every 8th example PLUS three fixed prompts that are never trained on - "What is 6*7?", "What is 9+10?",
#    "Hi, who are you?" - each in both prompt forms. Any training/jsonl example whose question matches them is dropped.
# 4. Metrics (teacher-forced on held-out, one pass): loss | top-1 tok | '</' at close | </think> tokens |
#    'im_end at stop' = greedy argmax at the first post-answer position is <|im_end|> (so a greedy decode that has produced the
#    answer emits <|im_end|> as its very next token, i.e. within N>=1 tokens) | early_end = argmax==<|im_end|> inside
#    reasoning/answer text (premature stop, should be 0) | '<think>' open acc | p(<|im_end|>) at stop.
#    Combined score Q = mean('</' at close, </think> tokens, im_end at stop, 1-early_end, open acc); best checkpoint = highest
#    (Q, -loss); early stop after DI_PATIENCE evals without improvement of that pair; the best weights are restored.
#    Not measured here: free-running decode through all 132 layers (needs the full model) - re-run the box tandem test
#    ("What is 6*7?", "What is 9+10?", "Hi, who are you?") on the new GGUF; it must stop on its own.
# 5. Time: TRAIN_SECONDS = 18000 (5 h, DI_TRAIN_SECONDS to override; never set it to 1 h for a real run), shared across
#    resumes; checkpoint every 30 min (DI_CKPT_SECONDS), at the end, on KeyboardInterrupt and on error.
# Memory-safe defaults from v2 for Deepnote CPU Basic (2 vCPU / 5 GB): DI_THREADS=2, DI_N_TRAIN=2 (blk.130-131 + output_norm).
# Expected Deepnote runtime: frozen pass ~12-20 min (hidden cache re-made: data changed), 5 h training, ~15 min write+verify
#   = about 5.5 h unattended; peak RSS about 2-2.5 GB at N_TRAIN=2. No llama / llama-cpp-python is installed or used.
# Overrides: DI_SRC, DI_OUT_DIR, DI_TRAINED, DI_CHAIN, DI_TRAIN_SECONDS, DI_CKPT_SECONDS, DI_N_TRAIN, DI_LR, DI_BATCH_SEQ,
#            DI_MAX_LEN, DI_MAX_EXTRA, DI_EVAL_EVERY, DI_PATIENCE, DI_DATA_ROOTS, DI_THREADS, DI_IM_END_W. Nothing is deleted or overwritten.
import os, sys, gc, io, re, json, time, mmap, hashlib, shutil, resource, subprocess, importlib.metadata
# v2 memory fix kept: Deepnote CPU Basic = 2 vCPU / 5 GB RAM; N_TRAIN=4 stalled the kernel, so default 2 threads, N_TRAIN=2.
os.environ.setdefault("DI_THREADS", str(min(2, os.cpu_count() or 2)))
os.environ.setdefault("DI_N_TRAIN", "2")
N_THREADS = int(os.environ.get("DI_THREADS", "4"))                 # Deepnote machine: 4 CPUs
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_v] = str(N_THREADS)                                 # effective if numpy is not yet imported in this kernel
from datetime import datetime
from pathlib import Path
from collections import Counter

T_START = time.time()
def log(msg): print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)
def _ver(d):
    try: return importlib.metadata.version(d)
    except importlib.metadata.PackageNotFoundError: return None
if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(f"gguf {_ver('gguf')} already imported - restart the kernel, then rerun this cell")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)
    importlib.invalidate_caches()
import numpy as np
from gguf import GGUFReader, GGUFWriter, GGUFValueType as VT, GGMLQuantizationType as QT
from gguf.gguf_writer import GGUFValue, WriterState
from gguf.quants import dequantize
F32 = np.float32
try:  # numpy may already be loaded by an earlier cell: cap the live BLAS pool too
    from threadpoolctl import threadpool_limits
    threadpool_limits(N_THREADS)
except Exception:
    pass

# ---- 0. CONFIG (env overrides; the defaults are the real run) ----
TRAIN_SECONDS = int(os.environ.get("DI_TRAIN_SECONDS", "18000"))   # 5 h of training, shared across resumes
CKPT_SECONDS = int(os.environ.get("DI_CKPT_SECONDS", "1800"))      # checkpoint every 30 min
N_TRAIN = int(os.environ.get("DI_N_TRAIN", "4"))                   # trained top blocks (128..131)
EXPECT_BLOCKS = int(os.environ.get("DI_EXPECT_BLOCKS", "132"))
BATCH_SEQ = int(os.environ.get("DI_BATCH_SEQ", "8"))
LR = float(os.environ.get("DI_LR", "1e-5"))
CLIP = 1.0
MAX_LEN = int(os.environ.get("DI_MAX_LEN", "80"))
MAX_EXTRA = int(os.environ.get("DI_MAX_EXTRA", "80"))     # 4 CPUs: keeps the frozen pass short
CLOSE_W = 2.0
IM_W = float(os.environ.get("DI_IM_END_W", "8"))              # v3: <|im_end|> weight (first post-answer position)
OPEN_W = 2.0                                                      # v3: opening "<think>\n" tokens
EVAL_EVERY = int(os.environ.get("DI_EVAL_EVERY", "50"))
PATIENCE = int(os.environ.get("DI_PATIENCE", "6"))
DATA_ROOTS = [p for p in os.environ.get("DI_DATA_ROOTS", "/work:/datasets").split(":") if p]
SRC_NAME = "DI-132L-Q5_K_S-iPhone-verified-v8.gguf"
# v3: own checkpoint / trained / hidden-cache names (v2 files are chain INPUT only); GGUF: next free of the v1 name -> -v2
OUT_BASE, TRN_BASE, CKPT_BASE, HC_BASE = "Deepinfer-qwen3-132L-Q8_0", "DI-132L-Q8think3-trained", "DI-132L-Q8think3-ckpt", "DI-132L-Q8think3-h"
V2_TRN_PAT, V2_CKPT_PAT, BASE_PAT = "DI-132L-Q8think-trained*.npz", "DI-132L-Q8think-ckpt*.npz", "DI-132L-ink2unc-trained*.npz"
ALIGN = 32
QWEN3_TMPL = "{%- for message in messages %}{%- if message['role'] == 'assistant' %}{%- set content = message['content'] %}{%- if '</think>' in content %}{%- set content = content.split('</think>')[-1].lstrip('\\n') %}{%- endif %}{{- '<|im_start|>assistant\\n' + content + '<|im_end|>\\n' }}{%- else %}{{- '<|im_start|>' + message['role'] + '\\n' + message['content'] + '<|im_end|>\\n' }}{%- endif %}{%- endfor %}{%- if add_generation_prompt %}{{- '<|im_start|>assistant\\n<think>\\n' }}{%- endif %}"
TRAIN_PARTS = ("attn_norm.weight", "attn_v.weight", "attn_v.bias", "attn_output.weight", "attn_output.bias",
               "ffn_norm.weight", "ffn_gate.weight", "ffn_up.weight", "ffn_down.weight")
FROZEN_PARTS = ("attn_q.weight", "attn_q.bias", "attn_k.weight", "attn_k.bias")
if TRAIN_SECONDS < 0 or N_TRAIN < 1: raise SystemExit("DI_TRAIN_SECONDS must be >= 0 and DI_N_TRAIN >= 1")
if IM_W <= 0: raise SystemExit("DI_IM_END_W must be > 0")

# ---- 1. HELPERS ----
def gb(n): return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"
def peak_rss_mb(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
def rss_now_mb():
    try:
        with open("/proc/self/statm") as f_: return int(f_.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1048576.0
    except Exception: return peak_rss_mb()
def drop_pages(rd):
    try: rd.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception: pass
def pad(n, a=ALIGN): return (n + a - 1) // a * a
def next_free(d, base, ext):
    p, n = d / f"{base}{ext}", 2
    while p.exists() or p.with_name(p.name + ".tmp").exists():
        p = d / f"{base}-v{n}{ext}"; n += 1
    return p
def fsync_safe(fo):
    fo.flush()
    try: os.fsync(fo.fileno())
    except OSError as e: log(f"fsync skipped ({e}) - data is flushed, continuing")
def save_npz(path, arrays):
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "xb") as fo:
        np.savez(fo, **arrays); fsync_safe(fo)
    with np.load(tmp) as chk:
        if sorted(chk.files) != sorted(arrays): raise RuntimeError(f"npz verify failed - {tmp.name} kept")
    os.replace(tmp, path)
    return path
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f_:
        while (b_ := f_.read(1 << 24)): h.update(b_)
    return h.hexdigest()
def _find(pats):
    seen, out = set(), []
    for root in DATA_ROOTS:
        if not os.path.isdir(root): continue
        for pat in pats:
            for p in Path(root).rglob(pat):
                rp = p.resolve()
                if rp in seen or not p.is_file() or p.name.endswith(".tmp"): continue
                seen.add(rp); out.append(p)
    return out

# ---- v3b: MEMORY CEILING ("kite ceiling") ----
import threading
try:
    import psutil as _psutil
except Exception:
    _psutil = None
CEIL_MB = float(os.environ.get("DI_MEM_CEIL_MB", "3800"))          # v3b: ~1.3 GB headroom under the 5 GB of CPU Basic (kernel, Jupyter, page cache)
if CEIL_MB < 300: raise SystemExit("DI_MEM_CEIL_MB must be >= 300 (the real run uses 3800)")
# v3d: memory ceiling. $C=\min(\texttt{DI\_MEM\_CEIL\_MB},\;0.8\,M_{\max})$ (3800 MB by default; $M_{\max}$ = cgroup memory.max if readable).
#   Pressure $f=\max\!\big(\mathrm{RSS}/C,\;W/(0.9\,M_{\max})\big)$ with cgroup working set $W=\texttt{memory.current}-\texttt{inactive\_file}$
#   (the second term only when $M_{\max}$ is readable). $f\ge0.85$: level $\ell\to\min(\ell+1,4)$; $f\ge0.95$: checkpoint, $\ell\to4$;
#   $f<0.70$ for 200 consecutive checks (and no MemoryError so far): $\ell\to\ell-1$.
#   Sizes at level $\ell$: micro-batch $\max(1,\lfloor B/2^\ell\rfloor)$, head rows $\max(16,\lfloor256/2^\ell\rfloor)$,
#   frozen sequences $\max(1,\lfloor24/2^\ell\rfloor)$; the lean (chunked logsumexp) head is used for $\ell\ge1$.
MEM_WARN, MEM_HARD, MEM_MAXLV = 0.85, 0.95, 4
RC0 = max(16, int(os.environ.get("DI_ROW_CHUNK", "256")))          # v3b: head/loss rows per chunk
FSC0 = max(1, int(os.environ.get("DI_FROZEN_SEQS", "24")))         # v3b: sequences per frozen-forward chunk
VC0 = 16384                                                         # v3b: vocab columns per head matmul
FAST_Z_MB = 180.0                                                   # v3b: the full (rows x vocab) fast head is only used up to this size
USE_CG = os.environ.get("DI_MEM_CGROUP", "1") != "0"
if os.environ.get("DI_MEM_AS_MB", "0") not in ("", "0"):            # v3b: opt-in hard address-space cap -> MemoryError instead of an OOM kill
    _as = int(float(os.environ["DI_MEM_AS_MB"]) * 1048576); resource.setrlimit(resource.RLIMIT_AS, (_as, resource.getrlimit(resource.RLIMIT_AS)[1]))
def _slurp(p):
    try:
        with open(p) as f_: return f_.read()
    except Exception: return None
def _cg_dirs():
    out = []
    try:
        for ln in (_slurp("/proc/self/cgroup") or "").splitlines():
            parts = ln.split(":", 2)
            if len(parts) == 3 and parts[1] in ("", "memory"):
                rel = parts[2].strip("/")
                for base in ("/sys/fs/cgroup", "/sys/fs/cgroup/memory"):
                    d = os.path.join(base, rel)
                    while True:
                        if d not in out and os.path.isdir(d): out.append(d)
                        if len(d) <= len(base): break
                        d = os.path.dirname(d)
    except Exception: pass
    for d in ("/sys/fs/cgroup", "/sys/fs/cgroup/memory"):
        if d not in out and os.path.isdir(d): out.append(d)
    return out
def _cg_find():
    """-> (dir, kind) of the first cgroup dir with a readable usage file: 'v2' memory.current or 'v1' memory.usage_in_bytes"""
    for d in _cg_dirs():
        if _slurp(os.path.join(d, "memory.current")) is not None: return d, "v2"
        if _slurp(os.path.join(d, "memory.usage_in_bytes")) is not None: return d, "v1"
    return None, None
def _cg_read(d, kind):
    """-> (working_set_mb, limit_mb or None); working set = usage - inactive file cache (what kubelet/containers evict last)"""
    try:
        if kind == "v2": cur, lim, key = _slurp(os.path.join(d, "memory.current")), _slurp(os.path.join(d, "memory.max")), "inactive_file"
        else: cur, lim, key = _slurp(os.path.join(d, "memory.usage_in_bytes")), _slurp(os.path.join(d, "memory.limit_in_bytes")), "total_inactive_file"
        inact = 0
        for ln in (_slurp(os.path.join(d, "memory.stat")) or "").splitlines():
            k_, _, v_ = ln.partition(" ")
            if k_ == key or (kind == "v1" and k_ == "inactive_file" and not inact): inact = int(v_)
        lim_mb = None
        if lim and lim.strip().isdigit() and int(lim) < (1 << 50): lim_mb = int(lim) / 1048576.0
        return max(0.0, (int(cur) - inact) / 1048576.0), lim_mb
    except Exception: return None, None
def proc_mem():
    """-> (rss_mb, hwm_mb, vmsize_mb) of this process"""
    rss = hwm = vsz = None
    try:
        for ln in (_slurp("/proc/self/status") or "").splitlines():
            if ln.startswith("VmRSS:"): rss = int(ln.split()[1]) / 1024.0
            elif ln.startswith("VmHWM:"): hwm = int(ln.split()[1]) / 1024.0
            elif ln.startswith("VmSize:"): vsz = int(ln.split()[1]) / 1024.0
    except Exception: pass
    if _psutil is not None:
        try: rss = _psutil.Process().memory_info().rss / 1048576.0
        except Exception: pass
    if rss is None: rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return rss, (hwm if hwm is not None else rss), (vsz or 0.0)
def drop_file_cache(*paths):
    """v3b: tell the kernel the clean page cache of these files can go (counts against the container's memory otherwise)"""
    for p_ in paths:
        try:
            fd_ = os.open(str(p_), os.O_RDONLY)
            try: os.posix_fadvise(fd_, 0, 0, os.POSIX_FADV_DONTNEED)
            finally: os.close(fd_)
        except Exception: pass
class _MemGuard:
    def __init__(s):
        s.level, s.phase_name, s.peaks, s.n_events, s.n_ck, s.last_ck = 0, "setup", {}, 0, 0, 0.0
        s.ckpt_hook, s.cg_dir, s.cg_kind, s.cg_limit = None, None, None, None
        s.samp_rss = s.samp_ws = 0.0
        s.ceil, s.cg_ceil, s.last_shift = CEIL_MB, None, 0.0       # ceil: this process' RSS; cg_ceil: whole-container working set (90% of memory.max)
        if USE_CG:
            s.cg_dir, s.cg_kind = _cg_find()
            if s.cg_dir:
                _, s.cg_limit = _cg_read(s.cg_dir, s.cg_kind)
                if s.cg_limit: s.cg_ceil = 0.90 * s.cg_limit; s.ceil = min(CEIL_MB, 0.80 * s.cg_limit)
        s.calm, s.n_recover = 0, 0
        s.t_phase = time.time(); s._hwm_reset = s.reset_hwm()
        s._stop = False; th = threading.Thread(target=s._loop, daemon=True); th.start()
    def reset_hwm(s):
        try:
            with open("/proc/self/clear_refs", "w") as f_: f_.write("5")
            return True
        except Exception: return False
    def sample(s):
        """-> (fraction of the ceiling in use, rss_mb, cgroup working set mb or None); the fraction is the larger of RSS/ceiling and
        (cgroup working set)/(90% of memory.max) - the second one only exists when the cgroup has a readable limit"""
        rss = proc_mem()[0]; ws = None; fr = rss / s.ceil
        if s.cg_dir:
            ws = _cg_read(s.cg_dir, s.cg_kind)[0]
            if ws is not None and s.cg_ceil: fr = max(fr, ws / s.cg_ceil)
        return fr, rss, ws
    def _loop(s):
        while not s._stop:
            try:
                _, rss, ws = s.sample(); s.samp_rss = max(s.samp_rss, rss); s.samp_ws = max(s.samp_ws, ws or 0.0)
            except Exception: pass
            time.sleep(0.5)
    def phase(s, name):
        rss, hwm, vsz = proc_mem()
        pk = hwm if s._hwm_reset else max(s.samp_rss, rss)
        s.peaks[s.phase_name] = {"rss_peak_mb": round(pk, 1), "ws_peak_mb": round(s.samp_ws, 1), "min": round((time.time() - s.t_phase) / 60, 1)}
        log(f"[mem] phase '{s.phase_name}' done: peak RSS {pk:.0f} MB{' (VmHWM)' if s._hwm_reset else ' (sampled)'}" +
            (f" | peak cgroup working set {s.samp_ws:.0f} MB" if s.cg_dir else "") + f" | ceiling {s.ceil:.0f} MB | level {s.level} | VmSize {vsz:.0f} MB | {s.peaks[s.phase_name]['min']} min -> '{name}'")
        s.phase_name, s.t_phase, s.samp_rss, s.samp_ws = name, time.time(), 0.0, 0.0
        s._hwm_reset = s.reset_hwm()
    # sizes for the current level (level 0 = full speed; each level halves)
    def micro(s): return max(1, BATCH_SEQ >> s.level)
    def rc(s): return max(16, RC0 >> s.level)
    def fseq(s): return max(1, FSC0 >> s.level)
    def lean(s): return s.level >= 1 or RC0 * NV * 4 / 1048576.0 > FAST_Z_MB
    def shift(s, why, to=None):
        old = s.level; s.level = min(MEM_MAXLV, old + 1) if to is None else min(MEM_MAXLV, max(old, to))
        quiet = s.level == old and time.time() - s.last_shift < 60      # already at the floor: do not spam the log / gc every micro-batch
        s.last_shift = time.time()
        if quiet: return
        s.n_events += 1; gc.collect()
        try: drop_pages(r)
        except Exception: pass
        drop_file_cache(SRC)
        log(f"[mem] {why} -> level {old} -> {s.level}: micro-batch {s.micro()} (of {BATCH_SEQ}), head rows {s.rc()}, frozen seqs {s.fseq()}, lean head {s.lean()}")
    def emergency_ckpt(s, tag, force=False):
        if s.ckpt_hook is None: return False
        if not force and (s.n_ck >= 6 or time.time() - s.last_ck < 600): return False
        try: s.ckpt_hook(tag)
        except BaseException as e_: log(f"[mem] emergency checkpoint failed: {e_!r}"); return False
        s.n_ck += 1; s.last_ck = time.time(); return True
    def check(s, where=""):
        fr, rss, ws = s.sample()
        if fr >= MEM_HARD:
            if s.level < MEM_MAXLV or time.time() - s.last_shift >= 60:
                log(f"[mem] {where}: {fr * 100:.0f}% of the ceiling (RSS {rss:.0f} of {s.ceil:.0f} MB" + (f", cgroup working set {ws:.0f} of {s.cg_ceil:.0f} MB" if ws is not None and s.cg_ceil else "") + ")")
            s.emergency_ckpt("mem95"); s.shift(">95% of ceiling", to=MEM_MAXLV)
        elif fr >= MEM_WARN and s.level < MEM_MAXLV:
            log(f"[mem] {where}: {fr * 100:.0f}% of the ceiling (RSS {rss:.0f} of {s.ceil:.0f} MB" + (f", cgroup working set {ws:.0f} of {s.cg_ceil:.0f} MB" if ws is not None and s.cg_ceil else "") + ")")
            s.shift(">85% of ceiling")
        if fr < 0.70 and s.level > 0 and s.n_recover < 20:        # sustained calm: give one level back (never oscillates at a steady 70-85%)
            s.calm += 1
            if s.calm >= 200:
                s.level -= 1; s.calm = 0; s.n_recover += 1
                log(f"[mem] calm at {fr * 100:.0f}% of the ceiling for 200 checks -> level {s.level}: micro-batch {s.micro()}, head rows {s.rc()}, lean head {s.lean()}")
        else: s.calm = 0
        return fr
    def on_memory_error(s, where, e):
        log(f"[mem] MemoryError in {where}: {e!r} | RSS {proc_mem()[0]:.0f} MB")
        gc.collect(); s.n_recover = 99                               # after a real MemoryError the level is never given back
        s.emergency_ckpt("memerr", force=s.n_ck < 12); s.shift("MemoryError")
MEM = _MemGuard()
log(f"[mem] ceiling {MEM.ceil:.0f} MB (DI_MEM_CEIL_MB {CEIL_MB:.0f}) | warn {MEM_WARN * 100:.0f}% / hard {MEM_HARD * 100:.0f}% | psutil {'yes' if _psutil else 'no (/proc VmRSS)'} | "
    f"cgroup {MEM.cg_kind or 'not readable / off'} {MEM.cg_dir or ''} limit {('%.0f MB' % MEM.cg_limit) if MEM.cg_limit else 'n/a (not used for the ceiling)'} | "
    f"VmHWM reset {'yes' if MEM._hwm_reset else 'no (sampling)'} | RSS now {proc_mem()[0]:.0f} MB")

# ---- v3c: liveness sidecar (repo-shell lesson from .container/mtls_reach.sh, aligned to qwen-code PR #18215 writeStatusFile) ----
#   File: <out dir>/sovereign-status/q8think3.<pid>.status (matches the .gitignore lines "*.status" / "sovereign-status/" of hello_world.py
#   3b1f979b and GitCode df477c30). JSON, mode 600, written atomically (tmp in the same dir + os.replace). Same fields as mtls_reach.sh:
#   id, status running|completed|failed|cancelled, command, cwd, startTime, updatedAt (= heartbeat), pid, endTime/exitCode when settled;
#   plus phase, step, elapsedTrainSec, rssMb, memLevel, lastCheckpoint. A 'running' file whose pid is dead = stale (mtls_reach.sh --status).
#   No env, paths of secrets or key material are ever written.
SIDECAR = {"path": None, "start": None, "settled": False, "last": 0.0, "last_ckpt": None}
def _iso_utc(): return datetime.now().astimezone().astimezone(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sidecar_write(status="running", exit_code=None, force=False):
    p_ = SIDECAR["path"]
    if p_ is None or (SIDECAR["settled"] and (not force or status == "running")): return
    if status == "running" and not force and time.time() - SIDECAR["last"] < 15: return
    SIDECAR["last"] = time.time()
    g_ = globals()
    body = {"id": f"q8think3.{os.getpid()}", "status": status, "command": "cell_q8think_qwen3_v3c", "cwd": os.getcwd(),
            "startTime": SIDECAR["start"], "updatedAt": _iso_utc(), "pid": os.getpid(),
            "phase": MEM.phase_name if "MEM" in g_ else None, "step": int(g_.get("step", 0) or 0),
            "elapsedTrainSec": round(float(g_.get("elapsed0", 0.0) or 0.0) + ((time.time() - g_["t0"]) if isinstance(g_.get("t0"), float) else 0.0), 1),
            "rssMb": round(rss_now_mb(), 1), "memLevel": MEM.level if "MEM" in g_ else None, "lastCheckpoint": SIDECAR["last_ckpt"]}
    if status != "running": body["endTime"] = body["updatedAt"]; body["exitCode"] = int(exit_code if exit_code is not None else 0)
    try:
        fd_, tmp_ = __import__("tempfile").mkstemp(prefix=".q8think3.", dir=str(p_.parent))
        with os.fdopen(fd_, "w") as fo_: fo_.write(json.dumps(body, indent=2, sort_keys=True) + "\n")
        os.chmod(tmp_, 0o600); os.replace(tmp_, p_)
    except BaseException as e_:
        try: os.unlink(tmp_)
        except Exception: pass
        if isinstance(e_, KeyboardInterrupt): raise
    if status != "running": SIDECAR["settled"] = True
_log_v3b = log
def log(msg):   # v3c: every log line is also a heartbeat (sidecar rewritten at most every 15 s)
    _log_v3b(msg)
    try: sidecar_write()
    except KeyboardInterrupt: raise
    except Exception: pass
# ---- 2. LOCATE source, trained npz, output names ----
SRC = Path(os.environ["DI_SRC"]) if os.environ.get("DI_SRC") else Path("/work/out") / SRC_NAME
if not SRC.is_file() and not os.environ.get("DI_SRC"):
    _c = _find([SRC_NAME])
    if _c: SRC = _c[0]
if not SRC.is_file(): raise SystemExit(f"{SRC} not found - nothing written (set DI_SRC)")
OUT_DIR = Path(os.environ.get("DI_OUT_DIR") or SRC.parent)
OUT_DIR.mkdir(parents=True, exist_ok=True)
def _newest(paths): return max(paths, key=lambda q: q.stat().st_mtime) if paths else None
def _glob_all(pat):   # v3: the data roots AND the output dir (v2 writes its npz next to the source GGUF)
    seen, out = set(), []
    for p in _find([pat]) + [q for q in OUT_DIR.glob(pat) if q.is_file() and not q.name.endswith(".tmp")]:
        rp = p.resolve()
        if rp not in seen: seen.add(rp); out.append(p)
    return out
def resolve_chain():
    """v3: ordered npz stack, base first then overlay (later wins). Returns [(role, Path)]."""
    if os.environ.get("DI_CHAIN"):
        ch = [Path(x) for x in os.environ["DI_CHAIN"].split(":") if x]
        for p in ch:
            if not p.is_file(): raise SystemExit(f"DI_CHAIN entry {p} not found - nothing written")
        return [("base" if k == 0 else "overlay", p) for k, p in enumerate(ch)]
    out = []
    if os.environ.get("DI_TRAINED"):
        b = Path(os.environ["DI_TRAINED"])
        if not b.is_file(): raise SystemExit(f"DI_TRAINED={b} not found - nothing written")
    else: b = _newest(_glob_all(BASE_PAT))
    if b is not None: out.append(("base", b))
    t, c = _newest(_glob_all(V2_TRN_PAT)), _newest(_glob_all(V2_CKPT_PAT))
    if t is not None: out.append(("overlay", t))
    if c is not None and (t is None or c.stat().st_mtime > t.stat().st_mtime): out.append(("overlay", c))
    return out
CHAIN_FILES = resolve_chain()
CHAIN = []   # [{"role", "name", "path", "sha256", "bytes", "applied"}] filled in section 8 / frozen overlay
for _role, _p in CHAIN_FILES:
    CHAIN.append({"role": _role, "name": _p.name, "path": str(_p), "sha256": sha256_file(_p), "bytes": _p.stat().st_size, "applied": 0})
TRAINED_SRC = CHAIN_FILES[0][1] if CHAIN_FILES else None
log(f"threads {N_THREADS} (OMP/OPENBLAS/MKL) | numpy {np.__version__} | gguf {_ver('gguf')}")
log(f"source {SRC} ({gb(SRC.stat().st_size)}) | out dir {OUT_DIR}")
for _c_ in CHAIN: log(f"chain {_c_['role']:7s} {_c_['name']} | {gb(_c_['bytes'])} | sha256 {_c_['sha256']}")
if not CHAIN: log("WARNING: no npz stack found - training starts from the dequantized source weights")
if TRAIN_SECONDS < 18000: log(f"WARNING: TRAIN_SECONDS={TRAIN_SECONDS} < 18000 (the 5 h default) - not a full run")
_free = shutil.disk_usage(OUT_DIR).free
_need = int(SRC.stat().st_size * 1.05) + 12 * 10 ** 9
log(f"[disk] free {gb(_free)} | needed ~{gb(_need)} (GGUF + checkpoints + margin)")
if _free < _need: raise OSError(f"free disk {gb(_free)} < {gb(_need)} - nothing written")
# ---- v3c: fail-fast preflight ("set -euo pipefail" equivalent): every check runs before the frozen pass; any failure stops here ----
_pf = []
def _pf_check(name, ok_, detail=""):
    _pf.append((name, bool(ok_))); log(f"preflight {'PASS' if ok_ else 'FAIL'} {name}{(' | ' + detail) if detail else ''}")
    if not ok_: sidecar_write("failed", 1, force=True); raise SystemExit(f"preflight failed: {name} {detail} - nothing written")
_sd = OUT_DIR / "sovereign-status"
try:
    _sd.mkdir(parents=True, exist_ok=True); _probe = _sd / f".probe.{os.getpid()}"; _probe.write_text("x"); os.replace(_probe, _sd / f".probe2.{os.getpid()}"); (_sd / f".probe2.{os.getpid()}").unlink(); _wr = True
except OSError as e_: _wr = False
_pf_check("out dir + sovereign-status/ writable (tmp + rename works)", _wr, str(_sd))
SIDECAR["path"], SIDECAR["start"] = _sd / f"q8think3.{os.getpid()}.status", _iso_utc(); sidecar_write(force=True)
_pf_check("source GGUF readable and not empty", SRC.is_file() and os.access(SRC, os.R_OK) and SRC.stat().st_size > 1 << 20, SRC.name)
_pf_check("source GGUF is not an output name (read-only rule)", not SRC.name.startswith(OUT_BASE))
_pf_check("gguf == 0.19.0 and numpy imported", _ver("gguf") == "0.19.0" and np is not None, f"gguf {_ver('gguf')} numpy {np.__version__}")
_pf_check("TRAIN_SECONDS / checkpoint cadence sane", TRAIN_SECONDS >= 0 and CKPT_SECONDS > 0, f"TRAIN_SECONDS {TRAIN_SECONDS} | CKPT_SECONDS {CKPT_SECONDS}")
_ma = None
for _ln in (_slurp("/proc/meminfo") or "").splitlines():
    if _ln.startswith("MemAvailable:"): _ma = int(_ln.split()[1]) / 1024.0
_pf_check("memory available >= 60% of the ceiling (or unknown)", _ma is None or _ma >= 0.6 * MEM.ceil, f"MemAvailable {_ma if _ma is None else round(_ma)} MB | ceiling {MEM.ceil:.0f} MB")
_pf_check("artifact names covered by the repo .gitignore (*.npz, *.gguf, *.status)", all(x.endswith((".npz", ".gguf")) for x in (TRN_BASE + ".npz", CKPT_BASE + ".npz", OUT_BASE + ".gguf")) and SIDECAR["path"].name.endswith(".status"))
# trap-like settle: IPython post-run hook (or atexit for a plain python run) marks failed/cancelled if the cell stops early; SIGTERM -> KeyboardInterrupt
def _settle_from_result(result=None):
    if SIDECAR["settled"]: return
    err = getattr(result, "error_in_exec", None) if result is not None else sys.exc_info()[1]
    if err is None and result is not None: return
    cancelled = isinstance(err, KeyboardInterrupt) or (isinstance(err, SystemExit) and "interrupted" in str(err))
    sidecar_write("cancelled" if cancelled else "failed", 130 if cancelled else 1, force=True)
try:
    _ip = get_ipython()   # noqa: F821  (Deepnote / Jupyter)
    def _post_run(result):
        try: _settle_from_result(result)
        finally:
            try: _signal.signal(_signal.SIGTERM, _old_term)
            except Exception: pass
            try: _ip.events.unregister("post_run_cell", _post_run)
            except Exception: pass
    _ip.events.register("post_run_cell", _post_run)
except NameError:
    import atexit as _atexit
    _atexit.register(lambda: SIDECAR["settled"] or sidecar_write("failed" if sys.exc_info()[0] else "cancelled", 1, force=True))
import signal as _signal
def _on_term(sig, frm): log("v3c: SIGTERM - treated like Ctrl-C (checkpoint, then stop)"); raise KeyboardInterrupt
try: _old_term = _signal.signal(_signal.SIGTERM, _on_term)
except Exception: _old_term = _signal.SIG_DFL
log(f"v3c: preflight {sum(o for _, o in _pf)}/{len(_pf)} passed | liveness sidecar {SIDECAR['path']}")

MEM.phase("header + tokenizer + data")
# ---- 3. READ source header + hparams ----
r = GGUFReader(str(SRC), "r")
def kv(k, d=None):
    f_ = r.fields.get(k)
    return f_.contents() if f_ is not None else d
ARCH = str(kv("general.architecture"))
NL = int(kv(f"{ARCH}.block_count", 0)); D = int(kv(f"{ARCH}.embedding_length", 0))
NH, NKV = int(kv(f"{ARCH}.attention.head_count", 0)), int(kv(f"{ARCH}.attention.head_count_kv", 0))
EPS = float(kv(f"{ARCH}.attention.layer_norm_rms_epsilon", 1e-6)); ROPE_BASE = float(kv(f"{ARCH}.rope.freq_base", 1e6))
ST = {t.name: t for t in r.tensors}
_blk = {int(n.split(".")[1]) for n in ST if n.startswith("blk.")}
if NL != EXPECT_BLOCKS or len(_blk) != EXPECT_BLOCKS:
    raise SystemExit(f"{SRC.name}: block_count {NL}, blocks present {len(_blk)} - expected {EXPECT_BLOCKS}; nothing written")
HD = D // NH
if NH * HD != D or NH % NKV: raise SystemExit(f"unexpected heads NH={NH} NKV={NKV} D={D}")
TB = list(range(NL - N_TRAIN, NL))
_sc = kv(f"{ARCH}.rope.scaling.type", None)
if _sc not in (None, "none"): log(f"WARNING rope scaling '{_sc}' is not modelled (positions here are < {MAX_LEN})")
log(f"arch {ARCH} | blocks {NL} | D {D} | heads {NH}/{NKV} x {HD} | eps {EPS} | rope base {ROPE_BASE:g} | "
    f"types {dict(Counter(t.tensor_type.name for t in r.tensors))} | trained blocks {TB[0]}-{TB[-1]}")
log(f"source chat template == Qwen3 template: {str(kv('tokenizer.chat_template', '')) == QWEN3_TMPL}")

# ---- 4. TOKENIZER (GGUF vocab + merges, gpt2 byte-level BPE, Qwen2 pre-tokenizer) ----
_bs = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256)); _cs, _n = _bs[:], 0
for _b in range(256):
    if _b not in _bs: _bs.append(_b); _cs.append(256 + _n); _n += 1
B2U = {b: chr(c) for b, c in zip(_bs, _cs)}; U2B = {v: k for k, v in B2U.items()}
_tf = r.fields["tokenizer.ggml.tokens"]
VOCAB = [bytes(_tf.parts[j]).decode("utf-8", "replace") for j in _tf.data]
TOK2ID = {}
for _i, _t in enumerate(VOCAB): TOK2ID.setdefault(_t, _i)
_mf = r.fields["tokenizer.ggml.merges"]
RANKS = {}
for _i, _j in enumerate(_mf.data):
    _a, _, _b2 = bytes(_mf.parts[_j]).decode("utf-8", "replace").partition(" ")
    RANKS.setdefault((_a, _b2), _i)
_tt = r.fields.get("tokenizer.ggml.token_type")
_tty = [int(x) for x in _tt.contents()] if _tt is not None else [1] * len(VOCAB)
SPECIAL = {t: i for i, t in enumerate(VOCAB) if _tty[i] in (3, 4) and t.startswith("<|") and t.endswith("|>")}
del _tt, _tty
try:
    import regex as _rx
    PRETOK = _rx.compile(r"""(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+""")
except ImportError:  # stdlib approximation of \p{L} / \p{N} (exact for ASCII text)
    PRETOK = re.compile(r"""(?i:'s|'t|'re|'ve|'m|'ll|'d)|(?:[^\r\n\w]|_)?[^\W\d_]+|\d| ?(?:[^\s\w]|_)+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+""")
_SPLIT = re.compile("(" + "|".join(re.escape(s) for s in sorted(SPECIAL, key=len, reverse=True)) + ")") if SPECIAL else None
_BPE = {}
def bpe(word):
    if word in _BPE: return _BPE[word]
    parts = list(word)
    while len(parts) > 1:
        best, bi = None, -1
        for k in range(len(parts) - 1):
            rk = RANKS.get((parts[k], parts[k + 1]))
            if rk is not None and (best is None or rk < best): best, bi = rk, k
        if best is None: break
        a, b = parts[bi], parts[bi + 1]; out, k = [], 0
        while k < len(parts):
            if k < len(parts) - 1 and parts[k] == a and parts[k + 1] == b: out.append(a + b); k += 2
            else: out.append(parts[k]); k += 1
        parts = out
    _BPE[word] = parts
    return parts
def encode(text):
    ids = []
    for seg in (_SPLIT.split(text) if _SPLIT else [text]):
        if not seg: continue
        if seg in SPECIAL: ids.append(SPECIAL[seg]); continue
        for w in PRETOK.findall(seg):
            for p in bpe("".join(B2U[b] for b in w.encode("utf-8"))):
                if p not in TOK2ID: raise KeyError(f"BPE piece {p!r} not in vocab")
                ids.append(TOK2ID[p])
    return ids
def decode(ids): return b"".join(bytes(U2B.get(c, 63) for c in VOCAB[i]) if VOCAB[i] not in SPECIAL else VOCAB[i].encode() for i in ids).decode("utf-8", "replace")
IM_START, IM_END = TOK2ID.get("<|im_start|>"), TOK2ID.get("<|im_end|>")
EOS = int(kv("tokenizer.ggml.eos_token_id", IM_END if IM_END is not None else -1))
CLOSE_IDS, NL2_IDS, ESC_IDS = encode("</think>"), encode("\n\n"), encode("<\\/think>")
if len(VOCAB) == 151936:
    if CLOSE_IDS != [522, 26865, 29]: raise RuntimeError(f"tokenizer mismatch: </think> -> {CLOSE_IDS}, expected [522, 26865, 29]")
    if (IM_START, IM_END, EOS) != (151644, 151645, 151645): raise RuntimeError(f"special ids {(IM_START, IM_END, EOS)} != (151644, 151645, 151645)")
if IM_START is None or IM_END is None: raise RuntimeError("<|im_start|>/<|im_end|> not in vocab - nothing written")
if decode(encode("What is 3*4?\n<think>\n")) != "What is 3*4?\n<think>\n": raise RuntimeError("tokenizer round-trip failed")
OPEN_IDS = encode("<think>\n")   # v3
if "<think>" in TOK2ID or "</think>" in TOK2ID: log(f"WARNING: vocab has literal <think>/</think> tokens ({TOK2ID.get('<think>')}, {TOK2ID.get('</think>')}) - llama.cpp may tokenize them as single ids")
log(f"tokenizer: vocab {len(VOCAB)} | merges {len(RANKS)} | specials {len(SPECIAL)} | </think> {CLOSE_IDS} | "
    f"<think>\\n {encode('<think>' + chr(10))} | escaped <\\/think> {ESC_IDS} | eos {EOS}")

# ---- 5. DATA: built-in examples + optional *.jsonl (un-escaped) ----
def builtin_examples():
    rng, ex, seen = np.random.default_rng(1234), [], {(6, 7), (7, 6)}   # 6*7 kept out: tandem test stays held out
    def pairs(n, lo, hi):
        out = []
        while len(out) < n:
            a, b = (int(v) for v in rng.integers(lo, hi, 2))
            if (a, b) not in seen: seen.add((a, b)); out.append((a, b))
        return out
    for a, b in pairs(16, 2, 13):
        ex.append((f"What is {a}*{b}?", f"The user asks for {a} times {b}. {a} * {b} = {a * b}.", f"{a} * {b} = {a * b}."))
    for a, b in pairs(12, 10, 60):
        ex.append((f"What is {a} + {b}?", f"The user wants the sum of {a} and {b}. {a} + {b} = {a + b}.", f"{a} + {b} = {a + b}."))
    for a, b in pairs(10, 20, 90):
        hi_, lo_ = max(a, b), min(a, b)
        ex.append((f"What is {hi_} - {lo_}?", f"Subtract {lo_} from {hi_}. {hi_} - {lo_} = {hi_ - lo_}.", f"{hi_} - {lo_} = {hi_ - lo_}."))
    ex += [
        ("What is the capital of France?", "The user asks for the capital of France. It is Paris.", "The capital of France is Paris."),
        ("What is the capital of Japan?", "The capital of Japan is Tokyo.", "The capital of Japan is Tokyo."),
        ("What is the capital of Italy?", "Italy's capital city is Rome.", "The capital of Italy is Rome."),
        ("How many days are in a week?", "A week has seven days.", "There are 7 days in a week."),
        ("How many minutes are in an hour?", "One hour is 60 minutes.", "There are 60 minutes in an hour."),
        ("What color is the sky on a clear day?", "On a clear day the sky looks blue.", "The sky is blue on a clear day."),
        ("What is the freezing point of water in Celsius?", "Water freezes at 0 degrees Celsius at sea level.", "Water freezes at 0 °C."),
        ("What is the boiling point of water in Celsius?", "At sea level water boils at 100 degrees Celsius.", "Water boils at 100 °C at sea level."),
        ("Which planet is closest to the Sun?", "The closest planet to the Sun is Mercury.", "Mercury is the closest planet to the Sun."),
        ("What is the largest ocean?", "The Pacific is the largest ocean on Earth.", "The Pacific Ocean is the largest."),
        ("How many legs does a spider have?", "Spiders are arachnids with eight legs.", "A spider has 8 legs."),
        ("What is H2O?", "H2O is the chemical formula for water.", "H2O is water."),
        ("Who wrote Romeo and Juliet?", "Romeo and Juliet was written by William Shakespeare.", "William Shakespeare wrote Romeo and Juliet."),
        ("Is 7 a prime number?", "7 has no divisors other than 1 and 7, so it is prime.", "Yes, 7 is a prime number."),
        ("Is 9 a prime number?", "9 = 3 * 3, so it is not prime.", "No, 9 is not prime (9 = 3 * 3)."),
        ("What is the square root of 81?", "9 * 9 = 81, so the square root is 9.", "The square root of 81 is 9."),
        ("What is half of 50?", "50 / 2 = 25.", "Half of 50 is 25."),
        ("How many hours are in a day?", "A day has 24 hours.", "There are 24 hours in a day."),
        ("Hello!", "The user is greeting me. I should greet them back.", "Hello! How can I help you today?"),
        ("Hi, how are you?", "A friendly greeting. I should answer politely and offer help.", "I'm doing well, thank you! How can I help?"),
        ("Good morning", "The user says good morning. Reply warmly.", "Good morning! What can I do for you?"),
        ("Thanks!", "The user is thanking me. Acknowledge it.", "You're welcome!"),
        ("Who are you?", "The user asks who I am. I am DeepInfer, an AI assistant.", "I'm DeepInfer, an AI assistant. How can I help?"),
        ("Say yes or no: is the Earth round?", "The Earth is round (an oblate spheroid).", "Yes."),
        ("Spell the word cat backwards.", "c-a-t reversed is t-a-c.", "tac"),
        ("What comes after Monday?", "The day after Monday is Tuesday.", "Tuesday comes after Monday."),
        ("Convert 2 hours to minutes.", "2 * 60 = 120 minutes.", "2 hours is 120 minutes."),
        ("If I have 3 apples and eat 1, how many are left?", "3 - 1 = 2 apples remain.", "You have 2 apples left."),
        ("What is 10% of 200?", "10% of 200 is 200 * 0.1 = 20.", "10% of 200 is 20."),
        ("Name a primary color.", "Red, blue and yellow are primary colors. Pick red.", "Red."),
        ("What is the opposite of hot?", "The opposite of hot is cold.", "Cold."),
        ("How many sides does a triangle have?", "A triangle has three sides.", "A triangle has 3 sides."),
        # v3: more greeting / short-answer shapes so the stop token is seen after many answer forms
        ("Hi!", "A short greeting. Greet back.", "Hi! How can I help you?"),
        ("Hey, what's up?", "A casual greeting. Answer briefly and offer help.", "Not much! How can I help you?"),
        ("Hi, what is your name?", "The user asks my name. I am DeepInfer.", "My name is DeepInfer. How can I help?"),
        ("What is 100 + 1?", "100 + 1 = 101.", "100 + 1 = 101."),
        ("What is 5 + 5?", "5 + 5 = 10.", "5 + 5 = 10."),
        ("What is 8*8?", "8 * 8 = 64.", "8 * 8 = 64."),
    ]
    return ex
Q_KEYS = ("question", "prompt", "instruction", "input", "query", "user")
T_KEYS = ("thinking", "reasoning", "think", "reasoning_content", "cot", "rationale")
A_KEYS = ("answer", "response", "output", "final", "completion", "assistant")
def unesc(s): return s.replace("<\\/think>", "</think>").replace("<\\/", "</").replace("\\/", "/")
def _first(d, keys):
    for k in keys:
        if isinstance(d.get(k), str) and d[k].strip(): return d[k]
    return None
def from_record(d):
    if not isinstance(d, dict): return None
    if isinstance(d.get("messages"), list):
        ms = [m for m in d["messages"] if isinstance(m, dict)]
        u = next((m.get("content") for m in ms if m.get("role") == "user"), None)
        am = next((m for m in ms if m.get("role") == "assistant"), {})
        a, th = am.get("content"), am.get("reasoning_content")
    else:
        u, th, a = _first(d, Q_KEYS), _first(d, T_KEYS), _first(d, A_KEYS)
    if not (isinstance(u, str) and isinstance(a, str)): return None
    u, a, th = unesc(u).strip(), unesc(a), unesc(th) if isinstance(th, str) else None
    if "</think>" in a:
        pre, _, a = a.rpartition("</think>"); th = th or pre
    if not th: return None
    th, a = th.replace("<think>", "").replace("</think>", "").strip(), a.strip()
    if not th or not a or "<|im_" in th + a + u: return None
    return u, th, a
def jsonl_examples():
    out, used = [], []
    for p in _find(["*.jsonl"]):
        if len(out) >= MAX_EXTRA: break
        try:
            if p.stat().st_size > 500 * 10 ** 6: continue
            n0 = len(out)
            with open(p, "r", encoding="utf-8", errors="replace") as f_:
                for ln, line in enumerate(f_):
                    if ln >= 20000 or len(out) >= MAX_EXTRA: break
                    try: e = from_record(json.loads(line))
                    except Exception: continue
                    if e: out.append(e)
            if len(out) > n0: used.append(f"{p.name}:{len(out) - n0}")
        except OSError as ex_: log(f"jsonl skipped {p}: {ex_}")
    return out, used
# v3: fixed held-out prompts (never trained on) - the box-eval prompts
HELD_FIXED = [
    ("What is 6*7?", "The user asks for 6 times 7. 6 * 7 = 42.", "6 * 7 = 42."),
    ("What is 9+10?", "The user wants the sum of 9 and 10. 9 + 10 = 19.", "9 + 10 = 19."),
    ("Hi, who are you?", "The user greets me and asks who I am. I am DeepInfer, an AI assistant.", "I'm DeepInfer, an AI assistant. How can I help?"),
]
def qkey(q): return re.sub(r"\s+", "", q.lower())
HELD_KEYS = {qkey(e[0]) for e in HELD_FIXED} | {qkey("What is 7*6?"), qkey("What is 9 + 10?"), qkey("Hi, who are you")}
# v3d: per-target weights $w_t$: $w=8$ (IM_W) on the <|im_end|> target (first post-answer position), $w=2$ on the tokens of
#   "</think>\n\n" (CLOSE_W) and of the opening "<think>\n" (OPEN_W, open-think variant only), $w=1$ otherwise; prompt tokens get no loss.
def make_seq(q, th, a, open_think=False):
    """v3 targets: [<think>\\n]  reasoning  </think>\\n\\n  answer  <|im_end|>; weights: open x2, close x2, <|im_end|> x IM_W.
    Returns (ids, n_prompt, weights, close_start_in_target, n_open_target) or None if longer than MAX_LEN."""
    head = f"<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n"
    pr = encode(head) if open_think else encode(head + "<think>\n")
    op = list(OPEN_IDS) if open_think else []
    t1, t2, t3 = encode(th), encode(a), CLOSE_IDS + NL2_IDS
    tg = op + t1 + t3 + t2 + [IM_END]
    if len(pr) + len(tg) > MAX_LEN: return None
    w = np.ones(len(tg), F32)
    w[:len(op)] = OPEN_W
    w[len(op) + len(t1):len(op) + len(t1) + len(t3)] = CLOSE_W
    w[-1] = IM_W
    return np.array(pr + tg, np.int64), len(pr), w, len(op) + len(t1), len(op)
_bi = builtin_examples(); _ex, _used = jsonl_examples()
_pool = [e for e in _bi + _ex if qkey(e[0]) not in HELD_KEYS]
log(f"v3: {len(_bi) + len(_ex) - len(_pool)} example(s) dropped because they match a fixed held-out prompt")
SEQS, ROLE = [], []                      # ROLE: "train" | "hold"
for _k, _e in enumerate(_pool):          # base form (prompt ends in "<think>\n"); every 8th is held out as in v2
    _s = make_seq(*_e)
    if _s is not None: SEQS.append(_s); ROLE.append("hold" if _k % 8 == 0 else "train")
for _k, _e in enumerate(_pool):          # v3: open-think variant for every 3rd non-held-out example
    if _k % 3 == 1 and _k % 8 != 0:
        _s = make_seq(*_e, open_think=True)
        if _s is not None: SEQS.append(_s); ROLE.append("train")
for _e in HELD_FIXED:                    # v3: fixed held-out prompts, both forms
    for _o in (False, True):
        _s = make_seq(*_e, open_think=_o)
        if _s is None: raise RuntimeError(f"fixed held-out prompt too long for DI_MAX_LEN={MAX_LEN}: {_e[0]!r}")
        SEQS.append(_s); ROLE.append("hold")
LENS = [len(s[0]) for s in SEQS]
HOLD = np.array([i for i, r_ in enumerate(ROLE) if r_ == "hold"]); TRN = np.array([i for i, r_ in enumerate(ROLE) if r_ == "train"])
log(f"data: {len(_bi)} built-in + {len(_ex)} jsonl ({', '.join(_used) or 'none found'}) -> {len(SEQS)} sequences "
    f"(<= {MAX_LEN} tokens) | {sum(LENS)} tokens | {sum(l - s[1] for l, s in zip(LENS, SEQS))} target tokens | "
    f"{len(TRN)} train / {len(HOLD)} held-out ({len(HELD_FIXED) * 2} fixed) | {sum(1 for s in SEQS if s[4])} open-think variants")
log(f"loss weights: <|im_end|> x{IM_W:g} (id {IM_END}) | </think>\\n\\n x{CLOSE_W:g} | <think>\\n x{OPEN_W:g} (ids {OPEN_IDS})")
log(f"example 0: {decode(SEQS[0][0].tolist())!r}")
log(f"example open: {decode(next(s for s in SEQS if s[4])[0].tolist())!r}")
if len(TRN) < 8: raise RuntimeError("fewer than 8 training sequences - nothing written")

# v3b: the source reader's KV/vocab field views (~430 MB of numpy view objects on the real file, measured) are only needed for the
#   tokenizer (done) and for copying the KVs into the new header (section 14, re-parsed there); drop them for the frozen pass + training.
for _k in ("_tf", "_mf"): globals().pop(_k, None)
_nf0 = len(r.fields); _rss0 = rss_now_mb(); r.fields.clear(); gc.collect()
log(f"v3b: released {_nf0} source GGUF field views for the frozen pass + training (RSS {_rss0:.0f} -> {rss_now_mb():.0f} MB); re-parsed before the header is written")
# ---- 6. MODEL MATH (rms norm, NEOX RoPE, causal GQA attention, SwiGLU; exact manual backward) ----
def f32(nm, rows=None):
    t = ST[nm]; raw = t.data if rows is None else t.data[rows]
    return dequantize(np.ascontiguousarray(raw), t.tensor_type).astype(F32, copy=False)
FROZEN_OVR = {}   # v3: stack tensors of blocks that are frozen in this run: name -> index into CHAIN_FILES (later wins)
for _ci, (_r_, _p_) in enumerate(CHAIN_FILES):
    with np.load(_p_) as _z:
        for _n in _z.files:
            _m = re.match(r"blk\.(\d+)\.", _n)
            if _m and int(_m.group(1)) < NL - N_TRAIN and _n in ST and tuple(_z[_n].shape) == tuple(int(v_) for v_ in ST[_n].shape[::-1]):
                FROZEN_OVR[_n] = _ci
if FROZEN_OVR: log(f"v3: {len(FROZEN_OVR)} stack tensors belong to frozen blocks and are applied in the frozen pass")
def load_block(i, parts=TRAIN_PARTS + FROZEN_PARTS):
    out = {s: f32(f"blk.{i}.{s}") for s in parts if f"blk.{i}.{s}" in ST}
    for s in list(out):
        ci = FROZEN_OVR.get(f"blk.{i}.{s}")
        if ci is not None:
            with np.load(CHAIN_FILES[ci][1]) as z_: out[s] = np.ascontiguousarray(z_[f"blk.{i}.{s}"], F32)
    return out
# v3d: RMSNorm. $n=x/\RMS(x)$, $\RMS(x)=\sqrt{\tfrac1D\sum_{i=1}^{D}x_i^2+\varepsilon}$ ($\varepsilon$ = GGUF layer_norm_rms_epsilon); the caller
#   multiplies by the weight: $y=\gamma\odot n$. Backward (rms_bwd), with $r=1/\RMS(x)$ and $d n=\gamma\odot dy$:
#   $dx=r\,\big(dn-n\,\tfrac1D\langle dn,n\rangle\big)$, $d\gamma=\sum_{\text{rows}} dy\odot n$.
def rms(x): rr = 1 / np.sqrt((x * x).mean(-1, keepdims=True) + EPS); return x * rr, rr
def rms_bwd(dy, n, rr, g): dn = dy * g; return rr * (dn - n * (dn * n).mean(-1, keepdims=True)), (dy * n).sum(0)
# v3d: RoPE, NEOX (half-split) layout, base $b$ = GGUF rope.freq_base (10000 for this model), head dim $d_h=128$:
#   $\theta_i=b^{-2i/d_h}$, $i=0,\dots,d_h/2-1$; at position $p$, with $x=[x_1\,|\,x_2]$ (halves),
#   $x_1'=x_1\cos p\theta-x_2\sin p\theta$, $x_2'=x_2\cos p\theta+x_1\sin p\theta$. rope_bwd applies the inverse rotation ($\sin\to-\sin$).
_INV = ROPE_BASE ** (-np.arange(0, HD, 2, dtype=np.float64) / HD)
_ANG = np.arange(MAX_LEN, dtype=np.float64)[:, None] * _INV[None]
COS, SIN = np.cos(_ANG).astype(F32), np.sin(_ANG).astype(F32)
SCALE = F32(1.0 / np.sqrt(HD)); GQ = NH // NKV
def rope(x, T):
    h, c, s = HD // 2, COS[:T, None, :], SIN[:T, None, :]
    x1, x2 = x[..., :h], x[..., h:]
    return np.concatenate([x1 * c - x2 * s, x2 * c + x1 * s], -1)
def rope_bwd(dy, T):
    h, c, s = HD // 2, COS[:T, None, :], SIN[:T, None, :]
    d1, d2 = dy[..., :h], dy[..., h:]
    return np.concatenate([d1 * c + d2 * s, d2 * c - d1 * s], -1)
# v3d: one Qwen2 block (pre-norm, residual), here $D=1536$, $H=12$ query heads, $H_{kv}=2$ KV heads, $d_h=128$, group $G=H/H_{kv}=6$.
#   $a=\gamma_1\odot x/\RMS(x)$; $q=aW_q^\top+b_q$, $k=aW_k^\top+b_k$, $v=aW_v^\top+b_v$; RoPE on $q,k$.
#   GQA: query head $h$ uses KV head $\lfloor h/G\rfloor$ (np.repeat along the head axis).
#   $A_h=\softmax\!\big(Q_hK_{\lfloor h/G\rfloor}^\top/\sqrt{d_h}+M\big)$, causal mask $M_{ts}=-\infty$ for $s>t$; $o_h=A_hV_{\lfloor h/G\rfloor}$.
#   $x_1=x+oW_o^\top(+b_o)$; SwiGLU FFN: $f=\gamma_2\odot x_1/\RMS(x_1)$, $m=\silu(fW_g^\top)\odot(fW_u^\top)$, $y=x_1+mW_d^\top$.
#   Backward (block_bwd): $\tfrac{d}{dg}\silu(g)=\sigma(g)\big(1+g(1-\sigma(g))\big)$; softmax backward $dS=A\odot(dA-\langle dA,A\rangle_{\text{row}})/\sqrt{d_h}$.
def block_fwd(P, x, lens, keep=False):
    n1, r1 = rms(x); a = n1 * P["attn_norm.weight"]
    q = a @ P["attn_q.weight"].T + P.get("attn_q.bias", 0)
    k = a @ P["attn_k.weight"].T + P.get("attn_k.bias", 0)
    v = a @ P["attn_v.weight"].T + P.get("attn_v.bias", 0)
    o, ac, s0 = np.empty((len(x), NH * HD), x.dtype), [], 0
    for T in lens:
        sl = slice(s0, s0 + T); s0 += T
        Q = rope(q[sl].reshape(T, NH, HD), T).transpose(1, 0, 2)
        K = np.repeat(rope(k[sl].reshape(T, NKV, HD), T), GQ, 1).transpose(1, 0, 2)
        V = np.repeat(v[sl].reshape(T, NKV, HD), GQ, 1).transpose(1, 0, 2)
        sc = (Q @ K.transpose(0, 2, 1)) * SCALE
        sc[:, np.triu(np.ones((T, T), bool), 1)] = -np.inf
        sc -= sc.max(-1, keepdims=True); pr = np.exp(sc); pr /= pr.sum(-1, keepdims=True)
        o[sl] = (pr @ V).transpose(1, 0, 2).reshape(T, NH * HD)
        if keep: ac.append((Q, K, V, pr))
    x1 = x + o @ P["attn_output.weight"].T + P.get("attn_output.bias", 0)
    n2, r2 = rms(x1); f = n2 * P["ffn_norm.weight"]
    if not keep:
        y = x1.copy()
        for a0 in range(0, len(x), 1024):
            ff = f[a0:a0 + 1024]; gt = ff @ P["ffn_gate.weight"].T
            with np.errstate(over="ignore"): y[a0:a0 + 1024] += ((gt / (1 + np.exp(-gt))) * (ff @ P["ffn_up.weight"].T)) @ P["ffn_down.weight"].T
        return y, None
    gt, up = f @ P["ffn_gate.weight"].T, f @ P["ffn_up.weight"].T
    with np.errstate(over="ignore"): sg = 1 / (1 + np.exp(-gt))
    m = gt * sg * up
    return x1 + m @ P["ffn_down.weight"].T, (n1, r1, a, ac, o, n2, r2, f, gt, up, sg, m)
def block_bwd(P, c, dy, lens):
    n1, r1, a, ac, o, n2, r2, f, gt, up, sg, m = c; G = {}
    G["ffn_down.weight"] = dy.T @ m; dm = dy @ P["ffn_down.weight"]
    dup, dgt = dm * gt * sg, dm * up * sg * (1 + gt * (1 - sg))
    G["ffn_gate.weight"], G["ffn_up.weight"] = dgt.T @ f, dup.T @ f
    dx1, G["ffn_norm.weight"] = rms_bwd(dgt @ P["ffn_gate.weight"] + dup @ P["ffn_up.weight"], n2, r2, P["ffn_norm.weight"])
    dx1 += dy
    G["attn_output.weight"] = dx1.T @ o
    if "attn_output.bias" in P: G["attn_output.bias"] = dx1.sum(0)
    do = dx1 @ P["attn_output.weight"]
    dq, dk, dv = np.empty((len(dy), NH * HD), dy.dtype), np.empty((len(dy), NKV * HD), dy.dtype), np.empty((len(dy), NKV * HD), dy.dtype)
    s0 = 0
    for T, (Q, K, V, pr) in zip(lens, ac):
        sl = slice(s0, s0 + T); s0 += T
        dO = do[sl].reshape(T, NH, HD).transpose(1, 0, 2)
        dP, dV = dO @ V.transpose(0, 2, 1), pr.transpose(0, 2, 1) @ dO
        dS = pr * (dP - (dP * pr).sum(-1, keepdims=True)) * SCALE
        dQ, dK = dS @ K, dS.transpose(0, 2, 1) @ Q
        dK, dV = dK.reshape(NKV, GQ, T, HD).sum(1), dV.reshape(NKV, GQ, T, HD).sum(1)
        dq[sl] = rope_bwd(dQ.transpose(1, 0, 2), T).reshape(T, -1)
        dk[sl] = rope_bwd(dK.transpose(1, 0, 2), T).reshape(T, -1)
        dv[sl] = dV.transpose(1, 0, 2).reshape(T, -1)
    G["attn_v.weight"] = dv.T @ a
    if "attn_v.bias" in P: G["attn_v.bias"] = dv.sum(0)
    da = dq @ P["attn_q.weight"] + dk @ P["attn_k.weight"] + dv @ P["attn_v.weight"]
    dx0, G["attn_norm.weight"] = rms_bwd(da, n1, r1, P["attn_norm.weight"])
    return dx0 + dx1, {k_: g_ for k_, g_ in G.items() if k_ in P}

# ---- 7. FROZEN FORWARD: blocks 0..NL-N_TRAIN-1 once, cached by fingerprint ----
_fp = hashlib.sha1(f"{SRC.name}|{SRC.stat().st_size}|{NL}|{N_TRAIN}|{MAX_LEN}".encode())
for s_ in SEQS: _fp.update(s_[0].tobytes())
for _n in sorted(FROZEN_OVR): _fp.update(f"{_n}|{CHAIN[FROZEN_OVR[_n]]['sha256']}".encode())   # v3: frozen overlay changes the cache
FP = _fp.hexdigest()[:12]
HC_PATH = OUT_DIR / f"{HC_BASE}-{FP}.npy"
# v3b: frozen pass streamed block by block through two disk-backed ping-pong memmaps (hidden states never sit in RAM as a whole,
#   one dequantized block alive at a time), progress file = resume point. v3's own HC_PATH name/fingerprint is kept, so a cache made
#   by v3 is reused; the branch below only runs when no valid cache exists. (v3's in-RAM branch after it is then never taken.)
MEM.phase("frozen pass")
N_TOK = int(sum(LENS))
def _hc_valid(p):
    try:
        a_ = np.load(p, mmap_mode="r"); ok_ = a_.shape == (N_TOK, D) and a_.dtype == F32; del a_; return ok_
    except Exception: return False
if HC_PATH.is_file() and not _hc_valid(HC_PATH):
    _bad = HC_PATH.with_name(HC_PATH.name + f".invalid-{int(time.time())}"); os.replace(HC_PATH, _bad)
    log(f"v3b: hidden cache {HC_PATH.name} does not match (tokens {N_TOK} x {D} F32) - moved to {_bad.name}, rebuilding")
def _frozen_streamed():
    NF = NL - N_TRAIN; stem = HC_PATH.name[:-4]
    pp = [HC_PATH.with_name(f"{stem}.part{k_}.npy") for k_ in (0, 1)]; pj = HC_PATH.with_name(f"{stem}.part.json")
    meta_ = {"fp": FP, "n_tok": N_TOK, "D": D, "nf": NF, "done": 0, "cur": 0}
    resume = False
    if pj.is_file() and all(p_.is_file() for p_ in pp):
        try:
            m_ = json.loads(pj.read_text())
            if all(m_.get(k_) == meta_[k_] for k_ in ("fp", "n_tok", "D", "nf")) and 0 <= int(m_["done"]) <= NF and int(m_["cur"]) in (0, 1):
                meta_, resume = m_, all(_hc_valid(p_) for p_ in pp)
        except Exception: resume = False
    bufs = [np.lib.format.open_memmap(p_, mode="r+" if resume else "w+", dtype=F32, shape=(N_TOK, D)) for p_ in pp]
    def put_meta():
        tmp_ = pj.with_name(pj.name + ".tmp"); tmp_.write_text(json.dumps(meta_)); os.replace(tmp_, pj)
    if resume: log(f"v3b: frozen pass RESUMES at block {meta_['done']}/{NF} from {pp[meta_['cur']].name}")
    else:
        ids_ = np.concatenate([s_[0] for s_ in SEQS])
        for a0 in range(0, N_TOK, 2048): bufs[0][a0:a0 + 2048] = f32("token_embd.weight", ids_[a0:a0 + 2048])
        del ids_; bufs[0].flush(); drop_pages(r); put_meta()
    nseq, stop_after = len(SEQS), int(os.environ.get("DI_TEST_STOP_AFTER_FROZEN_BLOCK", "0") or 0)   # (test hook; 0 = off)
    src_ = dst_ = None
    for i in range(int(meta_["done"]), NF):
        src_, dst_ = bufs[meta_["cur"]], bufs[1 - meta_["cur"]]
        Pi = load_block(i); j0 = 0
        while j0 < nseq:
            n_ = MEM.fseq(); j1 = min(nseq, j0 + n_)
            try:
                y_ = block_fwd(Pi, np.array(src_[OFF_[j0]:OFF_[j1]], F32), LENS[j0:j1])[0]
                if not np.isfinite(y_).all(): raise RuntimeError(f"non-finite hidden states in frozen block {i} - nothing written")
                dst_[OFF_[j0]:OFF_[j1]] = y_; del y_
            except MemoryError as e_:
                MEM.on_memory_error(f"frozen block {i} seqs {j0}:{j1}", e_)
                if n_ == 1 and MEM.level >= MEM_MAXLV and MEM.n_events > 40: raise
                continue
            j0 = j1
        del Pi; dst_.flush()
        meta_["done"], meta_["cur"] = i + 1, 1 - meta_["cur"]; put_meta()
        drop_pages(r); drop_file_cache(SRC, pp[0], pp[1]); gc.collect(); MEM.check(f"frozen block {i + 1}")
        if (i + 1) % 8 == 0 or i + 1 == NF:
            log(f"frozen block {i + 1}/{NF} | {(time.time() - T_START) / 60:.1f} min | RSS {rss_now_mb():.0f} MB | level {MEM.level} (streamed, hidden cache on disk)")
        if stop_after and i + 1 >= stop_after and i + 1 < NF: raise SystemExit(f"DI_TEST_STOP_AFTER_FROZEN_BLOCK={stop_after}: stopped for the resume test")
    fin = bufs[meta_["cur"]]; fin.flush(); fin_path = pp[meta_["cur"]]; oth = pp[1 - meta_["cur"]]
    del bufs, src_, dst_, fin; gc.collect()
    with open(fin_path, "rb+") as fo_: fsync_safe(fo_)
    os.replace(fin_path, HC_PATH)
    for p_ in (oth, pj):   # only the scratch files this pass made
        try: p_.unlink()
        except OSError: pass
    log(f"hidden cache saved: {HC_PATH.name} ({N_TOK}, {D}) | streamed by v3b")
OFF_ = np.concatenate([[0], np.cumsum(LENS)])
if not HC_PATH.is_file(): _frozen_streamed()
if HC_PATH.is_file():
    HC = np.load(HC_PATH); log(f"hidden cache reused: {HC_PATH.name} {HC.shape}")
else:
    _ids = np.concatenate([s_[0] for s_ in SEQS])
    HC = f32("token_embd.weight", _ids); del _ids
    for i in range(NL - N_TRAIN):
        HC = block_fwd(load_block(i), HC, LENS)[0]; drop_pages(r); gc.collect()
        if (i + 1) % 8 == 0 or i + 1 == NL - N_TRAIN:
            log(f"frozen block {i + 1}/{NL - N_TRAIN} | {(time.time() - T_START) / 60:.1f} min | RSS {rss_now_mb():.0f} MB")
    if not np.isfinite(HC).all(): raise RuntimeError("non-finite hidden states after the frozen blocks - nothing written")
    _tmp = HC_PATH.with_name(HC_PATH.name + ".tmp")
    with open(_tmp, "xb") as fo: np.save(fo, HC); fsync_safe(fo)
    os.replace(_tmp, HC_PATH); log(f"hidden cache saved: {HC_PATH.name} {HC.shape}")
# v3b: from here on the hidden cache is a read-only memmap on disk (v3 line above may have read it into RAM; that copy is dropped)
HC = np.load(HC_PATH, mmap_mode="r"); gc.collect()
log(f"v3b: hidden cache {HC_PATH.name} {HC.shape} mapped from disk (RSS {rss_now_mb():.0f} MB)")
OFF = np.concatenate([[0], np.cumsum(LENS)])

MEM.phase("load params + head")
# ---- 8. TRAINABLE PARAMS (npz F32 first, else dequantized source) + F16 head ----
P = {i: {s: np.array(w_, F32) for s, w_ in load_block(i).items()} for i in TB}   # writable F32 copies (not mmap views)
P["out"] = {"output_norm.weight": np.array(f32("output_norm.weight"), F32)}
def pname(g, s): return s if g == "out" else f"blk.{g}.{s}"
def trainables(): return [(g, s) for g in P for s in P[g] if g == "out" or s in TRAIN_PARTS]
_from_npz = []
for _ci, (_role, _p) in enumerate(CHAIN_FILES):   # v3: base first, overlay after; later wins per tensor
    _n_ap, _skip = 0, []
    with np.load(_p) as z_:
        for g, s in trainables():
            nm = pname(g, s)
            if nm in z_.files:
                if z_[nm].shape == P[g][s].shape: P[g][s] = np.ascontiguousarray(z_[nm], F32); _from_npz.append(nm); _n_ap += 1
                else: _skip.append(nm)
        _unused = sorted(n for n in z_.files if n != "__meta__" and n not in {pname(g, s) for g, s in trainables()} and n not in FROZEN_OVR)
    CHAIN[_ci]["applied"] = _n_ap
    log(f"chain {_role} {_p.name}: {_n_ap} trainable tensors applied | shape-mismatch skipped {_skip} | keys not used here: {_unused}")
HEAD_NAME = "output.weight" if "output.weight" in ST else "token_embd.weight"
NV = int(ST[HEAD_NAME].shape[-1]) if len(ST[HEAD_NAME].shape) == 2 else len(VOCAB)
HEAD = np.empty((NV, D), np.float16)
for a0 in range(0, NV, 8192): HEAD[a0:a0 + 8192] = f32(HEAD_NAME, np.arange(a0, min(NV, a0 + 8192)))
drop_pages(r); gc.collect()
log(f"trainable: {len(trainables())} tensors, {sum(P[g][s].size for g, s in trainables()):,} params | head {HEAD_NAME} {HEAD.shape} F16 "
    f"(frozen) | RSS {rss_now_mb():.0f} MB")
# ---- v3c: trainable <|im_end|> / <|endoftext|> rows of the output head ----
# v3d: trainable head rows $r\in\{151645\ \text{(<|im\_end|>)},\ 151643\ \text{(<|endoftext|>)}\}$. Placeholder test:
#   $\max_{j\in\{151935,151650,\texttt{IM\_START}\}}\cos(w_r,w_j)>0.98$ (cos $=\langle a,b\rangle/(\|a\|\|b\|)$); if the <|im_end|> row is a
#   placeholder it is initialised by copy, $w_{151645}\leftarrow w_{151643}$, then a chained npz head_row (if any) wins.
#   Parameterisation $w_r=K\,q_r$, $K=10$ (DI_HEAD_ROW_LR_MULT): $\partial\mathcal L/\partial q_r=K\,\partial\mathcal L/\partial w_r$ with
#   $\partial\mathcal L/\partial w_r=\sum_t \tfrac{w_t}{\sum w}\big(p_{t,r}-[y^\star_t=r]\big)\,y_t$.
HEAD_ROW_IDS = [int(x) for x in os.environ.get("DI_HEAD_ROWS", f"{IM_END},{EOS if EOS != IM_END else 151643}").split(",") if x.strip()]
HEAD_ROW_IDS = [i for i in dict.fromkeys(HEAD_ROW_IDS) if 0 <= i < NV]
K_ROW = float(os.environ.get("DI_HEAD_ROW_LR_MULT", "10"))         # parameter q = row / K_ROW -> Adam moves the row K_ROW x faster
_hq = ST[HEAD_NAME].tensor_type
if HEAD_NAME != "output.weight" or _hq not in (QT.Q8_0, QT.F16, QT.F32) or os.environ.get("DI_HEAD_ROWS", "x") == "":
    log(f"v3c: head rows NOT trained (head {HEAD_NAME} type {_hq.name}: tied or not row-patchable)"); HEAD_ROW_IDS = []
def _row(i): return np.ascontiguousarray(f32(HEAD_NAME, np.array([i]))[0], F32)
if HEAD_ROW_IDS:
    _ref = [j for j in (NV - 1, 151650, IM_START) if j not in HEAD_ROW_IDS and 0 <= j < NV]
    def _cos(a, b): return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30))
    _nrm = np.linalg.norm(HEAD[:: 97].astype(F32), axis=1)
    for i in HEAD_ROW_IDS:
        w_ = _row(i); cs = max(_cos(w_, _row(j)) for j in _ref)
        log(f"v3c: head row {i} {VOCAB[i]!r}: norm {np.linalg.norm(w_):.4f} (median row {np.median(_nrm):.4f}) | max cos to placeholder rows {_ref}: {cs:.4f}"
            + (" -> UNTRAINED PLACEHOLDER" if cs > 0.98 else ""))
        if i == IM_END and cs > 0.98 and os.environ.get("DI_IMEND_INIT", "endoftext") == "endoftext" and 151643 < NV and 151643 != IM_END:
            w_ = _row(151643); log(f"v3c: <|im_end|> row initialised from the <|endoftext|> row (the token this model puts at the stop)")
        for _r_, _p_ in CHAIN_FILES:                                  # a chained npz with trained head rows wins over the init
            with np.load(_p_) as z_:
                if f"head_row.{i}" in z_.files and z_[f"head_row.{i}"].shape == (D,):
                    w_ = np.asarray(z_[f"head_row.{i}"], F32) * K_ROW; log(f"v3c: head row {i} from chain {_p_.name}")
        P["out"][f"head_row.{i}"] = (w_ / K_ROW).astype(F32)
        HEAD[i] = w_.astype(np.float16)
    log(f"v3c: trainable head rows {HEAD_ROW_IDS} (x{K_ROW:g} LR) -> {len(trainables())} trainable tensors")
def head_row_w(i): return P["out"][f"head_row.{i}"] * F32(K_ROW)

# v3d: loss. With $y_t=\gamma_{\text{out}}\odot h_t/\RMS(h_t)$ and logits $z_t=W_{\text{head}}\,y_t\in\mathbb R^{151936}$,
#   $\mathcal L=-\dfrac{\sum_t w_t\log\softmax(z_t)_{y^\star_t}}{\sum_t w_t}=\dfrac{\sum_t w_t\big(\LSE(z_t)-z_{t,y^\star_t}\big)}{\sum_t w_t}$
#   (the code adds $10^{-30}$ inside the log). $\partial\mathcal L/\partial z_t=\tfrac{w_t}{\sum w}\big(\softmax(z_t)-e_{y^\star_t}\big)$.
# ---- 9. LOSS: target-only cross-entropy through the trained blocks + full-vocab head ----
ESC0 = ESC_IDS[0] if ESC_IDS and ESC_IDS[0] != CLOSE_IDS[0] else None
def run(idx, grad):
    lens = [LENS[j] for j in idx]
    x = np.concatenate([HC[OFF[j]:OFF[j + 1]] for j in idx]).astype(F32)
    rows, tgt, wts, kind, base = [], [], [], [], 0
    for j, T in zip(idx, lens):
        ids, npr, w, c0, nop = SEQS[j]
        for t in range(npr - 1, T - 1):
            ti = t + 1 - npr; kt = ti - c0
            rows.append(base + t); tgt.append(ids[t + 1]); wts.append(w[ti])
            # kinds: 4 = opening <think>\n tokens, 1 = '</' of </think>, 2 = rest of </think>\n\n, 3 = <|im_end|> (first post-answer), 0 = text
            kind.append(4 if ti < nop else 1 if kt == 0 else 2 if 0 < kt < len(CLOSE_IDS) else 3 if ids[t + 1] == IM_END else 0)
        base += T
    rows, tgt, wts, kind = np.array(rows), np.array(tgt), np.array(wts, F32), np.array(kind)
    caches = []
    for i in TB:
        x, c = block_fwd(P[i], x, lens, keep=grad); caches.append(c)
    hn, hr = rms(x[rows]); y = hn * P["out"]["output_norm.weight"]
    z = np.empty((len(rows), NV), F32)
    for a0 in range(0, NV, 16384): z[:, a0:a0 + 16384] = y @ HEAD[a0:a0 + 16384].astype(F32).T
    z -= z.max(1, keepdims=True); np.exp(z, out=z); z /= z.sum(1, keepdims=True)
    ar = np.arange(len(rows)); pt = z[ar, tgt]
    W = float(wts.sum()); L = float(-(wts * np.log(pt + 1e-30)).sum() / W)
    am = z.argmax(1); ok = am == tgt
    st = {"L": L, "W": W, "ok": ok, "kind": kind, "pesc": z[kind == 1, ESC0] if ESC0 is not None else np.zeros(0),
          "early": (am == IM_END)[kind == 0], "pend": z[ar, IM_END][kind == 3]}   # v3
    if not grad: return st, None
    z[ar, tgt] -= 1; z *= (wts / W)[:, None]
    dy = np.zeros_like(y)
    for a0 in range(0, NV, 16384): dy += z[:, a0:a0 + 16384] @ HEAD[a0:a0 + 16384].astype(F32)
    del z
    dh, dg = rms_bwd(dy, hn, hr, P["out"]["output_norm.weight"])
    dx = np.zeros_like(x); dx[rows] = dh
    G = {"out": {"output_norm.weight": dg}}
    for i, c in zip(reversed(TB), reversed(caches)):
        dx, G[i] = block_bwd(P[i], c, dx, lens)
    return st, G
def evaluate(ix):
    Ls = Ws = 0.0; ok, kind, pesc, early, pend = [], [], [], [], []
    for a0 in range(0, len(ix), BATCH_SEQ):
        st, _ = run(ix[a0:a0 + BATCH_SEQ], False)
        Ls += st["L"] * st["W"]; Ws += st["W"]; ok.append(st["ok"]); kind.append(st["kind"]); pesc.append(st["pesc"])
        early.append(st["early"]); pend.append(st["pend"])
    ok, kind, pesc, early, pend = (np.concatenate(v_) for v_ in (ok, kind, pesc, early, pend))
    def acc(m): return float(ok[m].mean()) if m.any() else float("nan")
    return {"loss": Ls / Ws, "close1": acc(kind == 1), "close_all": acc((kind == 1) | (kind == 2)), "eos": acc(kind == 3),
            "open": acc(kind == 4), "early": float(early.mean()) if early.size else 0.0, "p_end": float(pend.mean()) if pend.size else float("nan"),
            "tok": float(ok.mean()), "p_esc": float(pesc.mean()) if pesc.size else float("nan")}
def combo(e):
    """v3 combined metric Q in [0,1]: mean of '</' at close, </think> tokens, im_end at stop, 1 - early_end, open acc (NaN parts skipped)."""
    parts = [e["close1"], e["close_all"], e["eos"], 1.0 - e["early"], e["open"]]
    parts = [p for p in parts if p == p]
    return float(np.mean(parts)) if parts else 0.0
def score(e): return (round(combo(e), 6), -e["loss"])      # best checkpoint = max (Q, -loss)
def fmt(e): return (f"loss {e['loss']:.4f} | top-1 tok {e['tok']:.3f} | '</' at close {e['close1']:.3f} | "
                    f"</think> tokens {e['close_all']:.3f} | im_end at stop {e['eos']:.3f} | early_end {e['early']:.3f} | "
                    f"'<think>' open {e['open']:.3f} | p(<|im_end|>) {e['p_end']:.3f} | Q {combo(e):.3f} | p(escaped '<\\/') {e['p_esc']:.4f}")

# ---- v3b: run() with micro-batches + row-chunked head (overrides the v3 run() above by name; the v3 body is kept untouched) ----
# Same maths and the same returned dict as v3 run(). The batch is processed in micro-batches (MEM.micro() sequences at a time) whose
# gradients are summed with the FULL batch's weight total as normaliser, so a downshift changes memory, not the update. The head
# never holds (all rows x 151936): rows go through in chunks of MEM.rc() (<=256); the lean path (default once memory is tight, or
# whenever 256 x 151936 x 4 B would exceed FAST_Z_MB) computes an online logsumexp over 16384-wide vocab chunks and recomputes them
# for the gradient (float32 matmuls, float64 only for the running max / sum).
# v3d: chunked / online logsumexp (lean path). Vocab chunks $c=1..K$ of 16384 columns, running max and sum per row:
#   $m_c=\max(m_{c-1},\max_{j\in c}z_j)$, $s_c=s_{c-1}e^{m_{c-1}-m_c}+\sum_{j\in c}e^{z_j-m_c}$, $m_0=-\infty$, $s_0=0$;
#   then $\LSE(z)=m_K+\log s_K$ exactly (up to float rounding). The gradient pass recomputes each chunk:
#   $p_j=e^{z_j-\LSE(z)}$, subtract 1 at the target, scale by $w_t/\sum w$, accumulate $dy\mathrel{+}=\,(\cdot)\,W_{\text{head},c}$.
#   Fast path (level 0 only, rows x vocab x 4 B <= 180 MB): the same quantities from one dense row-chunk matrix.
def _head_chunk(yc, tc, wc, Wtot, grad, lean):
    """-> (loss_sum, ok, am==IM_END, p_end, p_esc, dy_chunk or None) for the rows of one chunk; yc = normed hidden (n x D)"""
    n = len(yc); ar = np.arange(n)
    if not lean:
        z = np.empty((n, NV), F32)
        for a0 in range(0, NV, VC0): z[:, a0:a0 + VC0] = yc @ HEAD[a0:a0 + VC0].astype(F32).T
        am = z.argmax(1); zm = z[ar, am].copy()
        z -= zm[:, None]; np.exp(z, out=z); ssum = z.sum(1); z /= ssum[:, None]
        pt = z[ar, tc]; pend = z[:, IM_END].copy(); pesc = z[:, ESC0].copy() if ESC0 is not None else None
        ls = float(-(wc * np.log(pt + 1e-30)).sum())
        dyc = None
        if grad:
            z[ar, tc] -= 1; z *= (wc / Wtot)[:, None]; dyc = np.zeros_like(yc)
            for a0 in range(0, NV, VC0): dyc += z[:, a0:a0 + VC0] @ HEAD[a0:a0 + VC0].astype(F32)
        del z
        return ls, am == tc, am == IM_END, pend, pesc, dyc
    m, s_ = np.full(n, -np.inf), np.zeros(n)
    am, amv = np.zeros(n, np.int64), np.full(n, -np.inf, F32)
    zt, zend, zesc = np.zeros(n, F32), np.zeros(n, F32), np.zeros(n, F32)
    for a0 in range(0, NV, VC0):
        zc = yc @ HEAD[a0:a0 + VC0].astype(F32).T; a1 = a0 + zc.shape[1]
        ca = zc.argmax(1); cm = zc[np.arange(n), ca]; up = cm > amv
        am[up], amv[up] = a0 + ca[up], cm[up]
        nm = np.maximum(m, cm.astype(np.float64)); s_ = s_ * np.exp(m - nm) + np.exp(zc - nm[:, None].astype(F32)).sum(1, dtype=np.float64); m = nm
        mk = (tc >= a0) & (tc < a1)
        if mk.any(): zt[mk] = zc[np.where(mk)[0], tc[mk] - a0]
        if a0 <= IM_END < a1: zend = zc[:, IM_END - a0].copy()
        if ESC0 is not None and a0 <= ESC0 < a1: zesc = zc[:, ESC0 - a0].copy()
        del zc
    lse = m + np.log(s_)
    pt = np.exp(zt - lse); pend = np.exp(zend - lse).astype(F32); pesc = np.exp(zesc - lse).astype(F32) if ESC0 is not None else None
    ls = float(-(wc * np.log(pt + 1e-30)).sum())
    dyc = None
    if grad:
        dyc, lse32, sc = np.zeros_like(yc), lse.astype(F32), (wc / Wtot).astype(F32)
        for a0 in range(0, NV, VC0):
            Hc = HEAD[a0:a0 + VC0].astype(F32); zc = yc @ Hc.T; zc -= lse32[:, None]; np.exp(zc, out=zc)
            mk = (tc >= a0) & (tc < a0 + zc.shape[1])
            if mk.any(): zc[np.where(mk)[0], tc[mk] - a0] -= 1
            zc *= sc[:, None]; dyc += zc @ Hc; del zc, Hc
    return ls, am == tc, am == IM_END, pend, pesc, dyc
def _run_once(idx, grad):
    idx = [int(j) for j in idx]
    Wtot = float(sum(float(np.sum(SEQS[j][2], dtype=np.float64)) for j in idx))
    Ls, Gacc, oks, kinds, pesc_l, early_l, pend_l = 0.0, None, [], [], [], [], []
    g0 = 0
    while g0 < len(idx):
        sub = idx[g0:g0 + MEM.micro()]; g0 += len(sub); RC = MEM.rc(); lean = MEM.lean()
        lens = [LENS[j] for j in sub]
        x = np.concatenate([HC[OFF[j]:OFF[j + 1]] for j in sub]).astype(F32)
        rows, tgt, wts, kind, base = [], [], [], [], 0
        for j, T in zip(sub, lens):
            ids, npr, w, c0, nop = SEQS[j]
            for t in range(npr - 1, T - 1):
                ti = t + 1 - npr; kt = ti - c0
                rows.append(base + t); tgt.append(ids[t + 1]); wts.append(w[ti])
                kind.append(4 if ti < nop else 1 if kt == 0 else 2 if 0 < kt < len(CLOSE_IDS) else 3 if ids[t + 1] == IM_END else 0)
            base += T
        rows, tgt, wts, kind = np.array(rows), np.array(tgt), np.array(wts, F32), np.array(kind)
        caches = []
        for i in TB:
            x, c = block_fwd(P[i], x, lens, keep=grad); caches.append(c)
        hn, hr = rms(x[rows]); y = hn * P["out"]["output_norm.weight"]
        dy = np.zeros_like(y) if grad else None
        for r0 in range(0, len(rows), RC):
            r1 = min(len(rows), r0 + RC)
            ls, ok_c, early_c, pend_c, pesc_c, dyc = _head_chunk(y[r0:r1], tgt[r0:r1], wts[r0:r1], Wtot, grad, lean)
            Ls += ls; oks.append(ok_c); kk = kind[r0:r1]; kinds.append(kk)
            early_l.append(early_c[kk == 0]); pend_l.append(pend_c[kk == 3])
            pesc_l.append(pesc_c[kk == 1] if pesc_c is not None else np.zeros(0, F32))
            if grad: dy[r0:r1] = dyc
        if grad:
            dh, dg = rms_bwd(dy, hn, hr, P["out"]["output_norm.weight"])
            dx = np.zeros_like(x); dx[rows] = dh
            Gm = {"out": {"output_norm.weight": dg}}
            for i, c in zip(reversed(TB), reversed(caches)): dx, Gm[i] = block_bwd(P[i], c, dx, lens)
            if Gacc is None: Gacc = Gm
            else:
                for g_, d_ in Gm.items():
                    for s_, gr_ in d_.items(): Gacc[g_][s_] += gr_
            del Gm, dx, dy
        del caches, x, hn, hr, y
        MEM.check("micro-batch")
    st = {"L": Ls / Wtot, "W": Wtot, "ok": np.concatenate(oks), "kind": np.concatenate(kinds), "pesc": np.concatenate(pesc_l),
          "early": np.concatenate(early_l), "pend": np.concatenate(pend_l)}
    return st, (Gacc if grad else None)
def run(idx, grad):
    MEM.check("step")
    for attempt in range(8):
        try: return _run_once(idx, grad)
        except MemoryError as e_:
            MEM.on_memory_error(f"run(grad={grad}) attempt {attempt + 1}", e_)
    raise MemoryError("v3b: out of memory at the smallest micro-batch / row chunk after 8 attempts - a checkpoint was written")

# ---- 10. RESUME from newest checkpoint ----
step, elapsed0, done = 0, 0.0, False
_ck = sorted((q for q in OUT_DIR.glob(f"{CKPT_BASE}*.npz") if q.is_file()), key=lambda q: q.stat().st_mtime)   # v3 names only; v2 ckpts are chain input
if _ck:
    with np.load(_ck[-1]) as z_:
        meta = json.loads(str(z_["__meta__"])) if "__meta__" in z_.files else {}
        names = {pname(g, s): (g, s) for g, s in trainables()}
        if meta.get("src") == SRC.name and meta.get("n_train") == N_TRAIN and meta.get("fmt") == "v3" and set(names) <= set(z_.files):
            for nm, (g, s) in names.items():
                if z_[nm].shape != P[g][s].shape: raise RuntimeError(f"checkpoint {_ck[-1].name}: {nm} shape mismatch")
                P[g][s] = np.ascontiguousarray(z_[nm], F32)
            step, elapsed0, done = int(meta.get("step", 0)), float(meta.get("elapsed", 0.0)), bool(meta.get("done", False))
            log(f"resumed from {_ck[-1].name}: step {step} | {elapsed0 / 60:.1f} min trained | done={done}")
        else:
            log(f"checkpoint {_ck[-1].name} does not match this run (meta {meta}) - starting fresh, file kept")
def save_ckpt(tag, elapsed, is_done):
    arrs = {pname(g, s): P[g][s] for g, s in trainables()}
    arrs["__meta__"] = np.array(json.dumps({"src": SRC.name, "n_train": N_TRAIN, "step": step, "elapsed": elapsed,
                                            "done": is_done, "tag": tag, "fmt": "v3", "chain": [{k_: c_[k_] for k_ in ("role", "name", "sha256", "applied")} for c_ in CHAIN],
                                            "time": datetime.now().astimezone().isoformat(timespec="seconds")}))
    p = save_npz(next_free(OUT_DIR, CKPT_BASE, ".npz"), arrs)
    log(f"checkpoint ({tag}) -> {p.name} | step {step} | {elapsed / 60:.1f} min trained | {gb(p.stat().st_size)}")

# v3b: save_ckpt override = the v3 one + the memory level in the meta (fmt stays "v3": a v3 ckpt resumes in v3b and the other way round);
#   the memory guard writes through it (>95% of the ceiling, MemoryError). A resumed run starts at the stored memory level.
def save_ckpt(tag, elapsed, is_done):
    arrs = {pname(g, s): P[g][s] for g, s in trainables()}
    arrs["__meta__"] = np.array(json.dumps({"src": SRC.name, "n_train": N_TRAIN, "step": step, "elapsed": elapsed,
                                            "done": is_done, "tag": tag, "fmt": "v3", "cell": "v3b", "mem_level": MEM.level, "mem_ceiling_mb": MEM.ceil,
                                            "chain": [{k_: c_[k_] for k_ in ("role", "name", "sha256", "applied")} for c_ in CHAIN],
                                            "time": datetime.now().astimezone().isoformat(timespec="seconds")}))
    p = save_npz(next_free(OUT_DIR, CKPT_BASE, ".npz"), arrs)
    log(f"checkpoint ({tag}) -> {p.name} | step {step} | {elapsed / 60:.1f} min trained | {gb(p.stat().st_size)}")
MEM.ckpt_hook = lambda tag: save_ckpt(tag, elapsed0 + ((time.time() - t0) if "t0" in globals() else 0.0), False)
if _ck and "meta" in globals() and isinstance(meta, dict) and meta.get("fmt") == "v3" and int(meta.get("mem_level", 0)) > 0:
    MEM.level = min(MEM_MAXLV, max(MEM.level, int(meta["mem_level"]))); log(f"v3b: resumed memory level {MEM.level} from the checkpoint meta")
# ---- v3c: run() = v3b run() + gradients for the trainable head rows (HEAD rows are kept in sync with the F32 master rows) ----
def _head_chunk_c(yc, tc, wc, Wtot, grad, lean):
    n = len(yc); ar = np.arange(n); rg = {}
    if not lean:
        z = np.empty((n, NV), F32)
        for a0 in range(0, NV, VC0): z[:, a0:a0 + VC0] = yc @ HEAD[a0:a0 + VC0].astype(F32).T
        am = z.argmax(1); zm = z[ar, am].copy()
        z -= zm[:, None]; np.exp(z, out=z); ssum = z.sum(1); z /= ssum[:, None]
        pt = z[ar, tc]; pend = z[:, IM_END].copy(); pesc = z[:, ESC0].copy() if ESC0 is not None else None
        ls = float(-(wc * np.log(pt + 1e-30)).sum())
        dyc = None
        if grad:
            z[ar, tc] -= 1; z *= (wc / Wtot)[:, None]; dyc = np.zeros_like(yc)
            for a0 in range(0, NV, VC0): dyc += z[:, a0:a0 + VC0] @ HEAD[a0:a0 + VC0].astype(F32)
            for i in HEAD_ROW_IDS: rg[i] = z[:, i] @ yc
        del z
        return ls, am == tc, am == IM_END, pend, pesc, dyc, rg
    m, s_ = np.full(n, -np.inf), np.zeros(n)
    am, amv = np.zeros(n, np.int64), np.full(n, -np.inf, F32)
    zt, zend, zesc = np.zeros(n, F32), np.zeros(n, F32), np.zeros(n, F32)
    for a0 in range(0, NV, VC0):
        zc = yc @ HEAD[a0:a0 + VC0].astype(F32).T; a1 = a0 + zc.shape[1]
        ca = zc.argmax(1); cm = zc[np.arange(n), ca]; up = cm > amv
        am[up], amv[up] = a0 + ca[up], cm[up]
        nm = np.maximum(m, cm.astype(np.float64)); s_ = s_ * np.exp(m - nm) + np.exp(zc - nm[:, None].astype(F32)).sum(1, dtype=np.float64); m = nm
        mk = (tc >= a0) & (tc < a1)
        if mk.any(): zt[mk] = zc[np.where(mk)[0], tc[mk] - a0]
        if a0 <= IM_END < a1: zend = zc[:, IM_END - a0].copy()
        if ESC0 is not None and a0 <= ESC0 < a1: zesc = zc[:, ESC0 - a0].copy()
        del zc
    lse = m + np.log(s_)
    pt = np.exp(zt - lse); pend = np.exp(zend - lse).astype(F32); pesc = np.exp(zesc - lse).astype(F32) if ESC0 is not None else None
    ls = float(-(wc * np.log(pt + 1e-30)).sum())
    dyc = None
    if grad:
        dyc, lse32, sc = np.zeros_like(yc), lse.astype(F32), (wc / Wtot).astype(F32)
        for a0 in range(0, NV, VC0):
            Hc = HEAD[a0:a0 + VC0].astype(F32); zc = yc @ Hc.T; zc -= lse32[:, None]; np.exp(zc, out=zc)
            mk = (tc >= a0) & (tc < a0 + zc.shape[1])
            if mk.any(): zc[np.where(mk)[0], tc[mk] - a0] -= 1
            zc *= sc[:, None]; dyc += zc @ Hc
            for i in HEAD_ROW_IDS:
                if a0 <= i < a0 + zc.shape[1]: rg[i] = zc[:, i - a0] @ yc
            del zc, Hc
    return ls, am == tc, am == IM_END, pend, pesc, dyc, rg
def _run_once_c(idx, grad):
    idx = [int(j) for j in idx]
    Wtot = float(sum(float(np.sum(SEQS[j][2], dtype=np.float64)) for j in idx))
    Ls, Gacc, oks, kinds, pesc_l, early_l, pend_l = 0.0, None, [], [], [], [], []
    RG = {i: np.zeros(D, F32) for i in HEAD_ROW_IDS}
    g0 = 0
    while g0 < len(idx):
        sub = idx[g0:g0 + MEM.micro()]; g0 += len(sub); RC = MEM.rc(); lean = MEM.lean()
        lens = [LENS[j] for j in sub]
        x = np.concatenate([HC[OFF[j]:OFF[j + 1]] for j in sub]).astype(F32)
        rows, tgt, wts, kind, base = [], [], [], [], 0
        for j, T in zip(sub, lens):
            ids, npr, w, c0, nop = SEQS[j]
            for t in range(npr - 1, T - 1):
                ti = t + 1 - npr; kt = ti - c0
                rows.append(base + t); tgt.append(ids[t + 1]); wts.append(w[ti])
                kind.append(4 if ti < nop else 1 if kt == 0 else 2 if 0 < kt < len(CLOSE_IDS) else 3 if ids[t + 1] == IM_END else 0)
            base += T
        rows, tgt, wts, kind = np.array(rows), np.array(tgt), np.array(wts, F32), np.array(kind)
        caches = []
        for i in TB:
            x, c = block_fwd(P[i], x, lens, keep=grad); caches.append(c)
        hn, hr = rms(x[rows]); y = hn * P["out"]["output_norm.weight"]
        dy = np.zeros_like(y) if grad else None
        for r0 in range(0, len(rows), RC):
            r1 = min(len(rows), r0 + RC)
            ls, ok_c, early_c, pend_c, pesc_c, dyc, rg = _head_chunk_c(y[r0:r1], tgt[r0:r1], wts[r0:r1], Wtot, grad, lean)
            Ls += ls; oks.append(ok_c); kk = kind[r0:r1]; kinds.append(kk)
            early_l.append(early_c[kk == 0]); pend_l.append(pend_c[kk == 3])
            pesc_l.append(pesc_c[kk == 1] if pesc_c is not None else np.zeros(0, F32))
            if grad:
                dy[r0:r1] = dyc
                for i, g_ in rg.items(): RG[i] += g_
        if grad:
            dh, dg = rms_bwd(dy, hn, hr, P["out"]["output_norm.weight"])
            dx = np.zeros_like(x); dx[rows] = dh
            Gm = {"out": {"output_norm.weight": dg}}
            for i, c in zip(reversed(TB), reversed(caches)): dx, Gm[i] = block_bwd(P[i], c, dx, lens)
            if Gacc is None: Gacc = Gm
            else:
                for g_, d_ in Gm.items():
                    for s_, gr_ in d_.items(): Gacc[g_][s_] += gr_
            del Gm, dx, dy
        del caches, x, hn, hr, y
        MEM.check("micro-batch")
    st = {"L": Ls / Wtot, "W": Wtot, "ok": np.concatenate(oks), "kind": np.concatenate(kinds), "pesc": np.concatenate(pesc_l),
          "early": np.concatenate(early_l), "pend": np.concatenate(pend_l)}
    if grad:
        for i in HEAD_ROW_IDS: Gacc["out"][f"head_row.{i}"] = RG[i] * F32(K_ROW)   # d/dq of row = K_ROW * q
    return st, (Gacc if grad else None)
def _sync_head():
    for i in HEAD_ROW_IDS: HEAD[i] = head_row_w(i).astype(np.float16)
def run(idx, grad):
    _sync_head(); MEM.check("step")
    for attempt in range(8):
        try: return _run_once_c(idx, grad)
        except MemoryError as e_:
            MEM.on_memory_error(f"run(grad={grad}) attempt {attempt + 1}", e_)
    raise MemoryError("v3c: out of memory at the smallest micro-batch / row chunk after 8 attempts - a checkpoint was written")
# ---- v3c: interrupt-safe checkpoint (SIGINT held off while writing; path chosen first; 3 tries; never silent) ----
import signal as _signal
_save_ckpt_v3b = save_ckpt
def save_ckpt(tag, elapsed, is_done):
    pend_int, main = [False], threading.current_thread() is threading.main_thread()
    old = None
    if main:
        def _defer(sig, frm): pend_int[0] = True; log("v3c: Ctrl-C received while a checkpoint is being written - finishing the checkpoint first")
        try: old = _signal.signal(_signal.SIGINT, _defer)
        except Exception: old = None
    try:
        for k_ in range(3):
            try:
                r_ = _save_ckpt_v3b(tag, elapsed, is_done)
                _ckn = sorted(OUT_DIR.glob(f"{CKPT_BASE}*.npz"), key=lambda q: q.stat().st_mtime)
                SIDECAR["last_ckpt"] = _ckn[-1].name if _ckn else None
                sidecar_write("cancelled" if tag == "interrupt" else "failed" if tag == "error" else "running",
                              130 if tag == "interrupt" else 1 if tag == "error" else None, force=True)
                return r_
            except BaseException as e_:
                log(f"v3c: checkpoint ({tag}) try {k_ + 1}/3 failed: {e_!r}"); gc.collect(); time.sleep(1)
        log(f"v3c: checkpoint ({tag}) FAILED 3 times - progress since the last checkpoint is not saved")
    finally:
        if old is not None:
            try: _signal.signal(_signal.SIGINT, old)
            except Exception: pass
        if pend_int[0] and tag not in ("interrupt",): raise KeyboardInterrupt
MEM.phase("train + eval")
# ---- 11. TRAIN (5 h budget, Adam, 30-min checkpoints, interrupt-safe) ----
budget = 0.0 if done else max(0.0, TRAIN_SECONDS - elapsed0)
ev0 = evaluate(HOLD); log(f"held-out before: {fmt(ev0)}")
log(f"train before:    {fmt(evaluate(TRN[:len(HOLD) * 2]))}")
interrupted, t0 = False, time.time()
if budget > 0:
    log(f"training {budget / 60:.1f} min left of {TRAIN_SECONDS / 60:.0f} | LR {LR} | batch {BATCH_SEQ} seqs | blocks {TB} + output_norm")
    Mo = {g: {s: np.zeros_like(P[g][s]) for s in P[g] if g == "out" or s in TRAIN_PARTS} for g in P}
    Vo = {g: {s: np.zeros_like(P[g][s]) for s in P[g] if g == "out" or s in TRAIN_PARTS} for g in P}
    BEST = (score(ev0), {g: {s: w.copy() for s, w in d.items()} for g, d in Mo.items()})
    for g, d in BEST[1].items():
        for s in d: d[s][...] = P[g][s]
    rng, astep, bad, last_ck = np.random.default_rng(1000 + step), 0, 0, time.time()
    try:
        while time.time() - t0 < budget:
            b = rng.choice(TRN, min(BATCH_SEQ, len(TRN)), replace=False)
            st, G = run(b, True); step += 1; astep += 1
            gn = float(np.sqrt(sum(float((gr * gr).sum()) for d in G.values() for gr in d.values())))
            # v3d: global-norm clip and Adam ($\beta_1=0.9$, $\beta_2=0.999$, $\epsilon=10^{-8}$, $\eta$ = LR = 1e-5, step $n$ = astep):
            #   $\|g\|=\sqrt{\sum g^2}$ over ALL trainable tensors (head-row grads included, already $\times K$), $\kappa=\min\!\big(1,\,1/(\|g\|+10^{-12})\big)$, $g\leftarrow\kappa g$;
            #   $m\leftarrow0.9m+0.1g$, $v\leftarrow0.999v+0.001g^2$, $\theta\leftarrow\theta-\eta\,\dfrac{m/(1-0.9^n)}{\sqrt{v/(1-0.999^n)}+10^{-8}}$.
            #   Adam is (up to $\epsilon$) invariant to a constant gradient scale, so for $q_r$ the step is $\approx\eta$ and $\Delta w_r=K\Delta q_r\approx K\eta$:
            #   the head rows move with an effective LR of $10\eta$.
            k_ = min(1.0, CLIP / (gn + 1e-12)); c1, c2 = 1 - 0.9 ** astep, 1 - 0.999 ** astep
            for g, d in G.items():
                for s, gr in d.items():
                    if g != "out" and s not in TRAIN_PARTS: continue
                    gr *= k_; m_, v_ = Mo[g][s], Vo[g][s]
                    m_ *= 0.9; m_ += 0.1 * gr; v_ *= 0.999; v_ += 0.001 * gr * gr
                    P[g][s] -= LR * (m_ / c1) / (np.sqrt(v_ / c2) + 1e-8)
            del G
            if not np.isfinite(st["L"]): raise FloatingPointError(f"non-finite loss at step {step}")
            if step % 10 == 0:
                log(f"step {step} | batch loss {st['L']:.4f} | grad norm {gn:.3f} | {(elapsed0 + time.time() - t0) / 60:.1f}/{TRAIN_SECONDS / 60:.0f} min | RSS {rss_now_mb():.0f} MB")
            if astep % EVAL_EVERY == 0:
                ev = evaluate(HOLD); log(f"held-out @ {step}: {fmt(ev)}")
                if score(ev) > BEST[0]:    # v3: combined metric Q first, loss as tie-break
                    bad = 0
                    for g, d in BEST[1].items():
                        for s in d: d[s][...] = P[g][s]
                    BEST = (score(ev), BEST[1])
                else:
                    bad += 1
                    if bad >= PATIENCE: log(f"early stop: no improvement of (Q, -loss) in {PATIENCE} evals"); break
            if time.time() - last_ck >= CKPT_SECONDS:
                save_ckpt("30min", elapsed0 + time.time() - t0, False); last_ck = time.time()
    except KeyboardInterrupt:
        interrupted = True; log(f"KeyboardInterrupt at step {step} - saving checkpoint")
    except BaseException:
        log(f"error at step {step} - saving checkpoint before re-raising"); save_ckpt("error", elapsed0 + time.time() - t0, False); raise
    elapsed = elapsed0 + time.time() - t0
    if interrupted:
        save_ckpt("interrupt", elapsed, False)
        raise SystemExit("interrupted - progress saved; rerun this cell to resume from the newest checkpoint")
    ev1 = evaluate(HOLD)
    if score(ev1) < BEST[0]:
        for g, d in BEST[1].items():
            for s in d: P[g][s] = d[s]
        log(f"held-out end (Q {combo(ev1):.4f}, loss {ev1['loss']:.4f}) is below best (Q {BEST[0][0]:.4f}, loss {-BEST[0][1]:.4f}) - best weights restored")
    del Mo, Vo, BEST; gc.collect()
    save_ckpt("final", elapsed, True)
else:
    log(f"no training this run (budget left {budget:.0f} s, done={done}) - writing from the current weights")
ev1 = evaluate(HOLD); log(f"held-out after:  {fmt(ev1)}")
log(f"held-out before: Q {combo(ev0):.3f} -> after: Q {combo(ev1):.3f} | loss {ev0['loss']:.4f} -> {ev1['loss']:.4f}")
log(f"train after:     {fmt(evaluate(TRN[:len(HOLD) * 2]))}")
TOUCHED = {pname(g, s): np.ascontiguousarray(P[g][s], F32) for g, s in trainables()}
del HC, HEAD; gc.collect()

MEM.phase("save npz + plan")
# ---- 12. SAVE trained tensors (.npz, next free -vN) ----
_tp = save_npz(next_free(OUT_DIR, TRN_BASE, ".npz"), TOUCHED); _tp_sha = sha256_file(_tp)
log(f"trained tensors {len(TOUCHED)} -> {_tp.name} | {gb(_tp.stat().st_size)} | sha256 {_tp_sha}")

# v3d: Q8_0 per block of 32 values $x\in\mathbb R^{32}$: $d=\max_i|x_i|/127$ (stored as float16), $\tilde v_i=x_i\cdot(1/d)$ ($1/d:=0$ if $d=0$),
#   $q_i=\round(\tilde v_i)\in[-127,127]$ (int8); block = 2 B $d$ + 32 B $q$ = 34 B. Dequantisation: $\hat x_i=\mathrm{f16}(d)\,q_i$.
#   Per-element error $|x_i-\hat x_i|\le d/2$ plus the float16 rounding of $d$.
# ---- 13. Q8_0 (llama.cpp quantize_row_q8_0_ref: d = amax/127 as f16, q = roundf(x/d) int8, 34 B / 32) ----
def quantize_q8_0(x):
    x = np.ascontiguousarray(x, F32).reshape(-1, 32)
    d = np.abs(x).max(1, keepdims=True) / F32(127)
    idv = np.divide(F32(1), d, out=np.zeros_like(d), where=d > 0)
    v = x * idv
    q = (np.sign(v) * np.floor(np.abs(v) + F32(0.5))).astype(np.int8)
    out = np.empty((x.shape[0], 34), np.uint8)
    out[:, :2] = d.astype("<f2").view(np.uint8); out[:, 2:] = q.view(np.uint8)
    return out

# v3b: re-parse the source GGUF header for the KV copy below (the training state is gone by now)
_r2 = GGUFReader(str(SRC), "r"); r.fields.update(_r2.fields); _r2_n = len(_r2.fields); del _r2; gc.collect()
log(f"v3b: re-parsed {_r2_n} source GGUF fields for the new header (RSS {rss_now_mb():.0f} MB)")
# ---- 14. PLAN + HEADER (all KVs copied, then block_count / template / description / alignment set) ----
OUT = next_free(OUT_DIR, OUT_BASE, ".gguf"); TMP = OUT.with_name(OUT.name + ".tmp")
w = GGUFWriter(None, ARCH); w.data_alignment = ALIGN
for key, f_ in r.fields.items():
    if key.startswith("GGUF."): continue
    t0_ = f_.types[0]
    if t0_ == VT.ARRAY:
        sub = f_.types[-1]
        val = GGUFValue([bytes(f_.parts[i]) for i in f_.data], VT.ARRAY, sub) if sub == VT.STRING else GGUFValue(f_.contents(), VT.ARRAY, sub)
    elif t0_ == VT.STRING: val = GGUFValue(bytes(f_.parts[-1]), VT.STRING)
    else: val = GGUFValue(f_.contents(), t0_)
    w.kv_data[0][key] = val
n_kv = len(w.kv_data[0])
DESC = (f"DeepInfer-132L Q8think v3: Qwen3 ChatML </think> + <|im_end|> stop fine-tune of blk.{TB[0]}-{TB[-1]} + output_norm ({step} steps, "
        f"held-out loss {ev0['loss']:.4f} -> {ev1['loss']:.4f}, Q {combo(ev0):.3f} -> {combo(ev1):.3f}); chained from {len(CHAIN)} npz; "
        f"touched 2-D tensors Q8_0, touched 1-D F32, rest passthrough from {SRC.name}")
w.kv_data[0][f"{ARCH}.block_count"] = GGUFValue(NL, VT.UINT32)
w.kv_data[0]["tokenizer.chat_template"] = GGUFValue(QWEN3_TMPL, VT.STRING)
w.kv_data[0]["general.description"] = GGUFValue(DESC, VT.STRING)
w.kv_data[0]["general.alignment"] = GGUFValue(ALIGN, VT.UINT32)
plan, mix = [], Counter()
for t in r.tensors:
    ne = [int(v_) for v_ in t.shape]
    if t.name in TOUCHED:
        arr = TOUCHED[t.name]
        if arr.size != int(t.n_elements): raise RuntimeError(f"{t.name}: trained size {arr.size} != {int(t.n_elements)}")
        if arr.ndim == 2 and ne[0] % 32 == 0:
            if list(arr.shape) != ne[::-1]: raise RuntimeError(f"{t.name}: trained shape {arr.shape} vs {ne[::-1]}")
            qt, nb, mode = QT.Q8_0, arr.size // 32 * 34, "q8"
        else: qt, nb, mode = QT.F32, arr.size * 4, "f32"
    else: qt, nb, mode = t.tensor_type, int(t.n_bytes), "pass"
    mix[f"{qt.name}({mode})"] += 1
    w.add_tensor_info(t.name, ne[::-1], np.float32, nb, raw_dtype=qt)
    plan.append((t, mode, qt, nb))
hbuf = io.BytesIO(); w.fout, w.state = [hbuf], WriterState.EMPTY
w.write_header_to_file(); w.write_kv_data_to_file(); w.write_ti_data_to_file()
hdr = hbuf.getvalue(); w.fout = None; del hbuf
EXPECTED = pad(len(hdr)) + sum(pad(nb) for _, _, _, nb in plan)
# v3c: output.weight keeps its type/size; only the trained head rows are re-encoded in place when the tensor is streamed
if HEAD_ROW_IDS:
    plan = [(t_, "headrows" if t_.name == HEAD_NAME else m_, q_, b_) for t_, m_, q_, b_ in plan]
    HEAD_ROW_W = {i: np.ascontiguousarray(head_row_w(i), F32) for i in HEAD_ROW_IDS}
    log(f"v3c: {HEAD_NAME} ({_hq.name}) written with rows {HEAD_ROW_IDS} re-encoded, every other row byte-identical")
def _row_bytes(i):
    w_ = HEAD_ROW_W[i]
    if _hq == QT.Q8_0: return quantize_q8_0(w_.reshape(1, -1)).tobytes()
    if _hq == QT.F16: return w_.astype("<f2").tobytes()
    return w_.astype("<f4").tobytes()
log(f"plan {OUT.name}: {n_kv} KVs | {len(plan)} tensors | mix {dict(mix)} | expected {gb(EXPECTED)} (source {gb(SRC.stat().st_size)})")
_free = shutil.disk_usage(OUT_DIR).free
if _free < EXPECTED + 256 * 2 ** 20: raise OSError(f"free disk {gb(_free)} < {gb(EXPECTED)} + 256 MiB - nothing written")

# v3b: the v3 sections 15-16 below are kept VERBATIM inside this inert string literal (they mmap the whole 4.3 GB source and are replaced
#   by the streaming versions after it); nothing in the literal is executed.
_V3_SECTIONS_15_16_DISABLED = r'''
# ---- 15. STREAM WRITE (.tmp; passthrough = raw source bytes) ----
with open(SRC, "rb") as fi, mmap.mmap(fi.fileno(), 0, access=mmap.ACCESS_READ) as mm, open(TMP, "xb") as fo:
    mv = memoryview(mm)
    fo.write(hdr); fo.write(b"\0" * (pad(len(hdr)) - len(hdr)))
    for n_, (t, mode, qt, nb) in enumerate(plan):
        start = fo.tell()
        if mode == "pass":
            o0 = int(t.data_offset)
            for c0 in range(0, nb, 1 << 26): fo.write(mv[o0 + c0:o0 + min(nb, c0 + (1 << 26))])
        elif mode == "q8":
            arr = TOUCHED[t.name]
            for a0 in range(0, arr.shape[0], 256): fo.write(quantize_q8_0(arr[a0:a0 + 256]).tobytes())
        else: fo.write(TOUCHED[t.name].astype("<f4").tobytes())
        if fo.tell() - start != nb: raise RuntimeError(f"{t.name}: wrote {fo.tell() - start} B, planned {nb} - {TMP.name} kept")
        fo.write(b"\0" * (pad(nb) - nb))
        if (n_ + 1) % 250 == 0 or n_ + 1 == len(plan):
            drop_pages(r); log(f"written {n_ + 1}/{len(plan)} tensors | peak RSS {peak_rss_mb():.1f} MB")
    del mv
    fsync_safe(fo)
    if fo.tell() != EXPECTED: raise RuntimeError(f"size {fo.tell()} != expected {EXPECTED} - {TMP.name} kept")

# ---- 16. VERIFY the .tmp, then os.replace ----
rv = GGUFReader(str(TMP), "r")
VT_ = {t.name: t for t in rv.tensors}
_nl = int(rv.fields[f"{ARCH}.block_count"].contents()); _nb = len({int(n.split(".")[1]) for n in VT_ if n.startswith("blk.")})
if (_nl, _nb) != (NL, NL) or NL != EXPECT_BLOCKS: raise RuntimeError(f"layers {_nl}/{_nb} != {EXPECT_BLOCKS} - {TMP.name} kept")
if len(VT_) != len(ST): raise RuntimeError(f"tensor count {len(VT_)} != {len(ST)} - {TMP.name} kept")
if str(rv.fields["tokenizer.chat_template"].contents()) != QWEN3_TMPL: raise RuntimeError(f"chat template mismatch - {TMP.name} kept")
min_cos, worst_rr, n_q8, n_f32, n_pass = 1.0, 0.0, 0, 0, 0
for n_, (t, mode, qt, nb) in enumerate(plan):
    tv = VT_[t.name]
    if tv.tensor_type != qt: raise RuntimeError(f"{t.name}: type {tv.tensor_type.name} != {qt.name}")
    if mode == "q8":
        ref = TOUCHED[t.name]; se = sr = sq = dot = 0.0
        for a0 in range(0, ref.shape[0], 256):
            a_ = ref[a0:a0 + 256].astype(np.float64)
            b_ = dequantize(np.ascontiguousarray(tv.data[a0:a0 + 256]), QT.Q8_0).astype(np.float64).reshape(a_.shape)
            se += float(((a_ - b_) ** 2).sum()); sr += float((a_ * a_).sum()); sq += float((b_ * b_).sum()); dot += float((a_ * b_).sum())
        rr_, cs_ = np.sqrt(se / (sr + 1e-30)), dot / (np.sqrt(sr * sq) + 1e-30)
        min_cos, worst_rr = min(min_cos, cs_), max(worst_rr, rr_); n_q8 += 1
        if not (rr_ < 0.01 and cs_ > 0.9999): raise RuntimeError(f"{t.name}: Q8_0 rel-RMSE {rr_:.5f} cos {cs_:.6f} - {TMP.name} kept")
    elif mode == "f32":
        if not np.array_equal(np.asarray(tv.data, F32).reshape(-1), TOUCHED[t.name].reshape(-1)): raise RuntimeError(f"{t.name}: F32 mismatch")
        n_f32 += 1
    elif n_ % 25 == 0 or n_ == len(plan) - 1:
        if bytes(np.asarray(tv.data).view(np.uint8).reshape(-1)[:nb]) != bytes(np.asarray(t.data).view(np.uint8).reshape(-1)[:nb]):
            raise RuntimeError(f"{t.name}: passthrough bytes differ - {TMP.name} kept")
        n_pass += 1; drop_pages(rv); drop_pages(r)
del rv, VT_; gc.collect()
'''
# ---- v3b 15. STREAM WRITE (pread -> write; fsync + fadvise(DONTNEED) on source and .tmp every WRITE_SYNC_MB; MemoryError -> retry the tensor smaller) ----
MEM.phase("write GGUF")
WRITE_SYNC_MB = int(os.environ.get("DI_WRITE_SYNC_MB", "256"))
def _write_tensor(fi, fo, t, mode, nb):
    if mode == "pass":
        o0, ch = int(t.data_offset), max(1 << 20, (1 << 24) >> MEM.level)
        buf = bytearray(min(nb, ch)); mvb = memoryview(buf)
        for c0 in range(0, nb, ch):
            n_ = min(ch, nb - c0); fi.seek(o0 + c0); got = 0
            while got < n_:
                k_ = fi.readinto(mvb[got:n_])
                if not k_: raise OSError(f"{t.name}: short read at {o0 + c0 + got}")
                got += k_
            fo.write(mvb[:n_])
        del mvb, buf
    elif mode == "q8":
        arr, step_ = TOUCHED[t.name], max(8, 256 >> MEM.level)
        for a0 in range(0, arr.shape[0], step_): fo.write(quantize_q8_0(arr[a0:a0 + step_]).tobytes())
    else: fo.write(TOUCHED[t.name].astype("<f4").tobytes())
_write_tensor_v3b = _write_tensor
def _write_tensor(fi, fo, t, mode, nb):   # v3c: "headrows" = passthrough + the trained rows re-encoded at their byte offsets
    if mode != "headrows": return _write_tensor_v3b(fi, fo, t, mode, nb)
    start = fo.tell(); _write_tensor_v3b(fi, fo, t, "pass", nb); rb = nb // NV
    for i in HEAD_ROW_IDS:
        b_ = _row_bytes(i)
        if len(b_) != rb: raise RuntimeError(f"{t.name}: row {i} encodes to {len(b_)} B, expected {rb}")
        fo.seek(start + i * rb); fo.write(b_)
    fo.seek(start + nb)
with open(SRC, "rb", buffering=0) as fi, open(TMP, "xb") as fo:
    fo.write(hdr); fo.write(b"\0" * (pad(len(hdr)) - len(hdr))); since_sync = 0
    for n_, (t, mode, qt, nb) in enumerate(plan):
        start = fo.tell()
        for attempt in range(8):
            try: _write_tensor(fi, fo, t, mode, nb); break
            except MemoryError as e_:
                MEM.on_memory_error(f"write {t.name}", e_); fo.flush(); fo.seek(start); fo.truncate()
        else: raise MemoryError(f"{t.name}: out of memory while writing after 8 attempts - {TMP.name} kept")
        if fo.tell() - start != nb: raise RuntimeError(f"{t.name}: wrote {fo.tell() - start} B, planned {nb} - {TMP.name} kept")
        fo.write(b"\0" * (pad(nb) - nb)); since_sync += pad(nb)
        if since_sync >= WRITE_SYNC_MB * 1048576 or n_ + 1 == len(plan):
            fsync_safe(fo); drop_file_cache(SRC, TMP); drop_pages(r); since_sync = 0; MEM.check("write")
        if (n_ + 1) % 250 == 0 or n_ + 1 == len(plan): log(f"written {n_ + 1}/{len(plan)} tensors | RSS {rss_now_mb():.0f} MB | peak RSS {peak_rss_mb():.1f} MB")
    fsync_safe(fo)
    if fo.tell() != EXPECTED: raise RuntimeError(f"size {fo.tell()} != expected {EXPECTED} - {TMP.name} kept")
drop_file_cache(SRC, TMP)

# ---- v3b 16. VERIFY the .tmp, then os.replace (same checks as v3; chunked passthrough compare, page cache dropped as it goes) ----
MEM.phase("verify GGUF")
_nf = len(r.fields); r.fields.clear(); gc.collect()   # v3b: the source KV/vocab field views are dead weight now (header is written); a 2nd reader of the output re-parses its own
log(f"v3b: released {_nf} source GGUF field views before verify (RSS {rss_now_mb():.0f} MB)")
rv = GGUFReader(str(TMP), "r")
VT_ = {t.name: t for t in rv.tensors}
_nl = int(rv.fields[f"{ARCH}.block_count"].contents()); _nb = len({int(n.split(".")[1]) for n in VT_ if n.startswith("blk.")})
if (_nl, _nb) != (NL, NL) or NL != EXPECT_BLOCKS: raise RuntimeError(f"layers {_nl}/{_nb} != {EXPECT_BLOCKS} - {TMP.name} kept")
if len(VT_) != len(ST): raise RuntimeError(f"tensor count {len(VT_)} != {len(ST)} - {TMP.name} kept")
if str(rv.fields["tokenizer.chat_template"].contents()) != QWEN3_TMPL: raise RuntimeError(f"chat template mismatch - {TMP.name} kept")
min_cos, worst_rr, n_q8, n_f32, n_pass = 1.0, 0.0, 0, 0, 0
for n_, (t, mode, qt, nb) in enumerate(plan):
    tv = VT_[t.name]
    if tv.tensor_type != qt: raise RuntimeError(f"{t.name}: type {tv.tensor_type.name} != {qt.name}")
    if mode == "headrows":   # v3c: trained rows round-trip, all other rows byte-identical (chunked)
        va_, vb_, rb = np.asarray(tv.data).view(np.uint8).reshape(-1)[:nb], np.asarray(t.data).view(np.uint8).reshape(-1)[:nb], nb // NV
        cut_ = sorted(HEAD_ROW_IDS); s0_ = 0
        for i in cut_ + [NV]:
            for c0 in range(s0_ * rb, i * rb, 1 << 24):
                c1 = min(i * rb, c0 + (1 << 24))
                if not np.array_equal(va_[c0:c1], vb_[c0:c1]): raise RuntimeError(f"{t.name}: untrained rows differ - {TMP.name} kept")
            s0_ = i + 1
        for i in cut_:
            got = dequantize(np.ascontiguousarray(tv.data[i:i + 1]), qt).astype(np.float64).reshape(-1); ref = HEAD_ROW_W[i].astype(np.float64)
            # v3d: head-row verify: $\cos(\hat w_r,w_r)=\langle\hat w_r,w_r\rangle/(\|\hat w_r\|\|w_r\|+10^{-30})$ must be $\ge0.9999$ (code threshold);
            #   the real-GGUF box run measured $\ge0.999985$. Other rows: byte-identical. Trained 2-D tensors: rel-RMSE $<0.01$ and cos $>0.9999$.
            cs_ = got @ ref / (np.linalg.norm(got) * np.linalg.norm(ref) + 1e-30)
            if cs_ < 0.9999: raise RuntimeError(f"{t.name}: row {i} cos {cs_:.6f} - {TMP.name} kept")
            min_cos = min(min_cos, cs_)
        log(f"v3c: {t.name} rows {cut_} verified (cos >= {min_cos:.6f}), {NV - len(cut_)} other rows byte-identical"); del va_, vb_
        continue
    if mode == "q8":
        ref = TOUCHED[t.name]; se = sr = sq = dot = 0.0
        for a0 in range(0, ref.shape[0], 256):
            a_ = ref[a0:a0 + 256].astype(np.float64)
            b_ = dequantize(np.ascontiguousarray(tv.data[a0:a0 + 256]), QT.Q8_0).astype(np.float64).reshape(a_.shape)
            se += float(((a_ - b_) ** 2).sum()); sr += float((a_ * a_).sum()); sq += float((b_ * b_).sum()); dot += float((a_ * b_).sum())
        rr_, cs_ = np.sqrt(se / (sr + 1e-30)), dot / (np.sqrt(sr * sq) + 1e-30)
        min_cos, worst_rr = min(min_cos, cs_), max(worst_rr, rr_); n_q8 += 1
        if not (rr_ < 0.01 and cs_ > 0.9999): raise RuntimeError(f"{t.name}: Q8_0 rel-RMSE {rr_:.5f} cos {cs_:.6f} - {TMP.name} kept")
    elif mode == "f32":
        if not np.array_equal(np.asarray(tv.data, F32).reshape(-1), TOUCHED[t.name].reshape(-1)): raise RuntimeError(f"{t.name}: F32 mismatch")
        n_f32 += 1
    elif n_ % 25 == 0 or n_ == len(plan) - 1:
        va_, vb_ = np.asarray(tv.data).view(np.uint8).reshape(-1)[:nb], np.asarray(t.data).view(np.uint8).reshape(-1)[:nb]
        for c0 in range(0, nb, 1 << 24):
            if not np.array_equal(va_[c0:c0 + (1 << 24)], vb_[c0:c0 + (1 << 24)]): raise RuntimeError(f"{t.name}: passthrough bytes differ - {TMP.name} kept")
        n_pass += 1; del va_, vb_
    if n_ % 8 == 0: drop_pages(rv); drop_pages(r)
    if n_ % 64 == 0: drop_file_cache(SRC, TMP); MEM.check("verify")
del rv, VT_; gc.collect(); drop_file_cache(SRC, TMP)
os.replace(TMP, OUT)
_sha = sha256_file(OUT)
log(f"[VERIFIED PASS] {OUT.name} ({gb(OUT.stat().st_size)})")
log(f"Layers: {NL}L | Q8_0 round-trip checked: {n_q8} tensors | min_cos={min_cos:.6f} | worst_rel_rmse={worst_rr:.6f} | "
    f"F32 exact: {n_f32} | passthrough sampled byte-identical: {n_pass}")
log(f"Peak RSS: {peak_rss_mb():.1f} MB | sha256: {_sha} | total {(time.time() - T_START) / 60:.1f} min")
log(f"source {SRC.name} untouched. Next: load {OUT.name} in tandem/PocketPal and ask 'What is 6*7?' (kept out of training)")
# v3: chain record next to the GGUF (what it was built from); next free name, .tmp then os.replace
_rec = {"cell": "cell_q8think_qwen3_v3", "gguf": OUT.name, "gguf_sha256": _sha, "gguf_bytes": OUT.stat().st_size, "source": SRC.name,
        "trained_npz": _tp.name, "trained_npz_sha256": _tp_sha, "chain": [{k_: c_[k_] for k_ in ("role", "name", "sha256", "bytes", "applied")} for c_ in CHAIN],
        "frozen_overlay_tensors": len(FROZEN_OVR), "steps": step, "train_seconds_budget": TRAIN_SECONDS, "n_train": N_TRAIN,
        "weights": {"im_end": IM_W, "close": CLOSE_W, "open": OPEN_W}, "held_out_before": ev0, "held_out_after": ev1,
        "combined_Q": {"before": combo(ev0), "after": combo(ev1)}, "created": datetime.now().astimezone().isoformat(timespec="seconds")}
_cj = next_free(OUT_DIR, OUT.stem + ".chain", ".json"); _cjt = _cj.with_name(_cj.name + ".tmp")
with open(_cjt, "x") as fo_: json.dump(_rec, fo_, indent=1, default=float); fsync_safe(fo_)
os.replace(_cjt, _cj); log(f"chain record -> {_cj.name}")
MEM.phase("done")
# v3b: memory record added to the chain json written above (v3 wrote it; this only adds a "v3b" key, atomically)
try:
    _rj = json.load(open(_cj)); _rj["v3b"] = {"cell": "cell_q8think_qwen3_v3b", "mem_ceiling_mb": MEM.ceil, "final_level": MEM.level, "events": MEM.n_events,
                                              "emergency_ckpts": MEM.n_ck, "peak_rss_mb_per_phase": {k_: v_["rss_peak_mb"] for k_, v_ in MEM.peaks.items()}}
    _cjt2 = _cj.with_name(_cj.name + ".tmp"); open(_cjt2, "w").write(json.dumps(_rj, indent=1, default=float)); os.replace(_cjt2, _cj)
except Exception as e_: log(f"v3b: could not add the memory record to {_cj.name}: {e_!r}")
log("[mem] peak RSS per phase: " + " | ".join(f"{k_}: {v_['rss_peak_mb']:.0f} MB" for k_, v_ in MEM.peaks.items()) +
    f" | ceiling {MEM.ceil:.0f} MB | final level {MEM.level} | downshifts/events {MEM.n_events} | emergency checkpoints {MEM.n_ck}")
sidecar_write("completed", 0, force=True); log(f"v3c: liveness sidecar settled completed: {SIDECAR['path']}")
# v3d: notes only, not used by the code: no number-theory claims are made here (e.g. the Lindelöf hypothesis is unproven).
print("DI132L_Q8THINK_QWEN3_OK")

# v3 end note: derived from cell_q8think_qwen3_v2; v3 changes are marked "v3:"; v2 file untouched.
# v3b end note: derived from cell_q8think_qwen3_v3 (untouched); v3b changes are marked "v3b:" / in the v3b blocks; v3 lines are all kept.
# v3c end note: derived from cell_q8think_qwen3_v3b (untouched); v3c additions are marked "v3c:".
# ---- v3d: KaTeX macros for the comment notation above (append-only; data only) + read-only self-check ----
KATEX_MACROS = {
    r"\RMS": r"\operatorname{RMS}",
    r"\softmax": r"\operatorname{softmax}",
    r"\LSE": r"\operatorname{LSE}",
    r"\silu": r"\operatorname{SiLU}",
    r"\round": r"\operatorname{round}",
}
def _v3d_selfcheck():
    """Checks the formulas the comments state against this cell's own functions on small random data; prints, changes nothing."""
    rs = np.random.default_rng(7); out = []
    x = rs.normal(0, 1, (4, 32)).astype(F32); qb = quantize_q8_0(x)
    d_ = qb[:, :2].copy().view("<f2").astype(F32).reshape(-1, 1); q_ = qb[:, 2:].view(np.int8).astype(F32)
    out.append(("Q8_0 d=max|x|/127, |x-dq|<=d/2(+f16)", bool(np.allclose(d_[:, 0], (np.abs(x).max(1) / 127).astype(np.float16).astype(F32))
                and np.all(np.abs(x - d_ * q_) <= d_ * 0.5 + 1e-3 * np.abs(x).max()))))
    z = rs.normal(0, 3, 50000); m, s = -np.inf, 0.0
    for a0 in range(0, len(z), 16384):
        c = z[a0:a0 + 16384]; nm = max(m, c.max()); s = s * np.exp(m - nm) + np.exp(c - nm).sum(); m = nm
    out.append(("online LSE == LSE", bool(abs((m + np.log(s)) - (z.max() + np.log(np.exp(z - z.max()).sum()))) < 1e-9)))
    v = rs.normal(0, 1, (3, 16)).astype(F32); n_, r_ = rms(v)
    out.append(("RMSNorm n=x/RMS(x)", bool(np.allclose(n_, v / np.sqrt((v * v).mean(-1, keepdims=True) + EPS), rtol=1e-5))))
    out.append(("thresholds 0.85/0.95, im_end x8, close x2, open x2", (MEM_WARN, MEM_HARD, IM_W, CLOSE_W, OPEN_W) == (0.85, 0.95, 8.0, 2.0, 2.0)))
    print("v3d self-check: " + " | ".join(f"{k}: {'ok' if v_ else 'MISMATCH'}" for k, v_ in out) + f" | macros {sorted(KATEX_MACROS)}", flush=True)
    return all(v_ for _, v_ in out)
_v3d_selfcheck()

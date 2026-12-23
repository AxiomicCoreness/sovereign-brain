# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 3. Load the completed DeepInfer 198L GGUF for FP16 LoRA
#    Uses the artifact produced by the first notebook, not Qwen 1.5B.
#    Provenance (per model owner): H3/MiniMax capabilities are baked into
#    early layers of the historical stack; this cell uses the existing GGUF.
#    The GGUF stays quantized on disk; Transformers dequantizes it to FP16 here.
# ============================================================
# Ensure the GGUF reader is present in this kernel before importing it.
import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers>=4.56,<5", "peft>=0.14,<0.18", "accelerate>=0.34", "safetensors", "sentencepiece", "gguf"], check=False)
from gguf import GGUFReader
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model, PeftModel

try:
    import peft.import_utils as _piu
    _piu._torchao_available = False
except Exception as _exc:
    print(f"[warn] could not disable torchao probe: {_exc}")

WORK = Path(globals().get("WORK") or os.environ.get("WORK") or "/work")

# The first notebook publishes /datasets/models/DeepInfer-198L.gguf and
# exposes /work/DeepInfer-198L.gguf as a download alias. Override if mounted elsewhere.
_configured_gguf = os.environ.get("DEEPINFER_GGUF")
if _configured_gguf:
    GGUF_PATH = Path(_configured_gguf).expanduser()
    if not GGUF_PATH.is_file():
        raise FileNotFoundError(f"DEEPINFER_GGUF does not point to a file: {GGUF_PATH}")
else:
    _gguf_candidates = [
        Path("/work/DeepInfer-198L.gguf"),
        Path("/work/out/DeepInfer-198L.gguf"),
        Path("/datasets/DeepInfer-198L.gguf"),
        Path("/datasets/models/DeepInfer-198L.gguf"),
        Path("/datasets/_deepnote_work/out/DeepInfer-198L.gguf"),
        Path("/datasets/_deepnote_work/DeepInfer-198L.gguf/DeepInfer-198L.gguf"),
        Path("/datasets/_deepnote_work/DeepInfer-198L.gguf/DeepInfer-198L.gguf"),
        Path("/work/out/DeepInfer-132L.gguf"),
        
    ]
    GGUF_PATH = next((p for p in _gguf_candidates if p.is_file()), None)
    if GGUF_PATH is None:
        raise FileNotFoundError(
            "DeepInfer 198L GGUF not found. Set DEEPINFER_GGUF to the produced file; "
            "checked: " + ", ".join(str(p) for p in _gguf_candidates)
        )
GGUF_PATH = GGUF_PATH.resolve()

# Validate the actual artifact before attempting a heavyweight model load.
_reader = GGUFReader(str(GGUF_PATH))
_arch_value = _reader.fields["general.architecture"].contents()
GGUF_ARCH = _arch_value.decode() if isinstance(_arch_value, (bytes, bytearray)) else str(_arch_value)
_block_key = f"{GGUF_ARCH}.block_count"
if _block_key not in _reader.fields:
    raise ValueError(f"GGUF is missing {_block_key}: {GGUF_PATH}")
GGUF_BLOCKS = int(_reader.fields[_block_key].contents())
if GGUF_BLOCKS != 198:
    raise ValueError(f"Expected the produced 198-layer GGUF; found {GGUF_BLOCKS} layers in {GGUF_PATH}")
GGUF_PARAMS = sum(int(tensor.n_elements) for tensor in _reader.tensors)
print(f"GGUF: {GGUF_PATH} | architecture {GGUF_ARCH} | {GGUF_BLOCKS} layers | {GGUF_PARAMS:,} parameters")
del _reader

# Transformers needs the matching architecture config and tokenizer metadata alongside
# the GGUF. These are metadata/tokenizer files, not a separate source-weight checkpoint.
_config_override = os.environ.get("DEEPINFER_CONFIG_DIR")
if _config_override:
    _config_candidates = [Path(_config_override).expanduser()]
else:
    _config_candidates = [
        Path("/datasets/_deepnote_work"),
        GGUF_PATH.parent,
        Path("/work"),
        Path("/work/out"),
        Path("/datasets"),
        Path("/datasets/models"),
        
    ]

def _has_model_metadata(path):
    path = Path(path)
    tokenizer_files = ("tokenizer.json", "tokenizer.model", "vocab.json", "sentencepiece.bpe.model")
    return (path / "config.json").is_file() and any((path / name).is_file() for name in tokenizer_files)

MODEL_CONFIG_DIR = next((p.resolve() for p in _config_candidates if _has_model_metadata(p)), None)
if MODEL_CONFIG_DIR is None:
    raise FileNotFoundError(
        "Found the 198L GGUF, but not its matching config.json/tokenizer files. "
        "Set DEEPINFER_CONFIG_DIR to the config/tokenizer directory used by the first notebook."
    )
print(f"Model config/tokenizer directory: {MODEL_CONFIG_DIR}")

hf_config = AutoConfig.from_pretrained(str(MODEL_CONFIG_DIR), trust_remote_code=True)
_layer_configs = [hf_config]
if getattr(hf_config, "text_config", None) is not None:
    _layer_configs.append(hf_config.text_config)
_layer_field = None
for _cfg in _layer_configs:
    for _name in ("num_hidden_layers", "n_layer", "num_layers"):
        if hasattr(_cfg, _name):
            setattr(_cfg, _name, GGUF_BLOCKS)
            _layer_field = _name
            break
    if _layer_field:
        break
if _layer_field is None:
    raise ValueError(
        f"Could not set the 198-layer count on config type {type(hf_config).__name__}; "
        "inspect the matching config before loading."
    )

BASE_MODEL = f"DeepInfer-198L GGUF ({GGUF_PATH})"
USE_4BIT = False
compute_dtype = torch.float16
print(f"GGUF load dtype: {compute_dtype} (NF4/bitsandbytes disabled)")

if not torch.cuda.is_available():
    raise RuntimeError(
        "DeepInfer 198L FP16 LoRA requires a CUDA GPU with sufficient VRAM. "
        "This cell will not try to expand the 9.73B-parameter GGUF in CPU RAM."
    )
_cap = torch.cuda.get_device_capability(0)
free_vram, total_vram = (v / 1e9 for v in torch.cuda.mem_get_info())
print(f"GPU: {torch.cuda.get_device_name(0)} (sm_{_cap[0]}{_cap[1]}) | VRAM {free_vram:.1f}/{total_vram:.1f} GB")

print("Loading tokenizer...")
tok = AutoTokenizer.from_pretrained(str(MODEL_CONFIG_DIR), trust_remote_code=True)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
tok.padding_side = "right"

print("Loading DeepInfer 198L GGUF and dequantizing to FP16...")
model = AutoModelForCausalLM.from_pretrained(
    str(MODEL_CONFIG_DIR),
    gguf_file=str(GGUF_PATH),
    config=hf_config,
    torch_dtype=torch.float16,
    trust_remote_code=True,
    low_cpu_mem_usage=True,
    device_map="auto",
)
model.config.use_cache = False
_loaded_layers = getattr(model.config, "num_hidden_layers", None)
if _loaded_layers is not None and int(_loaded_layers) != 198:
    raise ValueError(f"Loaded model config reports {_loaded_layers} layers, expected 198.")
model.enable_input_require_grads()
model.gradient_checkpointing_enable()

print("Applying LoRA config...")
lora_config = LoraConfig(
    r=16, lora_alpha=32, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"],
)

LOAD_EXISTING_ADAPTER = False
adapter_dir = None
if LOAD_EXISTING_ADAPTER and "SEARCH_ROOTS" in globals():
    for _root in SEARCH_ROOTS:
        _hits = sorted(_root.rglob("adapter_model.safetensors"))
        if _hits:
            adapter_dir = _hits[0].parent
            break

if adapter_dir:
    print(f"Resuming from adapter: {adapter_dir}")
    model = PeftModel.from_pretrained(model, str(adapter_dir), is_trainable=True)
else:
    model = get_peft_model(model, lora_config)

model.print_trainable_parameters()

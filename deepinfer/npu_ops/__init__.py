# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

from deepinfer.npu_ops.patch_imports import patch_imports

patch_imports(
    {
        "deepinfer.npu_ops.deep_select": {
            "deep_select.interface": "topk",
        },
        "deepinfer.npu_ops.vit_attn": {
            "flash_attn.cute.interface": "_flash_attn_fwd",
        },
    }
)

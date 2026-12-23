<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# DeepInfer Dockerfile location

There is **no** root `Dockerfile.deepinfer`. The build file is:

```
argocd/Dockerfile.deepinfer
```

Kaniko jobs must pass `--dockerfile=argocd/Dockerfile.deepinfer`.
Do not add a root copy unless Kaniko tooling cannot accept a nested path;
a symlink is optional and not required for this patch.

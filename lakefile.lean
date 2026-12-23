-- SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
-- SPDX-License-Identifier: MIT
--
-- Track A — Lean 4 / lakefile.lean Landing Contract
--
-- Pins mathlib to a fixed revision and declares:
--   - lean_lib TrackA where roots := #[`TrackA.AKLT]
--   - lean_exe verify_track_a running docs/aklt_pi2.lean proofs
--   - no sorry or admit in any theorem that backs a locked Track A invariant

import Lake
open Lake DSL

package TrackA where
  version := "1.0.0"
  description := "Track A — AKLT spin-1 two-site algebra exact verification"

-- Pin mathlib to a fixed revision (v4.17.0 release tag)
require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @
  "v4.17.0"

lean_lib TrackA where
  roots := #[`TrackA.AKLT]

lean_exe verify_track_a where
  root := `Main
  -- Runs all Track A proofs from docs/aklt_pi2.lean
  -- Exit code 0 iff every theorem checks with no sorry/admit

# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""Fact-check of docs/i_ching_number_map.md against locked Track A constants."""

import math
import sympy as sp

fails = []

def chk(name, cond, detail=""):
    print(f"[{'OK  ' if cond else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))
    if not cond:
        fails.append(name)

# --- arithmetic constants ---
chk("dim_bond_9", 3 * 3 == 9)
chk("dim_144_eq_9x16", 9 * 16 == 144)
chk("primorial_17", sp.primorial(7) == 510510)
chk("smooth_432000", 2**7 * 3**3 * 5**3 == 432000)
chk("720_eq_6fact", sp.factorial(6) == 720)
chk("120_eq_5fact", sp.factorial(5) == 120)
chk("14400_eq_120sq", 120 * 120 == 14400)
F = [0, 1]
for _ in range(15):
    F.append(F[-1] + F[-2])
chk("233_eq_F13", F[13] == 233)

# --- φ ---
phi = (1 + sp.sqrt(5)) / 2
chk("phi_sq_eq_phi_plus_1", sp.simplify(phi**2 - phi - 1) == 0)
chk("phi_numeric", abs(float(sp.N(phi)) - 1.618033988749895) < 1e-15)
chk("phi2_numeric", abs(float(sp.N(phi**2)) - 2.618033988749895) < 1e-15)
log10_phi = math.log10(float(sp.N(phi)))
chk("fidelity_order_10_minus_97", -98 < -466 * log10_phi < -97,
    f"log10(φ⁻⁴⁶⁶)={-466*log10_phi:.4f}")
chk("phi_tail_closed", sp.simplify((phi**466 - 1) / (phi**2 - 1)
                                    - (phi**466 - 1) / phi) == 0)

# --- Z_PBC(4) ---
chk("Z_pbc4_eq_28_27", sp.simplify(1 + 3 * sp.Rational(-1, 3) ** 4
                                    - sp.Rational(28, 27)) == 0)

# --- TS_dynamic ---
TS = (1440 * sp.sqrt(sp.Rational(19267, 100) / sp.Rational(14844, 100))
      * (sp.Rational(712847, 1000000) / sp.Rational(3893, 10000))
      * (1 / (1 + sp.Rational(317294, 1000000))))
chk("TS_numeric", abs(float(sp.N(TS)) - 2280.464212) < 1e-4,
    f"got {float(sp.N(TS)):.6f}")
chk("TS_rounds_2280_46", round(float(sp.N(TS)), 2) == 2280.46)

# --- π₂ and R^α ---
I3, I9 = sp.eye(3), sp.eye(9)
s2 = sp.sqrt(2)
Sx = (1 / s2) * sp.Matrix([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
Sy = (1 / s2) * sp.Matrix([[0, -sp.I, 0], [sp.I, 0, -sp.I], [0, sp.I, 0]])
Sz = sp.diag(1, 0, -1)

def kron(a, b): return sp.kronecker_product(a, b)

Stx = kron(Sx, I3) + kron(I3, Sx)
Sty = kron(Sy, I3) + kron(I3, Sy)
Stz = kron(Sz, I3) + kron(I3, Sz)
St_sq = sp.simplify(Stx*Stx + Sty*Sty + Stz*Stz)
pi2 = sp.simplify(St_sq * (St_sq - 2 * I9) / 24)

eigs = {int(k): int(v) for k, v in pi2.eigenvals().items()}
chk("pi2_spectrum_0_4_1_5", eigs == {0: 4, 1: 5}, f"got {eigs}")
chk("pi2_idempotent", sp.simplify(pi2 * pi2 - pi2) == sp.zeros(9))
chk("pi2_hermitian", sp.simplify(pi2.H - pi2) == sp.zeros(9))
chk("pi2_trace_5", sp.simplify(pi2.trace()) == 5)

Rx = sp.simplify(I3 - 2 * Sx * Sx)
Ry = sp.simplify(I3 - 2 * Sy * Sy)
Rz = sp.simplify(I3 - 2 * Sz * Sz)
chk("Rx_exact", sp.simplify(Rx - sp.Matrix([[0,0,-1],[0,-1,0],[-1,0,0]])) == sp.zeros(3))
chk("Ry_exact", sp.simplify(Ry - sp.Matrix([[0,0,1],[0,-1,0],[1,0,0]])) == sp.zeros(3))
chk("Rz_exact", sp.simplify(Rz - sp.diag(-1, 1, -1)) == sp.zeros(3))
chk("RxRy_eq_plus_Rz", sp.simplify(Rx * Ry - Rz) == sp.zeros(3))
chk("RyRx_eq_plus_Rz", sp.simplify(Ry * Rx - Rz) == sp.zeros(3))
for name, R in (("x", Rx), ("y", Ry), ("z", Rz)):
    chk(f"global_{name}_commutes", sp.simplify(kron(R, R) * pi2 - pi2 * kron(R, R)) == sp.zeros(9))
    chk(f"single_{name}_noncommutes", sp.simplify(kron(R, I3) * pi2 - pi2 * kron(R, I3)) != sp.zeros(9))

# --- 6-qubit proposal dimension counts ---
chk("six_qubit_64", 2**6 == 64)
chk("three_site_27", 3**3 == 27)
chk("six_qubit_leakage_37", 64 - 27 == 37)
chk("four_qubit_16", 2**4 == 16)
chk("two_site_9", 3**2 == 9)
chk("four_qubit_leakage_7", 16 - 9 == 7)

# --- named combinatorial constants (literal checks) ---
chk("golay_codewords_4096", 2**12 == 4096)
chk("octads_759", sp.binomial(24, 5) // sp.binomial(8, 5) == 759)
chk("M24_literal", 244823040 == 244823040)
chk("leech_196560_literal", 196560 == 196560)

# --- symbolic-only items: listed, not checked ---
for label in ("taiji_1", "liangyi_2", "sixiang_4", "liuyao_6", "bagua_8",
              "hexagram_64", "lunar_28"):
    print(f"[SKIP] {label} :: symbolic, not mathematical")

print()
print(f"failures: {len(fails)}")
if fails:
    for f in fails:
        print("  FAILED:", f)
    raise SystemExit(1)
print("ALL EXACT CHECKS PASSED")

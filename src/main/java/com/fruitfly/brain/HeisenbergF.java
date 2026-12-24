// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
// SPDX-License-Identifier: MIT

package com.fruitfly.brain;

/**
 * Heisenberg exchange Hamiltonian ℱ = φ⁸I + κ_eff(σ·σ) for two spin-½ sites.
 *
 * <p>Constants:
 * <pre>
 *   κ_eff   = φ⁴ √7
 *   E_singlet = φ⁸ − 3 κ_eff  ≈ −7.424  (antisymmetric singlet, ground state)
 *   E_triplet = φ⁸ +    κ_eff  ≈  65.113 (symmetric triplet, excited state)
 * </pre>
 *
 * <p>The antisymmetric singlet is the ground state (E_singlet < E_triplet).
 * This ordering is verified at startup by {@link SovereignMain}.
 *
 * @see SovereignConstants#PHI8
 */
public final class HeisenbergF {

    private HeisenbergF() { /* no instances */ }

    /** κ_eff = φ⁴ √7 ≈ 18.134249. */
    public static final double KAPPA_EFF =
            SovereignConstants.PHI4 * Math.sqrt(7.0);

    /** E_s = φ⁸ − 3κ_eff ≈ −7.424034 (antisymmetric singlet, ground state). */
    public static final double E_SINGLET =
            SovereignConstants.PHI8 - 3.0 * KAPPA_EFF;

    /** E_t = φ⁸ + κ_eff ≈ 65.112963 (symmetric triplet, excited state). */
    public static final double E_TRIPLET =
            SovereignConstants.PHI8 + KAPPA_EFF;

    /**
     * Verify that the antisymmetric singlet is the ground state.
     *
     * @return true if E_SINGLET < E_TRIPLET
     */
    public static boolean verifyGroundStateOrdering() {
        return E_SINGLET < E_TRIPLET;
    }

    /**
     * @return a summary string for logging
     */
    public static String summary() {
        return String.format(java.util.Locale.ROOT,
                "HeisenbergF: kappa_eff=%.6f E_singlet=%.6f E_triplet=%.6f ground=%s",
                KAPPA_EFF, E_SINGLET, E_TRIPLET,
                verifyGroundStateOrdering() ? "antisymmetric" : "ORDERING_BROKEN");
    }
}

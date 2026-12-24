package com.fruitfly.brain;

/**
 * Two-qubit Heisenberg operator
 *   F = φ⁸ I₄ + κ_eff (σ·σ),
 *   κ_eff = φ⁴ √7.
 *
 * With σ·σ = 2P − I (P = swap):
 *   E_triplet (symmetric, P=+1) = φ⁸ + κ_eff
 *   E_singlet (antisymmetric, P=−1) = φ⁸ − 3 κ_eff  ← ground state
 *
 * Rounded: κ_eff ≈ 18.135, E_t ≈ 65.114, E_s ≈ −7.427.
 */
public final class HeisenbergF {

    /** κ_eff = φ⁴ √7 */
    public static final double KAPPA_EFF =
            SovereignConstants.PHI4 * Math.sqrt(7.0);

    /** Triplet (symmetric) energy: φ⁸ + κ_eff */
    public static final double E_TRIPLET =
            SovereignConstants.PHI8 + KAPPA_EFF;

    /** Singlet (antisymmetric) energy: φ⁸ − 3 κ_eff — ground state */
    public static final double E_SINGLET =
            SovereignConstants.PHI8 - 3.0 * KAPPA_EFF;

    /** For +κ_eff coupling, ground state is the antisymmetric combination. */
    public static final boolean GROUND_IS_ANTISYMMETRIC = true;

    private HeisenbergF() {
    }

    /** True iff singlet energy is strictly below triplet energy. */
    public static boolean groundStateOrderingHolds() {
        return E_SINGLET < E_TRIPLET && KAPPA_EFF > 0.0;
    }
}

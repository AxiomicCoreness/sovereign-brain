// SPDX-License-Identifier: MIT
// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>

import Foundation
import MLXLLM
import MLXLMCommon

@available(macOS 14.0, iOS 17.0, *)
func runQ8ThinkPrompt(_ prompt: String) async throws -> String {
    let sess = try await SovereignMLXSession.loadQwen3_4B_4bit()

    // GenerateParameters default temperature = 0.6, topP = 1.0.
    // Explicit Q8think profile overrides temperature to 0.0 while keeping topP = 1.0.
    let cfg = SovereignMLXSession.GenerationConfig.q8Think

    // Streaming path (use streamResponse(to:)):
    var collected = ""
    for try await chunk in sess.streamResponse(to: prompt, config: cfg) {
        collected += chunk
    }
    return collected
}

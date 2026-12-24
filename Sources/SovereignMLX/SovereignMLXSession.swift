// SPDX-License-Identifier: MIT
// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
// Zenodo DOI: 10.5281/zenodo.23378305

import Foundation
import MLXLLM
import MLXLMCommon

/// Wrapper around MLX Swift's confirmed ChatSession + GenerateParameters API.
/// Uses only:
///   - GenerateParameters(maxTokens:temperature:topP:repetitionPenalty:repetitionContextSize:prefillStepSize:)
///   - ChatSession(model)
///   - ChatSession.respond(to:)
///   - ChatSession.streamResponse(to:)
///   - loadModel(from:using:id:)
///   - loadModel(configuration:) with LLMRegistry.qwen3_4b_4bit
@available(macOS 14.0, iOS 17.0, *)
public final class SovereignMLXSession {

    public struct GenerationConfig: Sendable {
        public var maxTokens: Int?
        public var temperature: Float
        public var topP: Float
        public var repetitionPenalty: Float?
        public var repetitionContextSize: Int
        public var prefillStepSize: Int

        /// Matches MLXLMCommon.GenerateParameters defaults for temperature and topP.
        public init(
            maxTokens: Int? = 512,
            temperature: Float = 0.6,
            topP: Float = 1.0,
            repetitionPenalty: Float? = nil,
            repetitionContextSize: Int = 20,
            prefillStepSize: Int = 8
        ) {
            self.maxTokens = maxTokens
            self.temperature = temperature
            self.topP = topP
            self.repetitionPenalty = repetitionPenalty
            self.repetitionContextSize = repetitionContextSize
            self.prefillStepSize = prefillStepSize
        }

        /// Deterministic-ish Q8think-style profile: low temperature, no nucleus truncation.
        public static let q8Think = GenerationConfig(
            maxTokens: 1024,
            temperature: 0.0,
            topP: 1.0,
            repetitionPenalty: nil,
            repetitionContextSize: 20,
            prefillStepSize: 8
        )
    }

    private let session: ChatSession

    private init(session: ChatSession) {
        self.session = session
    }

    // MARK: - Loaders

    /// Current loader signature: loadModel(from:using:id:)
    public static func loadLocal(
        from directory: URL,
        using tokenizerLoader: @escaping @Sendable (URL) async throws -> any Tokenizer,
        id: String
    ) async throws -> SovereignMLXSession {
        let model = try await loadModel(from: directory, using: tokenizerLoader, id: id)
        return SovereignMLXSession(session: ChatSession(model))
    }

    /// Registry loader: loadModel(configuration:) with LLMRegistry.qwen3_4b_4bit.
    public static func loadQwen3_4B_4bit() async throws -> SovereignMLXSession {
        let configuration = ModelConfiguration(id: LLMRegistry.qwen3_4b_4bit)
        let model = try await loadModel(configuration: configuration)
        return SovereignMLXSession(session: ChatSession(model))
    }

    // MARK: - Generation

    /// Builds the confirmed GenerateParameters struct.
    public static func makeParameters(
        _ config: GenerationConfig = .init()
    ) -> GenerateParameters {
        var params = GenerateParameters()
        params.maxTokens = config.maxTokens
        params.temperature = config.temperature
        params.topP = config.topP
        params.repetitionPenalty = config.repetitionPenalty
        params.repetitionContextSize = config.repetitionContextSize
        params.prefillStepSize = config.prefillStepSize
        return params
    }

    /// One-shot response: ChatSession.respond(to:)
    public func respond(
        to prompt: String,
        config: GenerationConfig = .init()
    ) async throws -> String {
        let params = Self.makeParameters(config)
        return try await session.respond(to: prompt, parameters: params)
    }

    /// Streaming response: ChatSession.streamResponse(to:)
    /// Yields incremental String chunks as delivered by MLXLMCommon.
    public func streamResponse(
        to prompt: String,
        config: GenerationConfig = .init()
    ) -> AsyncThrowingStream<String, Error> {
        let params = Self.makeParameters(config)
        let inner = session.streamResponse(to: prompt, parameters: params)
        return AsyncThrowingStream { continuation in
            let task = Task {
                do {
                    for try await chunk in inner {
                        continuation.yield(chunk)
                    }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
            continuation.onTermination = { _ in
                task.cancel()
            }
        }
    }
}

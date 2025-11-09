// main.swift
// Pure Swift CLI for Apple FoundationModels with guided + text responses.
// Usage: send one JSON object per line on stdin, receive one JSON per line on stdout.
// Methods: checkAvailability, createSession, respondGuided, respondText, disposeSession

import Foundation
#if canImport(FoundationModels)
import FoundationModels
#endif

// ---------- JSON helpers ----------
@inline(__always)
func jsonLineOut(_ obj: Any) {
    if JSONSerialization.isValidJSONObject(obj),
       let data = try? JSONSerialization.data(withJSONObject: obj, options: []),
       let s = String(data: data, encoding: .utf8) {
        FileHandle.standardOutput.write(Data((s + "\n").utf8))
    } else {
        let fallback = ["errorMessage": "Invalid JSON response shape"]
        let data = try! JSONSerialization.data(withJSONObject: fallback, options: [])
        FileHandle.standardOutput.write(Data((String(data: data, encoding: .utf8)! + "\n").utf8))
    }
}

func readLines() -> [String] {
    let data = FileHandle.standardInput.readDataToEndOfFile()
    guard let text = String(data: data, encoding: .utf8) else { return [] }
    return text.split(whereSeparator: \.isNewline).map(String.init)
}

func encodableToJSONObject<T: Encodable>(_ value: T) -> Any {
    let encoder = JSONEncoder()
    if #available(macOS 10.15, *) {
        encoder.outputFormatting = [.withoutEscapingSlashes]
    }
    guard let d = try? encoder.encode(value) else { return ["_encodingError": "Failed to encode Encodable"] }
    guard let obj = try? JSONSerialization.jsonObject(with: d) else { return ["_encodingError": "Not valid JSON"] }
    return obj
}

// ---------- Server ----------
final class FMServer {
    private var sessions: [String: Any] = [:]   // UUID -> Any (cast inside 26-only helpers)
    private let queue = DispatchQueue(label: "fm.sessions")

    func handle(_ req: [String: Any]) {
        let method = req["method"] as? String ?? ""
        let params = (req["params"] as? [String: Any]) ?? [:]

        switch method {
        case "checkAvailability":
            #if canImport(FoundationModels)
            if #available(macOS 26.0, *) { jsonLineOut(["isAvailable": true]) }
            else { jsonLineOut(["isAvailable": false]) }
            #else
            jsonLineOut(["isAvailable": false])
            #endif

        case "createSession":
            #if canImport(FoundationModels)
            if #available(macOS 26.0, *) {
                let g = DispatchGroup(); g.enter()
                Task { await self._createSession26(params: params); g.leave() }
                g.wait()
            } else {
                jsonLineOut(["sessionId": NSNull(), "errorMessage": "FoundationModels not available on this macOS version"])
            }
            #else
            jsonLineOut(["sessionId": NSNull(), "errorMessage": "FoundationModels framework not present"])
            #endif

        case "respondGuided":
            #if canImport(FoundationModels)
            if #available(macOS 26.0, *) {
                let g = DispatchGroup(); g.enter()
                Task { await self._respondGuided26(params: params); g.leave() }
                g.wait()
            } else {
                jsonLineOut(["content": NSNull(), "contentType": "json", "errorMessage": "FoundationModels guided generation unavailable on this macOS version"])
            }
            #else
            jsonLineOut(["content": NSNull(), "contentType": "json", "errorMessage": "FoundationModels framework not present"])
            #endif

        case "respondText":
            #if canImport(FoundationModels)
            if #available(macOS 26.0, *) {
                let g = DispatchGroup(); g.enter()
                Task { await self._respondText26(params: params); g.leave() }
                g.wait()
            } else {
                jsonLineOut(["content": NSNull(), "contentType": "text", "errorMessage": "FoundationModels not available on this macOS version"])
            }
            #else
            jsonLineOut(["content": NSNull(), "contentType": "text", "errorMessage": "FoundationModels framework not present"])
            #endif

        case "disposeSession":
            if let sid = params["sessionId"] as? String {
                queue.sync { _ = sessions.removeValue(forKey: sid) }
            }
            jsonLineOut(["ok": true])

        default:
            jsonLineOut(["content": NSNull(), "errorMessage": "Unknown method: \(method)"])
        }
    }

    // ---------- macOS 26-only ----------
    #if canImport(FoundationModels)
    @available(macOS 26.0, *)
    @Generable
    struct Extraction: Codable {
        @Guide(description: "A short, human-friendly title.")
        var title: String

        @Guide(description: "One-sentence summary.")
        var summary: String

        @Guide(.anyOf(["low", "medium", "high"]))
        var priority: String

        @Guide(description: "List of tags/keywords.")
        var tags: [String]
    }

    @available(macOS 26.0, *)
    private func session26(for sessionId: String?) -> LanguageModelSession {
        if let sid = sessionId,
           let existing = queue.sync(execute: { sessions[sid] }) as? LanguageModelSession {
            return existing
        }
        let model = SystemLanguageModel.default
        let s = LanguageModelSession(model: model)
        if let sid = sessionId { queue.sync { sessions[sid] = s } }
        return s
    }

    @available(macOS 26.0, *)
    private func _createSession26(params: [String: Any]) async {
        do {
            let model = SystemLanguageModel.default
            let s = LanguageModelSession(model: model)
            if let instructions = params["instructions"] as? String {
                // Seed instructions
                _ = try await s.respond(prompt: { Prompt(instructions) })
            }
            let sid = UUID().uuidString
            queue.sync { sessions[sid] = s }
            jsonLineOut(["sessionId": sid, "errorMessage": NSNull()])
        } catch {
            jsonLineOut(["sessionId": NSNull(), "errorMessage": "Failed to create session: \(error)"])
        }
    }

    @available(macOS 26.0, *)
    private func _respondGuided26(params: [String: Any]) async {
        guard let promptStr = params["prompt"] as? String else {
            jsonLineOut(["content": NSNull(), "contentType": "json", "errorMessage": "Missing 'prompt'"])
            return
        }
        let s = session26(for: params["sessionId"] as? String)

        var gen = GenerationOptions()
        if let opts = params["options"] as? [String: Any] {
            if let t = opts["temperature"] as? Double { gen.temperature = t }
            if let m = opts["maximumResponseTokens"] as? Int { gen.maximumResponseTokens = m }
        }

        do {
            // Typed, guided API -> Response<Extraction>
            let response: LanguageModelSession.Response<Extraction> = try await s.respond(
                generating: Extraction.self,
                options: gen,
                prompt: { Prompt(promptStr) }
            )
            let value = response.content
            let jsonObj = encodableToJSONObject(value)
            jsonLineOut(["content": jsonObj, "contentType": "json", "errorMessage": NSNull()])
        } catch {
            jsonLineOut(["content": NSNull(), "contentType": "json", "errorMessage": String(describing: error)])
        }
    }

    @available(macOS 26.0, *)
    private func _respondText26(params: [String: Any]) async {
        guard let promptStr = params["prompt"] as? String else {
            jsonLineOut(["content": NSNull(), "contentType": "text", "errorMessage": "Missing 'prompt'"])
            return
        }
        let s = session26(for: params["sessionId"] as? String)

        var gen = GenerationOptions()
        if let opts = params["options"] as? [String: Any] {
            if let t = opts["temperature"] as? Double { gen.temperature = t }
            if let m = opts["maximumResponseTokens"] as? Int { gen.maximumResponseTokens = m }
        }

        do {
            // Plain text API -> Response<String>
            let response: LanguageModelSession.Response<String> = try await s.respond(
                options: gen,
                prompt: { Prompt(promptStr) }
            )
            let text = response.content
            jsonLineOut(["content": text, "contentType": "text", "errorMessage": NSNull()])
        } catch {
            jsonLineOut(["content": NSNull(), "contentType": "text", "errorMessage": String(describing: error)])
        }
    }
    #endif
}

// ---------- Entry ----------
let args = CommandLine.arguments
let server = FMServer()

if args.contains("--serve") {
    for line in readLines() {
        guard let data = line.data(using: .utf8),
              let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            jsonLineOut(["content": NSNull(), "errorMessage": "Invalid JSON line"])
            continue
        }
        server.handle(obj)
    }
} else {
    guard let line = readLines().first,
          let data = line.data(using: .utf8),
          let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
        jsonLineOut(["content": NSNull(), "errorMessage": "Expected one JSON line on stdin"])
        exit(0)
    }
    server.handle(obj)
}

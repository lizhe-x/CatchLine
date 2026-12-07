import Foundation
import Testing
@testable import Catchline

/// The key goes with the WebSocket connection, never in the config message
/// (Soniox refuses key-in-config connections from 2027-01-15).
struct SonioxStreamTests {
    @Test func keyGoesInTheAuthorizationHeader() {
        let request = SonioxStream.request(apiKey: "snx_temp_abc")
        #expect(request.url == AppConfig.sonioxWebSocketURL)
        #expect(request.value(forHTTPHeaderField: "Authorization") == "Bearer snx_temp_abc")
        #expect(request.value(forHTTPHeaderField: "Sec-WebSocket-Protocol") == nil)
    }

    @Test func configMessageCarriesNoKey() throws {
        let config = CaptionSettings(sourceLang: "en", targetLang: "zh", terms: "", background: "").sonioxConfig()
        let object = try #require(JSONSerialization.jsonObject(with: JSONEncoder().encode(config)) as? [String: Any])
        #expect(object["api_key"] == nil)
        // The rest of the message is what the server has always been sent.
        #expect(object["model"] as? String == AppConfig.sonioxModel)
        #expect(object["audio_format"] as? String == "pcm_s16le")
        #expect(object["sample_rate"] as? Int == 16_000)
        #expect(object["num_channels"] as? Int == 1)
        #expect(object["enable_endpoint_detection"] as? Bool == true)
        #expect(object["enable_language_identification"] as? Bool == true)
        #expect((object["translation"] as? [String: Any])?["target_language"] as? String == "zh")
    }
}

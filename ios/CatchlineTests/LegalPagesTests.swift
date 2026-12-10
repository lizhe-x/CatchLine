import Foundation
import Testing
@testable import Catchline

struct LegalPagesTests {
    /// 2.0.3: the product site for everyone, except where the China filing
    /// counts (owner's decision, 2026-12-09).
    @Test func chinaKeepsTheFiledAddress() {
        let china = AppConfig.legalPages(china: true), elsewhere = AppConfig.legalPages(china: false)
        #expect(china.privacy.absoluteString == "https://catchline.deskfox.cn/privacy.html")
        #expect(china.fairUse.absoluteString == "https://catchline.deskfox.cn/fair-use.html")
        #expect(elsewhere.privacy.absoluteString == "https://catchlineapp.com/privacy")
        #expect(elsewhere.fairUse.absoluteString == "https://catchlineapp.com/fair-use")
    }
}

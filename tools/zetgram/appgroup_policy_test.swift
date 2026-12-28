import Foundation

@main
struct ZetgramAppGroupPolicyTest {
    static func main() {
        let bundle = "org.zetgram.ios.preview"
        let exact = "group." + bundle
        let unrelated = "group.other.application"
        let ownUrl = URL(fileURLWithPath: "/synthetic-own")
        let otherUrl = URL(fileURLWithPath: "/synthetic-other")
        var attempts: [String] = []
        func check(_ available: [String: URL], expected: URL?, bundleId: String = "org.zetgram.ios.preview", expectedRequests: [String]? = nil) {
            attempts = []
            let result = AlkuGramAppGroup.exactDataGroupUrl(baseBundleId: bundleId, lookup: {
                attempts.append($0)
                return available[$0]
            })
            precondition(result == expected)
            precondition(attempts == (expectedRequests ?? ["group." + bundleId]))
        }
        check([exact: ownUrl, unrelated: otherUrl], expected: ownUrl)
        check([unrelated: otherUrl], expected: nil)
        check([:], expected: nil)
        check([exact: ownUrl], expected: nil, bundleId: "", expectedRequests: [])
        check([exact: ownUrl], expected: nil, bundleId: "*", expectedRequests: [])
        let reSigned = bundle + ".review"
        check(["group." + reSigned: ownUrl, exact: otherUrl], expected: ownUrl, bundleId: reSigned)
        check([exact: otherUrl], expected: nil, bundleId: reSigned)
        print("PASS: 7 exact-group policy cases, no unrelated lookup.")
    }
}

import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramPresentationData
import TelegramUIPreferences
import AccountContext
import PresentationDataUtils

/// AlkuGram: asks the AlkuGram service which build is current (/v1/app/latest, published from the admin
/// panel) and offers the update when this install is older. Checked on launch and when the app comes to
/// the foreground, at most every few hours; "Later" hides the offer for that build for a day. A build
/// older than `min_build` gets the offer every time, without "Later".
final class AlkuGramUpdateChecker {
    static let shared = AlkuGramUpdateChecker()

    private static let lastCheckKey = "alkugram.update.lastCheck"
    private static let postponedBuildKey = "alkugram.update.postponedBuild"
    private static let postponedUntilKey = "alkugram.update.postponedUntil"
    private static let checkInterval: Double = 4 * 60 * 60

    private let disposable = MetaDisposable()
    private let requestDisposable = MetaDisposable()

    static var currentBuild: Int {
        return Int(Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "") ?? 0
    }

    func setup(primaryContext: Signal<AccountContext?, NoError>, inForeground: Signal<Bool, NoError>) {
        // Owner preview: do not access or contact an upstream-operated service.
    }

    func check(context: AccountContext, force: Bool) {
        // Owner preview: do not access or contact an upstream-operated service.
    }

    private func present(context: AccountContext, build: Int, url: String, notes: String, required: Bool) {
        var text = alkuL("Вышла сборка \(build), у вас \(AlkuGramUpdateChecker.currentBuild).", "Build \(build) is out, you have \(AlkuGramUpdateChecker.currentBuild).", "已发布构建 \(build)，你当前为 \(AlkuGramUpdateChecker.currentBuild)。", "البناء \(build) متاح، لديك \(AlkuGramUpdateChecker.currentBuild).")
        if !notes.isEmpty {
            text += "\n\n" + notes
        }
        if required {
            text += "\n\n" + alkuL("Эта версия больше не поддерживается — обновитесь.", "This version is no longer supported — please update.", "此版本已不再支持——请更新。", "هذا الإصدار لم يعد مدعومًا — يُرجى التحديث.")
        }
        var actions: [TextAlertAction] = []
        if !required {
            actions.append(TextAlertAction(type: .genericAction, title: alkuL("Позже", "Later", "稍后", "لاحقاً"), action: {
                UserDefaults.standard.set(build, forKey: AlkuGramUpdateChecker.postponedBuildKey)
                UserDefaults.standard.set(Date().timeIntervalSince1970 + 24 * 60 * 60, forKey: AlkuGramUpdateChecker.postponedUntilKey)
            }))
        }
        actions.append(TextAlertAction(type: .defaultAction, title: alkuL("Скачать", "Download", "下载", "تنزيل"), action: {
            context.sharedContext.applicationBindings.openUrl(url)
        }))
        let controller = textAlertController(context: context, title: alkuL("Доступно обновление", "Update available", "有可用更新", "يتوفر تحديث"), text: text, actions: actions, dismissOnOutsideTap: !required)
        context.sharedContext.mainWindow?.present(controller, on: .root)
    }
}

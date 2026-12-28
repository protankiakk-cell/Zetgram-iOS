# Zetgram iOS (preview, not an iPhone release)
Independent Telegram API client derived from AlkuGram iOS and Telegram iOS. See [NOTICE](docs/zetgram/NOTICE.md) and individual preserved dependency license notices. GPL v2 software; unrelated upstream promotional material, signing credentials and test-only credential fixtures removed. Do not use credentials from another app, or claim a compile is working on iPhone.

Russian build handoff: [docs/zetgram/BUILD.ru.md](docs/zetgram/BUILD.ru.md).
Native requirements: Xcode 27.1, macOS 27, Bazel 9.2.0 (pinned digest in versions.json).
No embedded owner API credentials, signing profiles or private keys. For compile checks only, the manual CI uses zero/dummy Telegram API values, no extensions/signing, and no live account. A real device build for Telegram login needs a separate authorized owner API configuration and normal Apple signing. Do not publish unverified archives as installable.

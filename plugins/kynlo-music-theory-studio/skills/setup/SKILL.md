---
name: setup
description: "Install the official Kynlo Labs — Music Theory Studio source, provision verified desktop runtimes, guide private API-key setup, open the interactive learning guide, and verify each component."
---

# Set up the Studio

Run this onboarding workflow on the user's local desktop when they install the plugin or ask for setup. Explain the current step, execute permitted local operations, and wait for the user to perform operating-system prompts or private credential entry when required.

## Obtain the official source

The intended official source repository is https://github.com/kynlo-labs/kynlo-music-theory-studio. Confirm that this repository is publicly available under the publisher before proceeding. If it has not been published yet, report setup as blocked and wait for the official source; do not substitute an unrelated repository. Use release v1.2.0 (`git clone --branch v1.2.0 https://github.com/kynlo-labs/kynlo-music-theory-studio.git <recipient-owned-directory>`) when that tag is available. If the tag is not yet available, inspect the public `main` checkout and require its `SKILL.md` and `setup/source-package-manifest.json` to declare v1.2.0 before proceeding. Verify and report the actual Git commit and source checksums. Preserve existing modified installations, local course material and learned data. A missing or mismatched release must be a visible blocker rather than an unverified substitute.

From the official checkout, verify the source manifest with `python3 -B setup/install_sources.py`. Run `python3 -B setup/install_sources.py --install --only guide --open-guide` to install and immediately open the offline interactive teaching guide. Show the guide to the user while setup continues. The guide supports English and Traditional Chinese; honor the recipient's language choice. Add `--guide-language zh-Hant-HK` (or `--guide-language en`) when opening it in their preferred language. Then use `python3 -B setup/install_sources.py --install` to install the standalone Studio and companion sources. For a pre-existing verified runtime, provide actual `--framework-root`, `--assignment-framework-root`, and `--python` paths. The installer preserves conflicting existing source files. Resolve conflicts with the user's explicit instruction and retain their settings before upgrading.

## Configure every requested runtime

Read the official checkout's `setup/runtime-installation.md` and follow its platform-specific, version-pinned commands. Use the separate Artifact Lab/Learning Pack and assignment-engine framework checkouts; provision the three isolated Python environments, local audio model(s), MuseScore/Audiveris as appropriate, the presentation runtime, and the matching Mochi whiteboard/browser runtime. The setup guide includes source URLs, exact model hashes, local paths, model-cache rules and representative smoke checks. The whiteboard font is downloaded from its pinned public source and verified against the expected size and SHA-256, never taken from an arbitrary mutable source.

Explain each component in the installed HTML guide. When a step requires system installation, show the user's actual shell command and tell them when to type it personally. Use the user's existing lawful source materials and a recipient-owned local store only. Never import the publisher's private course knowledge base, source books, recordings, keys or learned records.

## Optional cross-client setup

After the source and local runtime setup, ask the recipient which installed AI clients they want to configure on this computer. From the verified repository, run `python3 -B setup/install_hosts.py --host codex --host claude-code --host perplexity-computer` in plan mode (select only relevant clients). With their explicit approval, repeat using `--install` for only the selected clients. A local CLI can register and install the official Studio package for Codex and Claude Code and verify the actual version/enablement. The Claude adapter exposes the `kynlo-studio` and `setup` skills; invoke `/kynlo-music-theory-studio:setup` in a new local session. Perplexity Computer uses its supported custom plugin import and selected Personal Computer/local CLI device; if an account-level import or approval requires the recipient, report the exact step from the adapter. Do not use another client's account, move existing unrelated plugins, or install drivers for unrestricted remote control. A cloud-only chat cannot complete local desktop runtime setup.

## API-key setup

Google Gemini Audio Understanding is available as an explicit opt-in route in addition to the offline audio features. Direct users to https://aistudio.google.com/apikey to create their own key. Prompt them to enter it privately in their own terminal or supported secure credential mechanism, never as a chat message or in the repository. For a Bash-compatible shell: `printf 'Enter Gemini API key: '; IFS= read -r -s GEMINI_API_KEY; printf '\n'; export GEMINI_API_KEY`. Start the local Codex session from the same environment or follow the official local credential route in `setup/runtime-installation.md`. Report only whether credentials are configured. An explicit authorized synthetic audio test can verify the provider response. No automatic charge activation or external recording transfer is allowed. Other standard Studio local components and the native Mochi speech route do not require a third-party API key.

## Validate and show the result

Run the exact source's local tests with an isolated scratch store and the selected runtime's benign smoke checks. Distinguish dependency availability from working output. Verify score retrieval, assignment audit/PDF, learning pack, MusicXML and printed OMR, local lecture audio/transcription/score alignment, optionally authorized Gemini semantic audio, editable presentation/spoken script, Continuous Learn and Mochi actual pilot on a supported macOS host. The current voice/piano Mochi runtime is macOS-specific. Desktop plugin installation alone does not prove every runtime works on the user's OS.

Provide a concise nine-row setup receipt including actual source commit, component status (`PASS`, `BLOCKED`, `NOT TESTED`), exact tested environment and unresolved issues. Open the installed guide again on completion using `python3 -B setup/install_sources.py --open-guide`, or open the recorded HTML path through the user's desktop if required. Never report a browser open as user viewing or a doctor as actual artifact acceptance.

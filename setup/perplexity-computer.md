# Install Studio for Perplexity Computer

Perplexity supports custom plugins in the portable Agent Plugins format. Studio's two skills, `caplin-studio` and `setup`, live in its compact plugin folder. The complete runtime source is downloaded and verified in the recipient's local environment.

## Import into your Perplexity account

Perplexity's [custom plugin import documentation](https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin) describes the supported GitHub and ZIP import flows. Your account must include Computer access and have permission to add personal plugins. An organization may limit this permission.

1. Open [Perplexity Plugins](https://www.perplexity.ai/plugins).
2. Choose **Add custom → Import plugin from GitHub**.
3. Paste the public Studio plugin folder URL. For v1.1.1, use [the versioned plugin folder](https://github.com/dev-james0723/caplin-theory-pedagogy-studio/tree/v1.1.1/plugins/caplin-theory-pedagogy-studio) after that tag has been published. If using [the plugin folder on main](https://github.com/dev-james0723/caplin-theory-pedagogy-studio/tree/main/plugins/caplin-theory-pedagogy-studio), verify its manifest reports the version you intend to install. The local adapter checks the package it has in hand; it cannot certify that a GitHub release is live.
4. Open the installed plugin and confirm that `caplin-studio` and `setup` appear on its page and the plugin is listed under **Installed**.

For a ZIP upload instead, run the following commands from the verified repository on your own computer. The inspect operation checks the portable manifest, skill names and files against the documented limits. Add `--install` only when you want the local archive created.

```sh
python3 -B setup/perplexity_host.py
python3 -B setup/perplexity_host.py --install --zip-path ./Caplin-Studio-Perplexity.zip
```

On Windows, substitute `py -3` for `python3` if that is the installed Python launcher. The optional ZIP contains `plugin.json` at the archive root and only the plugin bundle. In Perplexity choose **Add custom → Upload plugin or skill** and select that ZIP. If Studio is already present, inspect its version and use **More actions → Replace file** for a planned update, reviewing the changes before confirming. This can change account-owned items, so the local script leaves that decision to you.

The adapter reports `manual_handoff_required` after structural validation or ZIP creation. This is expected because Perplexity documents account-owned plugin import through its Plugins UI. The official CLI offers migration of other applications' chats and skills, which is a different operation. Studio does not migrate your chats, existing Codex/Claude skill catalog, MCP accounts or credentials.

## Choose a local execution device

Studio's local runtime installer and media tools need access to the recipient's computer. In a Perplexity Computer session, choose your local tool-execution device using `/devices`. Do not run the Studio runtime setup on a Perplexity Cloud device. See [Connect a device with the Perplexity CLI](https://www.perplexity.ai/help-center/en/articles/2026121105-connect-a-device-with-the-perplexity-cli).

If you already use the `perplexity` Computer CLI on macOS, Linux, or Windows, start a session from the verified Studio checkout:

```sh
perplexity --version
perplexity computer --device here -C .
```

See [Use Computer from your terminal](https://www.perplexity.ai/help-center/en/articles/2026121102-use-computer-from-your-terminal-with-the-perplexity-cli) for the supported platform installer and [Sign in to the Perplexity CLI](https://www.perplexity.ai/help-center/en/articles/2026121104-sign-in-to-the-perplexity-cli) for the personal sign-in and device approval steps. The local adapter checks `--version` and `computer --help` if the executable is present. It does not install the CLI, read account credentials, connect a device, or start a session that may use credits. The `pplx` Search API CLI is separate.

After importing the plugin, select its `setup` skill in a local-device Computer session and use the [English setup prompt](SETUP_PROMPT.md) or [繁體中文 Setup Prompt](SETUP_PROMPT.zh-Hant.md). The setup skill verifies the local runtime source and asks for necessary local permissions before installing requested components. Perplexity's local execution tools do not make every model or orchestration step local; check the host's data-handling mode for your chosen session.

## Verification and limitations

The local package check covers the official 32-skill, 1,000-file and 20 MB uncompressed import limits, the portable manifest, direct skill front matter, expected Studio skills, and regular source files. A successful ZIP receipt records the file count, size and SHA-256. It does not prove that the account has imported or enabled the plugin. Verify the installed plugin in Computer yourself before running the setup skill. Runtime-specific acceptance follows the [Runtime Installation Guide](runtime-installation.md).

The fully local Mochi video runtime has its own macOS and dependency requirements. Other Studio components must pass their own platform-specific tests. The adapter avoids auto-enabling paid Computer usage or external API transfers. Perplexity's own supported installation and account steps remain subject to its plan and organization policies.

Official references: [Custom plugin imports](https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin) · [Perplexity CLI command reference](https://github.com/perplexityai/perplexity/blob/main/docs/reference/cli-commands.md) · [Local device selection](https://www.perplexity.ai/help-center/en/articles/2026121105-connect-a-device-with-the-perplexity-cli).

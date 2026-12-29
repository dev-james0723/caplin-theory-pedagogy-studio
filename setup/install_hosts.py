#!/usr/bin/env python3
"""Opt-in installation of the verified Studio plugin in supported local AI hosts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
from typing import Callable

import install_sources

REPO = Path(__file__).resolve().parents[1]
MARKETPLACE = "caplin-theory-studio"
PLUGIN = "caplin-theory-pedagogy-studio"
PLUGIN_ID = f"{PLUGIN}@{MARKETPLACE}"
OFFICIAL_REPO = "dev-james0723/caplin-theory-pedagogy-studio"
HOSTS = ("codex", "claude-code", "perplexity-computer")


class HostSetupError(RuntimeError):
    pass


def command(argv: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=90, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise HostSetupError(f"{Path(argv[0]).name} command unavailable: {type(error).__name__}") from error


def run_checked(argv: list[str], runner: Callable = command) -> str:
    result = runner(argv)
    if result.returncode:
        action = " ".join(argv[1:4])
        raise HostSetupError(f"{Path(argv[0]).name} {action} exited {result.returncode}; inspect the host's own permission or command error")
    return result.stdout


def parsed_list(argv: list[str], key: str, runner: Callable) -> list[dict]:
    try:
        result = json.loads(run_checked(argv, runner))
    except ValueError as error:
        raise HostSetupError(f"{Path(argv[0]).name} did not return valid JSON") from error
    if isinstance(result, dict):
        result = result.get(key)
    if not isinstance(result, list) or any(not isinstance(row, dict) for row in result):
        raise HostSetupError(f"{Path(argv[0]).name} returned an unexpected inventory")
    return result


def marketplace_entries(host: str, executable: str, runner: Callable) -> list[dict]:
    return parsed_list([executable, "plugin", "marketplace", "list", "--json"], "marketplaces", runner)


def plugin_entries(host: str, executable: str, runner: Callable) -> list[dict]:
    args = [executable, "plugin", "list", "--json"]
    if host == "codex":
        args += ["--marketplace", MARKETPLACE, "--available"]
    return parsed_list(args, "installed", runner)


def exact_marketplace(rows: list[dict]) -> dict | None:
    matches = [row for row in rows if row.get("name") == MARKETPLACE]
    if len(matches) > 1:
        raise HostSetupError("multiple marketplace entries use this Studio name")
    return matches[0] if matches else None


def exact_plugin(rows: list[dict]) -> dict | None:
    matches = [row for row in rows if (row.get("pluginId") or row.get("id")) == PLUGIN_ID]
    if len(matches) > 1:
        raise HostSetupError("multiple installed Studio plugin scopes are present; select the intended scope")
    return matches[0] if matches else None


def marketplace_source_matches(row: dict, repo: Path) -> bool:
    source = row.get("marketplaceSource") or row.get("source") or {}
    if isinstance(source, dict):
        values = [source.get(k) for k in ("path", "source", "repo", "url", "directory")]
    else:
        values = [source]
    values.extend(row.get(k) for k in ("repo", "url", "path", "directory", "root", "installLocation"))
    for value in values:
        if not isinstance(value, str):
            continue
        # Only the exact local checkout or the official repository is accepted.
        normalized = value.removesuffix(".git").rstrip("/")
        if normalized in (OFFICIAL_REPO, "https://github.com/" + OFFICIAL_REPO):
            return True
        if value.startswith("/") and Path(value).expanduser().resolve() == repo.resolve():
            return True
    return False


def version_from_repo(repo: Path) -> str:
    return json.loads((repo / "plugins" / PLUGIN / "plugin.json").read_text(encoding="utf-8"))["version"]


def host_command(host: str, which: Callable = shutil.which) -> str | None:
    return which("codex" if host == "codex" else "claude")


def plugin_source_readback(host: str, plugin: dict, repo: Path) -> dict:
    """Compare the plugin source reported by the host, including remote caches."""
    if host == "claude-code":
        loaded = plugin.get("readFromFolder") or plugin.get("installPath")
    else:
        source = plugin.get("source") or {}
        loaded = source.get("path") if isinstance(source, dict) else None
    if not isinstance(loaded, str):
        return {"source_readback": "marketplace_inventory_only"}
    expected = repo / "plugins" / PLUGIN
    actual = Path(loaded).expanduser()
    for relative in (".claude-plugin/plugin.json", "plugin.json",
                     "skills/setup/SKILL.md", "skills/caplin-studio/SKILL.md"):
        try:
            if (actual / relative).read_bytes() != (expected / relative).read_bytes():
                return {"source_readback": "mismatch", "plugin_source": str(actual)}
        except OSError:
            return {"source_readback": "unavailable", "plugin_source": str(actual)}
    return {"source_readback": "matched", "plugin_source": str(actual.resolve())}


def inspect_cli_host(host: str, repo: Path, runner: Callable = command, which: Callable = shutil.which) -> dict:
    expected = version_from_repo(repo)
    executable = host_command(host, which)
    result = {"host": host, "plugin_version_required": expected, "local_cli_available": bool(executable)}
    if not executable:
        return {**result, "status": "cli_missing"}
    try:
        market = exact_marketplace(marketplace_entries(host, executable, runner))
        plugin = exact_plugin(plugin_entries(host, executable, runner))
        if market is not None and not marketplace_source_matches(market, repo):
            return {**result, "status": "blocked_marketplace_conflict"}
        if plugin and not market:
            return {**result, "status": "blocked_unverified_plugin_source"}
        if host == "claude-code" and plugin and plugin.get("scope") not in (None, "user"):
            return {**result, "status": "blocked_existing_non_user_scope", "scope": plugin.get("scope")}
        installed_version = plugin.get("version") if plugin else None
        enabled = bool(plugin and plugin.get("enabled", True))
        if plugin and installed_version == expected:
            result.update(plugin_source_readback(host, plugin, repo))
            if result["source_readback"] in {"mismatch", "unavailable"}:
                return {**result, "status": "blocked_plugin_source_mismatch"}
        if plugin and installed_version == expected and enabled:
            status = "installed_verified"
        elif host == "claude-code" and plugin and installed_version == expected:
            status = "needs_enable"
        else:
            status = "needs_update" if plugin else "ready_to_install"
        return {**result, "status": status, "marketplace_registered": market is not None,
                "installed_version": installed_version, "enabled": enabled}
    except HostSetupError as error:
        return {**result, "status": "blocked_host_query", "reason": str(error)}


def link_claude_skill(home: Path, repo: Path) -> dict:
    """Expose the already verified standalone source; never overwrite another skill."""
    source = home / ".agents/skills" / PLUGIN
    target = home / ".claude/skills" / PLUGIN
    source_contract = source / "SKILL.md"
    if not source_contract.is_file():
        return {"status": "standalone_setup_pending"}
    if source_contract.read_bytes() != (repo / "SKILL.md").read_bytes():
        return {"status": "standalone_source_not_current", "path": str(source)}
    if target.exists() or target.is_symlink():
        if target.resolve() == source.resolve():
            return {"status": "already_linked", "path": str(target)}
        return {"status": "blocked_existing_skill", "path": str(target)}
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(source, target_is_directory=True)
    except OSError as error:
        return {"status": "link_unavailable", "path": str(target), "reason": type(error).__name__}
    return {"status": "linked", "path": str(target)}


def install_cli_host(host: str, repo: Path, approved: bool, runner: Callable = command,
                     which: Callable = shutil.which, home: Path | None = None) -> dict:
    before = inspect_cli_host(host, repo, runner, which)
    if not approved:
        return {**before, "status": "approval_required", "observed_status": before["status"]}
    if before["status"] not in {"ready_to_install", "needs_update", "needs_enable", "installed_verified"}:
        return before
    executable = host_command(host, which)
    if not executable:
        return {**before, "status": "cli_missing"}
    try:
        if before["status"] == "ready_to_install" and not before["marketplace_registered"]:
            run_checked([executable, "plugin", "marketplace", "add", str(repo.resolve())], runner)
            market = exact_marketplace(marketplace_entries(host, executable, runner))
            if not market or not marketplace_source_matches(market, repo):
                raise HostSetupError("marketplace registration did not verify the intended Studio source")
        if before["status"] == "ready_to_install":
            verb = "add" if host == "codex" else "install"
            args = [executable, "plugin", verb, PLUGIN_ID]
            if host == "claude-code":
                args += ["--scope", "user"]
            run_checked(args, runner)
        elif before["status"] == "needs_update":
            # Do not replace an existing marketplace or uninstall a user's plugin.
            # Only a verified same-source entry can use the host's official update.
            market = exact_marketplace(marketplace_entries(host, executable, runner))
            if not market or not marketplace_source_matches(market, repo):
                raise HostSetupError("marketplace changed during setup")
            source = market.get("marketplaceSource") or {}
            local_codex = host == "codex" and isinstance(source, dict) and source.get("sourceType") == "local"
            if not local_codex:
                refresh = "upgrade" if host == "codex" else "update"
                run_checked([executable, "plugin", "marketplace", refresh, MARKETPLACE], runner)
            verb = "add" if host == "codex" else "update"
            run_checked([executable, "plugin", verb, PLUGIN_ID], runner)
        after = inspect_cli_host(host, repo, runner, which)
        if host == "claude-code" and after["status"] == "needs_enable":
            run_checked([executable, "plugin", "enable", PLUGIN_ID, "--scope", "user"], runner)
            after = inspect_cli_host(host, repo, runner, which)
        if after["status"] != "installed_verified":
            return {**after, "status": "install_not_verified", "observed_status": after["status"]}
        result = {**after, "status": "already_installed" if before["status"] == "installed_verified" else "installed_verified"}
        if host == "claude-code":
            result["standalone_skill"] = link_claude_skill(home or Path.home(), repo)
            result["onboarding"] = "In a new local Claude Code session, invoke /caplin-theory-pedagogy-studio:setup."
        else:
            result["onboarding"] = "Open a new local Codex session, select the Studio plugin, and run its Setup skill."
        return result
    except HostSetupError as error:
        return {**before, "status": "blocked_host_install", "reason": str(error)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=HOSTS, action="append", required=True,
                        help="explicitly select one or more clients")
    parser.add_argument("--install", action="store_true", help="opt in to local host installation; default is plan only")
    parser.add_argument("--perplexity-zip", type=Path, help="optional recipient-selected path for the portable Perplexity ZIP")
    args = parser.parse_args()
    try:
        manifest = install_sources.verify_manifest()
        results=[]
        for host in dict.fromkeys(args.host):
            if host == "perplexity-computer":
                from perplexity_host import inspect_perplexity, install_perplexity
                result = install_perplexity(REPO, device="here", approved=True, zip_path=args.perplexity_zip) if args.install else inspect_perplexity(REPO, device="here")
            else:
                result = install_cli_host(host, REPO, True) if args.install else inspect_cli_host(host, REPO)
            results.append(result)
        print(json.dumps({"source_version":manifest["studio_version"],"mode":"install" if args.install else "plan", "hosts":results},ensure_ascii=False,indent=2))
        return 2 if any(r["status"].startswith("blocked") or r["status"] in {"install_not_verified","manual_handoff_required","cli_missing"} for r in results) else 0
    except (OSError,ValueError,KeyError,TypeError) as error:
        print(json.dumps({"status":"blocked", "reason":str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

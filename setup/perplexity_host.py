#!/usr/bin/env python3
"""Perplexity Computer host handoff for the portable Studio plugin."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import zipfile


REPO = Path(__file__).resolve().parents[1]
REPOSITORY_URL = "https://github.com/dev-james0723/caplin-theory-pedagogy-studio"
PLUGIN_PATH = "plugins/caplin-theory-pedagogy-studio"
PLUGIN_NAME = "caplin-theory-pedagogy-studio"
PLUGINS_URL = "https://www.perplexity.ai/plugins"
IMPORT_DOC = "https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin"
CLI_DOC = "https://www.perplexity.ai/help-center/en/articles/2026121102-use-computer-from-your-terminal-with-the-perplexity-cli"
DEVICE_DOC = "https://www.perplexity.ai/help-center/en/articles/2026121105-connect-a-device-with-the-perplexity-cli"
CLI_COMMANDS_DOC = "https://github.com/perplexityai/perplexity/blob/main/docs/reference/cli-commands.md"
MAX_FILES = 1000
MAX_BYTES = 20_000_000
MAX_SKILLS = 32
SKILL_NAME_PATTERN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?")
VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?")


def _child(root: Path, relative: str) -> Path:
    path = root / relative
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"missing or unsafe plugin file: {relative}")
    return path


def _skill_name(path: Path) -> str:
    """Validate the simple scalar front matter used by the Studio skills."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"missing YAML front matter: {path.name}")
    front_matter = lines[1:lines.index("---", 1)]
    fields = {}
    for key in ("name", "description"):
        values = [line.split(":", 1)[1].strip() for line in front_matter if line.startswith(f"{key}:")]
        if len(values) != 1 or not values[0]:
            raise ValueError(f"missing or duplicate skill {key}: {path.parent.name}")
        value = values[0]
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid skill {key}: {path.parent.name}") from exc
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        elif value.lower() in {"null", "~", "true", "false"} or value.startswith((">", "|")):
            raise ValueError(f"expected simple scalar skill {key}: {path.parent.name}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"invalid skill {key}: {path.parent.name}")
        fields[key] = value
    name = fields["name"]
    if (len(name) > 64 or not SKILL_NAME_PATTERN.fullmatch(name) or "--" in name
            or len(fields["description"]) > 1024):
        raise ValueError(f"skill name or description exceeds Perplexity limits: {name}")
    return name


def _package(repo_root: Path) -> tuple[Path, dict, list[tuple[Path, int]]]:
    repo_root = repo_root.expanduser().resolve()
    root = repo_root / PLUGIN_PATH
    if root.is_symlink() or not root.is_dir() or not root.resolve().is_relative_to(repo_root):
        raise ValueError("portable plugin folder is missing or unsafe")
    manifest = json.loads(_child(root, "plugin.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("name") != PLUGIN_NAME:
        raise ValueError("the package is not Caplin Theory Pedagogy Studio")
    version = manifest.get("version")
    description = manifest.get("description", "")
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError("missing or invalid portable plugin version")
    if not isinstance(description, str) or len(description) > 1024:
        raise ValueError("invalid plugin description")
    if any((root / name).exists() or (root / name).is_symlink() for name in ("mcp.json", ".mcp.json", ".app.json")):
        raise ValueError("unexpected connector manifest; Studio is a skills-only package")
    if any(manifest.get(name) for name in ("apps", "mcpServers")):
        raise ValueError("unexpected connector declaration; Studio is a skills-only package")

    files = []
    for path in sorted(root.rglob("*")):
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise ValueError(f"unsafe symlink: {path.relative_to(root)}")
        if stat.S_ISDIR(mode):
            continue
        if not stat.S_ISREG(mode):
            raise ValueError(f"unsafe file type: {path.relative_to(root)}")
        relative = path.relative_to(root)
        if any(part in {".git", "__pycache__", "node_modules", ".venv", ".env"} for part in relative.parts):
            raise ValueError(f"unexpected local or private package entry: {relative}")
        files.append((relative, path.stat().st_size))
        if len(files) > MAX_FILES:
            raise ValueError("package exceeds the Perplexity file limit")
    total = sum(size for _, size in files)
    if total > MAX_BYTES:
        raise ValueError("package exceeds the Perplexity 20 MB uncompressed limit")
    skills = [_skill_name(path) for path in sorted((root / "skills").glob("*/SKILL.md"))]
    if (not skills or len(skills) > MAX_SKILLS or len(set(skills)) != len(skills)
            or not {"setup", "caplin-studio"}.issubset(skills)):
        raise ValueError("required Studio skills missing or duplicated, or too many skills")
    if sum(relative.name == "SKILL.md" for relative, _ in files) != len(skills):
        raise ValueError("unexpected nested skill manifest")
    return root, {"status": "structurally_verified", "name": PLUGIN_NAME, "version": version,
                  "skill_names": skills, "file_count": len(files), "uncompressed_bytes": total,
                  "max_files": MAX_FILES, "max_uncompressed_bytes": MAX_BYTES,
                  "max_skills": MAX_SKILLS}, files


def _cli() -> dict:
    # The Search API executable pplx is unrelated. Only inspect the Computer CLI.
    executable = shutil.which("perplexity")
    if executable is None:
        return {"available": False, "version": None, "device_flag_verified": False,
                "probe_status": "not_installed"}
    result = {"available": True, "version": None, "device_flag_verified": False,
              "probe_status": "help_unverified"}
    try:
        version = subprocess.run([executable, "--version"], capture_output=True, text=True,
                                 errors="replace", stdin=subprocess.DEVNULL, timeout=5, check=False)
        if version.returncode == 0:
            match = re.search(r"\b[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?\b", version.stdout)
            if match:
                result["version"] = match.group()
        help_result = subprocess.run([executable, "computer", "--help"], capture_output=True,
                                     text=True, errors="replace", stdin=subprocess.DEVNULL,
                                     timeout=5, check=False)
        if help_result.returncode == 0 and "--device" in help_result.stdout:
            result["device_flag_verified"] = True
            result["probe_status"] = "version_and_help_read" if result["version"] else "help_read"
    except (OSError, subprocess.TimeoutExpired):
        result["probe_status"] = "probe_unavailable"
    return result


def inspect_perplexity(repo_root: str | Path = REPO, *, device: str = "here") -> dict:
    """Inspect the local package and Computer CLI without account access."""
    repository_path = Path(repo_root).expanduser().resolve()
    system = platform.system()
    machine = platform.machine().lower()
    supported = (
        system in {"Darwin", "Linux", "Windows"}
        and machine in {"x86_64", "amd64", "arm64", "aarch64"}
    )
    result = {
        "host": "perplexity-computer", "status": "manual_handoff_required", "device": device,
        "plugin_version": None, "plugin_folder_url": f"{REPOSITORY_URL}/tree/main/{PLUGIN_PATH}",
        "release_plugin_folder_url": None, "publication_status": "not_checked",
        "plugins_url": PLUGINS_URL, "platform": {"system": system, "architecture": machine,
                                                   "cli_platform_supported": supported},
        "cli_available": False, "cli": {"available": False, "probe_status": "not_checked"},
        "local_session_command": None, "package": None, "account_imported": False,
        "documentation": [IMPORT_DOC, CLI_DOC, DEVICE_DOC, CLI_COMMANDS_DOC],
        "steps": [
            "Sign into Perplexity Computer and confirm your plan and any organization plugin permissions.",
            "Open Plugins, select Add custom, then Import plugin from GitHub; use the version-matching public plugin folder URL, or Upload plugin or skill with the prepared ZIP.",
            "Verify the Studio plugin appears under Installed and contains caplin-studio and setup. For an existing copy, use More actions → Replace file and review the proposed update before proceeding.",
            "Select this computer's local execution device using /devices in a Computer session. The CLI can start on this device with --device here. Do not run Studio setup on Perplexity Cloud.",
            "Invoke the Studio setup skill and paste the matching English or Traditional Chinese Setup Prompt; complete any user-owned local permissions and runtime checks.",
        ],
        "limitations": [
            "The official Perplexity CLI documents account/catalog and skill/chat migration commands, but no current noninteractive custom-plugin import command. The account owner completes the plugin import in the Plugins UI.",
            "The local adapter does not access credentials, upload a plugin, import a Codex or Claude account's existing skills, start a metered session, or connect devices.",
            "Choose a local device explicitly; Perplexity cloud orchestration and local tool execution are different. The desktop runtime has its own platform-specific constraints.",
            "The main folder URL is a live repository location, not a verified version pin. Use the release URL only after the matching tag is published; otherwise inspect the live main manifest before importing.",
        ],
    }
    try:
        _, package, _ = _package(repository_path)
    except (OSError, ValueError) as exc:
        result.update(status="blocked_package_invalid", package={"status": "invalid", "error": str(exc)})
        return result
    result["package"] = package
    result["plugin_version"] = package["version"]
    result["release_plugin_folder_url"] = f"{REPOSITORY_URL}/tree/v{package['version']}/{PLUGIN_PATH}"
    if device != "here":
        result["status"] = "blocked_local_device_required"
        return result
    cli = _cli()
    result["cli"] = cli
    result["cli_available"] = cli["available"]
    if supported:
        result["local_session_command"] = ["perplexity", "computer", "--device", "here", "-C", str(repository_path)]
    if not cli["available"]:
        result["steps"].append("If needed, follow the official Perplexity CLI installation page, sign in yourself, and start a local session. An existing Computer desktop session with local tools can also be used.")
    return result


def _make_zip(root: Path, files: list[tuple[Path, int]], destination: Path) -> dict:
    target = destination.expanduser().absolute()
    if target.suffix.lower() != ".zip":
        raise ValueError("choose a .zip destination")
    if target.resolve().is_relative_to(root.resolve()):
        raise ValueError("choose a ZIP destination outside the plugin source folder")
    if target.exists() or target.is_symlink():
        raise FileExistsError("the ZIP destination already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with zipfile.ZipFile(target, mode="x", compression=zipfile.ZIP_DEFLATED) as archive:
            created = True
            for relative, size in files:
                path = _child(root, relative.as_posix())
                data = path.read_bytes()
                if len(data) != size:
                    raise ValueError(f"plugin changed during packaging: {relative}")
                archive.writestr(relative.as_posix(), data)
        with zipfile.ZipFile(target) as archive:
            if archive.testzip() is not None or archive.namelist() != [path.as_posix() for path, _ in files]:
                raise ValueError("ZIP readback verification failed")
        return {"status": "verified_created", "path": str(target), "file_count": len(files),
                "uncompressed_bytes": sum(size for _, size in files),
                "archive_bytes": target.stat().st_size, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    except (OSError, ValueError, zipfile.BadZipFile):
        if created:
            target.unlink(missing_ok=True)
        raise


def install_perplexity(repo_root: str | Path = REPO, *, device: str = "here", approved: bool = False,
                       zip_path: str | Path | None = None) -> dict:
    """Prepare an account-owner UI handoff, optionally creating a plugin-only ZIP."""
    result = inspect_perplexity(repo_root, device=device)
    if result["status"] != "manual_handoff_required" or zip_path is None:
        return result
    if not approved:
        result["archive"] = {"status": "approval_required"}
        return result
    try:
        root, package, files = _package(Path(repo_root))
        if package != result["package"]:
            raise ValueError("plugin package changed after inspection")
        result["archive"] = _make_zip(root, files, Path(zip_path))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        result["archive"] = {"status": "blocked", "error": str(exc)}
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO)
    parser.add_argument("--device", default="here", help="Studio's local tool execution requires here")
    parser.add_argument("--install", action="store_true", help="explicitly authorize optional local ZIP preparation; account import stays manual")
    parser.add_argument("--zip-path", type=Path, help="create a new plugin-only ZIP at this path with --install")
    args = parser.parse_args()
    result = install_perplexity(args.repo_root, device=args.device, approved=args.install, zip_path=args.zip_path)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 2 if result["status"].startswith("blocked_") or result.get("archive", {}).get("status") in {"approval_required", "blocked"} else 0


if __name__ == "__main__":
    raise SystemExit(main())

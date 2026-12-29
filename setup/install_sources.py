#!/usr/bin/env python3
"""Verify and install public Studio sources and companion packages in the recipient's account."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import urllib.request
import webbrowser

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "setup/source-package-manifest.json"
FRAMEWORK_SHA = "4962379278ade82269e72fe901cfde51c73ca688"
FRAMEWORK_TREE = "0627f83a80a6becff61ec00732e3fc08cb91bbf5"
ASSIGNMENT_SHA = "8a4635e5cbef4058444a906e27d606cb952e4ecb"
ASSIGNMENT_TREE = "2f145e0da7f523bdba3ee9d50986fa2aedd02e42"
FONT_URL = "https://raw.githubusercontent.com/dev-james0723/simon-skills/3ad0a25127c17da48a0e869c9efbf4136c40848b/skills/whiteboard-video/assets/fonts/Xiaolai-Regular.ttf"
FONT_SHA = "e2f68daf0e72777a8cf58bc83de1b98634b251e537ddbfca24b0ae50d1802da2"
FONT_SIZE = 22220806

DESTINATIONS = {
    "studio": ".agents/skills/caplin-theory-pedagogy-studio",
    "score-harmony-analyzer": ".codex/skills/score-harmony-analyzer",
    "james-simplistic-ppt-skill": ".agents/skills/james-simplistic-ppt-skill",
    "james-spoken-script": ".agents/skills/james-spoken-script",
    "whiteboard-video": ".codex/skills/whiteboard-video",
    "video-common": ".codex/skills/video-common",
    "pptxgenjs-cjs-runtime": ".local/share/caplin-theory-pedagogy-studio/runtime/pptxgenjs-cjs-runtime",
    "mochi-node-lock": ".local/share/caplin-mochi-runtime/whiteboard-v3",
    "guide": ".local/share/caplin-theory-pedagogy-studio/guide",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_relative(value: str) -> Path:
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"unsafe package path: {value}")
    return Path(*path.parts)


def verify_manifest() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    seen = set()
    for entry in manifest["files"]:
        source = safe_relative(entry["source"])
        if source in seen:
            raise ValueError(f"duplicate source manifest path: {source}")
        seen.add(source)
        path = REPO / source
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"missing or unsafe source file: {source}")
        data = path.read_bytes()
        if len(data) != entry["size"] or digest(data) != entry["sha256"]:
            raise ValueError(f"source checksum mismatch: {source}")
        if entry.get("package"):
            if entry["package"] not in DESTINATIONS:
                raise ValueError(f"unknown source package: {entry['package']}")
            safe_relative(entry["target"])
    return manifest


def checked_font(local_font: Path | None) -> bytes:
    if local_font is not None:
        data = local_font.expanduser().read_bytes()
    else:
        # Fixed source, exact revision, exact byte count, no mutable remote code.
        with urllib.request.urlopen(FONT_URL, timeout=90) as response:
            data = response.read(FONT_SIZE + 1)
    if len(data) != FONT_SIZE or digest(data) != FONT_SHA:
        raise ValueError("Mochi font size/hash differs from the verified public source")
    return data


def package_files(manifest: dict, name: str, framework: Path, interpreter: Path,
                  assignment: Path, local_font: Path | None) -> dict[Path, tuple[bytes, int]]:
    files = {}
    for entry in manifest["files"]:
        if entry.get("package") != name:
            continue
        source = REPO / safe_relative(entry["source"])
        target = safe_relative(entry["target"])
        if target in files:
            raise ValueError(f"duplicate destination in {name}: {target}")
        files[target] = (source.read_bytes(), 0o755 if entry.get("executable") else 0o644)
    if not files:
        raise ValueError(f"source package is empty: {name}")
    if name == "studio":
        for filename, updates in (
            ("runtime.json", {"framework_root": str(framework), "python_runtime": str(interpreter), "assignment_framework_root": str(assignment)}),
            ("learning-pack-runtime.json", {"repository": str(framework), "python": str(interpreter)}),
        ):
            rel = Path(filename)
            config = json.loads(files[rel][0])
            config.update(updates)
            files[rel] = ((json.dumps(config, indent=2) + "\n").encode(), 0o644)
    if name in {"whiteboard-video", "video-common"}:
        files[Path("LICENSE")] = ((REPO / "runtime-sources/simon-skills/LICENSE").read_bytes(), 0o644)
    if name == "whiteboard-video":
        files[Path("assets/fonts/Xiaolai-Regular.ttf")] = (checked_font(local_font), 0o644)
    return files


def install_package(manifest: dict, name: str, home: Path, framework: Path,
                    interpreter: Path, assignment: Path, local_font: Path | None) -> dict:
    target = home / DESTINATIONS[name]
    # Reuse a byte-verified installed font when present, avoiding repeat downloads.
    installed_font = target / "assets/fonts/Xiaolai-Regular.ttf"
    if name == "whiteboard-video" and local_font is None and installed_font.is_file():
        local_font = installed_font
    try:
        files = package_files(manifest, name, framework, interpreter, assignment, local_font)
    except (OSError, ValueError) as error:
        return {"package": name, "path": str(target), "status": "blocked_dependency", "reason": str(error)}
    if target.exists() or target.is_symlink():
        differences = []
        if not target.is_dir():
            differences.append("destination is not a directory")
        else:
            for relative, (data, _) in files.items():
                installed = target / relative
                if not installed.is_file() or digest(installed.read_bytes()) != digest(data):
                    differences.append(relative.as_posix())
        return {"package": name, "path": str(target),
                "status": "already_matches" if not differences else "blocked_existing_installation",
                "differences": differences[:20], "difference_count": len(differences)}
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{target.name}-", dir=target.parent))
    try:
        for relative, (data, mode) in files.items():
            path = stage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(mode)
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"installation appeared during staging: {target}")
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return {"package": name, "path": str(target), "status": "installed_sources", "files": len(files)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="install verified source files; default is verification only")
    parser.add_argument("--home", type=Path, default=Path.home(), help="recipient home or isolated test home")
    parser.add_argument("--framework-root", type=Path)
    parser.add_argument("--assignment-framework-root", type=Path)
    parser.add_argument("--python", type=Path)
    parser.add_argument("--font-source", type=Path, help="reuse a locally available exact pinned Mochi font")
    parser.add_argument("--only", choices=tuple(DESTINATIONS), action="append")
    parser.add_argument("--open-guide", action="store_true", help="open the installed offline usage guide")
    parser.add_argument("--guide-language", choices=("en", "zh-Hant-HK"), help="open the guide in the chosen language")
    args = parser.parse_args()
    try:
        manifest = verify_manifest()
        home = args.home.expanduser().resolve()
        framework = (args.framework_root or home / ".local/share/caplin-theory-pedagogy-studio/runtime/tutor-framework").expanduser().absolute()
        assignment = (args.assignment_framework_root or home / ".local/share/caplin-theory-pedagogy-studio/runtime/tutor-framework-assignment").expanduser().absolute()
        interpreter = (args.python or home / ".local/share/theory-pedagogy-assistant-runtime/.venv/bin/python").expanduser().absolute()
        selected = list(dict.fromkeys(args.only or DESTINATIONS))
        results = [install_package(manifest, name, home, framework, interpreter, assignment, args.font_source) for name in selected] if args.install else []
        guide = home / DESTINATIONS["guide"] / "index.html"
        guide_url = guide.resolve().as_uri()
        if args.guide_language:
            guide_url += "?lang=" + args.guide_language
        guide_result = {"path": str(guide), "language": args.guide_language, "open_requested": args.open_guide, "open_dispatched": False}
        if args.open_guide:
            guide_state = next((row["status"] for row in results if row["package"] == "guide"), None)
            if guide.is_file() and guide_state in {None, "already_matches", "installed_sources"}:
                guide_result["open_dispatched"] = bool(webbrowser.open(guide_url, new=2))
        report = {"source_version": manifest["studio_version"],
                  "upstream_base_commit": manifest["upstream_base_commit"],
                  "verified_source_files": len(manifest["files"]),
                  "framework_root": str(framework), "framework_commit_required": FRAMEWORK_SHA,
                  "framework_tree_required": FRAMEWORK_TREE,
                  "assignment_framework_root": str(assignment), "assignment_framework_commit_required": ASSIGNMENT_SHA,
                  "assignment_framework_tree_required": ASSIGNMENT_TREE, "python": str(interpreter),
                  "sources": results, "guide": guide_result, "dependencies_installed_by_this_script": False}
        print(json.dumps(report, indent=2))
        return 2 if any(row["status"].startswith("blocked") for row in results) else 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({"status": "blocked", "error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

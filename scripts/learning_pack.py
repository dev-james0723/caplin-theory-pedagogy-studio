#!/usr/bin/env python3
"""Thin installed entrypoint; all implementation stays in tutor-framework."""
from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path


def _resolve_runtime(root: Path, config: dict) -> tuple[Path, Path, str | None]:
    repo_candidates = [
        os.environ.get("TUTOR_FRAMEWORK_ROOT"),
        config.get("repository"),
        str(Path.home() / "Projects/tutor-framework-theory-pedagogy-runtime-fix-20261118"),
        str(Path.home() / "Projects/tutor-framework-caplin-v36-20261021"),
        str(Path.home() / "Projects/tutor-framework"),
    ]
    py_candidates = [
        config.get("python"),
        str(Path.home() / ".local/share/theory-pedagogy-assistant-runtime/.venv/bin/python"),
        str(Path.home() / ".local/share/global-music-theory-super-skill/runtime/bin/python"),
        sys.executable,
    ]
    repository = None
    for cand in repo_candidates:
        if not cand:
            continue
        p = Path(cand).expanduser()
        if (p / "src/tutor_framework/domains/music/lesson/learning_pack/__main__.py").is_file():
            repository = p.resolve(strict=True)
            break
    if repository is None:
        raise ValueError("authoritative Learning Pack module is missing")

    interpreter = None
    for cand in py_candidates:
        if not cand:
            continue
        p = Path(cand).expanduser().absolute()
        if p.is_file() and os.access(p, os.X_OK):
            interpreter = p
            break
    if interpreter is None:
        raise ValueError("configured Python interpreter is missing or not executable")

    export_setting = config.get("export_runtime")
    if export_setting and not Path(export_setting).expanduser().is_file():
        export_setting = None
    return repository, interpreter, export_setting


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    root = Path(__file__).resolve().parents[1]
    config_file = root / "learning-pack-runtime.json"
    if not config_file.is_file():
        print("Caplin Learning Pack runtime is not configured. Run the repository deployment tool.", file=sys.stderr)
        return 2
    try:
        config = json.loads(config_file.read_text(encoding="utf-8"))
        if set(config) - {"repository", "python", "export_runtime", "release_commit"}:
            raise ValueError("unknown local runtime keys")
        repository, interpreter, export_setting = _resolve_runtime(root, config)
        if export_setting is not None and args and args[0] in {"doctor", "build"}:
            if "--runtime" not in args and "--no-pdf" not in args:
                export = Path(export_setting).expanduser().resolve(strict=True)
                args += ["--runtime", str(export)]
        command = [str(interpreter), "-m", "tutor_framework.domains.music.lesson.learning_pack", *args]
        environment = {**os.environ, "PYTHONPATH": str(repository / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(command, env=environment, check=False).returncode
    except (OSError, ValueError, TypeError, KeyError) as error:
        print("Caplin Learning Pack blocked: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

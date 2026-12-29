#!/usr/bin/env python3
"""Read-only structural and SHA256 verification for James Presentation Skill.

No network, package installation, subprocess, or file writes.
Compatible with Python 3.9+.
"""
from pathlib import Path
import hashlib
import json
import sys

root = Path(__file__).resolve().parent.parent
vendor = root / "vendor" / "guizang-ppt-skill"
manifest = root / "VENDOR_SHA256SUMS.txt"
failures = []

def check(condition, message):
    print(("PASS " if condition else "FAIL ") + message)
    if not condition:
        failures.append(message)

check(root.joinpath("SKILL.md").is_file(), "Personal SKILL.md present")
if root.joinpath("SKILL.md").is_file():
    s = root.joinpath("SKILL.md").read_text(encoding="utf-8")
    check("name: james-simplistic-ppt-skill" in s, "Skill name correct")
    check("c91369c449d34755d320a8b81d0734000d99d1ab" in s, "Pinned upstream SHA recorded")
for name in ["james-design-system.md", "music-pedagogy.md", "acceptance.md", "provenance.md", "dual-output.md", "research-receipt.md", "guizang-style-guide.md", "visual-selection.md", "open-source-designs.md", "open-source-research-receipt.md"]:
    check(root.joinpath("references", name).is_file(), "Personal reference: " + name)
for name in ["scripts/render-dual.mjs", "scripts/qa-dual.py", "scripts/qa-browser.mjs", "scripts/compare-images.mjs", "scripts/inspect-pptx.py", "assets/slide-spec.schema.json", "assets/guizang-style-catalog.json", "examples/listening-example.spec.json", "examples/guizang-editorial.spec.json", "examples/guizang-swiss.spec.json", "tests/test_contract.py", "tests/test_styles.py"]:
    check(root.joinpath(name).is_file(), "Unified output resource: " + name)
for name in ["scripts/template-gallery.mjs", "scripts/template-selection.mjs", "scripts/build-template-gallery.mjs", "assets/template-gallery/index.html", "assets/template-gallery/manifest.json"]:
    check(root.joinpath(name).is_file(), "Visual selection resource: " + name)
try:
    gallery=json.loads(root.joinpath('assets/template-gallery/manifest.json').read_text())
    catalog=json.loads(root.joinpath('assets/guizang-style-catalog.json').read_text())
    check(len(gallery['themes'])==len(catalog['themes'])==15, 'All fifteen visual choices recorded')
    for base,entries in [(root,gallery['source_fingerprints']),(root/'assets/template-gallery',gallery['files'])]:
        for rel,digest in entries.items():
            p=Path(rel)
            if p.is_absolute() or '..' in p.parts or not (base/p).is_file() or hashlib.sha256((base/p).read_bytes()).hexdigest()!=digest:
                failures.append('Visual gallery hash mismatch: '+rel)
    check(not any('Visual gallery hash mismatch' in f for f in failures), 'Visual gallery sources and files match')
except (OSError,KeyError,ValueError):
    check(False, 'Visual gallery manifest readable')
for name in ["LICENSE", "SKILL.md", "assets/template.html", "assets/template-swiss.html",
             "scripts/check-presenter-runtime-sync.mjs",
             "scripts/validate-presenter-mode.mjs",
             "scripts/validate-swiss-deck.mjs"]:
    check(vendor.joinpath(name).is_file(), "Upstream resource: " + name)

if manifest.is_file():
    lines = [line.strip() for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    expected = {}
    for line in lines:
        try:
            digest, rel = line.split("  ", 1)
        except ValueError:
            failures.append("Malformed manifest line")
            continue
        p = Path(rel)
        if (len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
                or p.is_absolute() or ".." in p.parts or rel in expected):
            failures.append("Invalid/duplicate manifest entry: " + rel)
            continue
        expected[rel] = digest
    check(len(expected) == 41, "All 41 upstream files recorded")
    actual = {}
    for p in vendor.rglob("*"):
        if p.is_symlink():
            failures.append("Vendored symlink unexpected: " + str(p))
        if p.is_file():
            rel = p.relative_to(vendor).as_posix()
            actual[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    check(set(actual) == set(expected), "Vendored file inventory matches pinned source")
    check(all(actual.get(key) == value for key, value in expected.items()), "All vendored SHA256 hashes match")
else:
    failures.append("Missing VENDOR_SHA256SUMS.txt")

open_vendor = root / 'vendor' / 'open-source'
open_manifest = root / 'VENDOR_OPEN_SOURCE_SHA256SUMS.txt'
try:
    entries = {}
    for line in open_manifest.read_text(encoding='utf-8').splitlines():
        digest, rel = line.split('  ', 1)
        p = Path(rel)
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest) or p.is_absolute() or '..' in p.parts or rel in entries:
            raise ValueError('Invalid manifest entry')
        entries[rel] = digest
    actual = {}
    for p in open_vendor.rglob('*'):
        if p.is_symlink():
            raise ValueError('Unexpected vendored symlink')
        if p.is_file():
            actual[p.relative_to(open_vendor).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    check(entries == actual and len(entries) > 0, 'Open-source references and licenses match their pinned hashes')
    for name in ['slidecraft/LICENSE','editorial-pptx-deck/LICENSE']:
        check((open_vendor / name).is_file(), 'Open-source license: ' + name)
except (OSError, ValueError):
    check(False, 'Open-source reference inventory readable and valid')

if "--check-links" in sys.argv:
    target = Path.home() / ".agents" / "skills" / "james-simplistic-ppt-skill"
    check(target.resolve() == root, "Global shared installation path matches")
    codex=Path.home() / ".codex" / "skills" / "james-simplistic-ppt-skill"
    check(codex.is_symlink() and codex.resolve()==root, 'Global Codex skill link matches')
    for dest in [Path.home() / ".claude" / "skills" / "james-simplistic-ppt-skill",
                 Path.home() / ".gemini" / "skills" / "james-simplistic-ppt-skill",
                 Path.home() / ".cursor" / "skills" / "james-simplistic-ppt-skill"]:
        if dest.exists() or dest.is_symlink():
            check(dest.is_symlink() and dest.resolve() == root, "Existing global agent link: " + str(dest))

print("RESULT:", "PASS" if not failures else "FAIL", "(" + str(len(failures)) + " failures)")
sys.exit(1 if failures else 0)

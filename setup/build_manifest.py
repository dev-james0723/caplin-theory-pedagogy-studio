#!/usr/bin/env python3
"""Build the source installer manifest from the public repository's scoped source trees."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOTS = {
    "score-harmony-analyzer": "runtime-sources/score-harmony-analyzer",
    "james-simplistic-ppt-skill": "runtime-sources/james-simplistic-ppt-skill",
    "james-spoken-script": "runtime-sources/james-spoken-script",
    "whiteboard-video": "runtime-sources/simon-skills/whiteboard-video",
    "video-common": "runtime-sources/simon-skills/video-common",
    "mochi-node-lock": "runtime-sources/mochi-node-lock",
    "pptxgenjs-cjs-runtime": "runtime-sources/pptxgenjs-cjs-runtime",
    "guide": "guide",
}


def tree(relative):
    return [p for p in (ROOT / relative).rglob('*')
            if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts and p.suffix != '.pyc']


def record(path, package=None, target=None):
    if path.is_symlink():
        raise ValueError(f"unexpected symlink {path}")
    data=path.read_bytes()
    result={"source":path.relative_to(ROOT).as_posix(),"size":len(data),"sha256":hashlib.sha256(data).hexdigest(),"executable":bool(path.stat().st_mode & 0o111)}
    if package:
        result.update({"package":package,"target":target})
    return result


entries=[]
for name in ('README.md','README.zh-Hant.md','SKILL.md','runtime.json','learning-pack-runtime.json','LICENSE','THIRD_PARTY_NOTICES.md'):
    entries.append(record(ROOT/name,'studio',name))
for folder in ('agents','assets','evals','references','scripts','tests'):
    for p in tree(folder):
        entries.append(record(p,'studio',p.relative_to(ROOT).as_posix()))
for package,relative in PACKAGE_ROOTS.items():
    for p in tree(relative):
        entries.append(record(p,package,p.relative_to(ROOT/relative).as_posix()))
for name in ('runtime-sources/simon-skills/LICENSE','runtime-sources/assignment-engine-portability.patch','PRIVACY.md','SUPPORT.md','TERMS.md','.agents/plugins/marketplace.json','.claude-plugin/marketplace.json','.gitattributes'):
    entries.append(record(ROOT/name))
for folder in ('plugins','setup'):
    for p in tree(folder):
        if p.name != 'source-package-manifest.json' and p.name != 'previous-source-manifest.json':
            entries.append(record(p))
entries.sort(key=lambda item:item['source'])
assert len({item['source'] for item in entries})==len(entries)
manifest={'studio_version':'1.1.1','upstream_base_commit':'bf7b30f4bed36cec0f00e286d524ada923688c00','upstream_base_tree':'47c83ce9551291fd1137a8908fad1fe7fec502a2','external_assets':json.loads((ROOT/'setup/external-assets.json').read_text())['assets'],'files':entries}
(ROOT/'setup/source-package-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
print('Verified manifest sources:',len(entries),'bytes:',sum(e['size'] for e in entries))

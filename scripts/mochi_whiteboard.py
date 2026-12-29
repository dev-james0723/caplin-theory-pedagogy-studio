#!/usr/bin/env python3
"""Bootstrap the verified Mochi rendering route, never invoke AI CLI or remote TTS."""
import argparse, hashlib, json, os, pathlib, shlex, shutil, subprocess, sys
H=pathlib.Path.home()
C=pathlib.Path(__file__).resolve().parents[1]
A=C/'assets/mochi-whiteboard-v3-adapter'
packaged_whiteboard=C.parents[2]/'setup/references/runtime-sources/simon-skills/whiteboard-video'
W=pathlib.Path(os.environ.get('MOCHI_WHITEBOARD_SOURCE', str(packaged_whiteboard if packaged_whiteboard.is_dir() else H/'.codex/skills/whiteboard-video'))).expanduser().resolve()
R=pathlib.Path(os.environ.get('MOCHI_RUNTIME_ROOT', str(H/'.local/share/caplin-mochi-runtime/whiteboard-v3'))).expanduser().resolve()
M=json.loads((A/'baseline.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def matches(p, expected):return p.is_file() and sha(p)==expected

def browser_path():
    if os.environ.get('MOCHI_CHROMIUM_EXECUTABLE'):
        return pathlib.Path(os.environ['MOCHI_CHROMIUM_EXECUTABLE']).expanduser().resolve()
    cache_setting=os.environ.get('PLAYWRIGHT_BROWSERS_PATH')
    cache=H/'Library/Caches/ms-playwright'
    if cache_setting=='0':
        cache=R/'node_modules/playwright-core/.local-browsers'
    elif cache_setting:
        cache=pathlib.Path(cache_setting).expanduser()
    candidates=sorted((cache/('chromium_headless_shell-'+M['tested_chromium_revision'])).glob('*/chrome-headless-shell'))
    return candidates[0].resolve() if candidates else None

def probe(command):
    try:
        result=subprocess.run(command, capture_output=True, text=True, check=True, timeout=30)
        return result.stdout.strip(), None
    except (OSError, subprocess.SubprocessError) as error:
        detail=getattr(error, 'stderr', '') or str(error)
        if isinstance(detail,bytes):detail=detail.decode(errors='replace')
        lines=detail.strip().splitlines()
        return None, (' / '.join(lines[-2:])[:600] if lines else type(error).__name__)

def doctor():
    errors=[]
    for n,v in M['upstream_files'].items():
        p=W/'lib'/n
        if not matches(p,v):errors.append('upstream drift: '+n)
    for required in ('bin/wb','references/dsl.md','references/scene-patterns.md','assets/fonts/Xiaolai-Regular.ttf','assets/fonts/OFL.txt'):
        if not (W/required).is_file():errors.append('upstream component missing: '+required)
    if not matches(C/'assets/mochi-character-sheet.png',M['master_sha256']):errors.append('canonical master changed or missing; revalidate poses')
    for n,v in M['poses'].items():
        if not matches(A/'poses'/n,v):errors.append('pose hash mismatch: '+n)
    for n,v in M['adapted'].items():
        if not matches(A/'lib'/n,v['adapter_sha256']):errors.append('adapter hash mismatch: '+n)
    for n,v in M.get('helper_files',{}).items():
        if not matches(A/n,v):errors.append('helper hash mismatch: '+n)
    for t in ('node','swift','swiftc','ffmpeg','ffprobe'):
        if not shutil.which(t):errors.append('missing '+t)
    lock_path=R/'package-lock.json'
    if not (R/'package.json').is_file() or not matches(lock_path,M['runtime_package_lock_sha256']):
        errors.append('verified local dependency snapshot missing or drifted')
    else:
        for name,expected in json.loads(lock_path.read_text())['packages'].items():
            if not name:continue
            try:
                installed=json.loads((R/name/'package.json').read_text())
                valid=installed.get('version')==expected['version']
            except (OSError,ValueError,KeyError):
                valid=False
            if not valid:errors.append('runtime dependency missing or drifted: '+name)
    browser=browser_path()
    browser_version=None
    if not browser or not browser.is_file() or not os.access(browser,os.X_OK):
        errors.append('verified Chromium executable unavailable')
    else:
        browser_version,reason=probe([str(browser),'--version'])
        if reason or not browser_version or browser_version.split()[-1]!=M['tested_chromium_version']:
            errors.append('Chromium version mismatch or unavailable: '+str(reason or browser_version))
    voice=None
    if sys.platform!='darwin':
        errors.append('Mochi native speech and sampled piano require macOS AVFoundation')
    elif shutil.which('swift') and matches(A/'voice-and-music.swift',M['helper_files']['voice-and-music.swift']):
        voice,reason=probe(['swift',str(A/'voice-and-music.swift'),'--doctor'])
        if reason:errors.append('local teaching voice validation failed: '+reason)
    if not pathlib.Path('/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls').is_file():errors.append('sampled piano bank unavailable')
    return {'status':'blocked' if errors else 'ready','errors':errors,'whiteboard_source':str(W),'runtime_root':str(R),'chromium':str(browser) if browser else None,'chromium_version':browser_version,'voice':voice,'version':M['version'],'note':'Dependency readiness is not a render or perceptual QA pass.'}
def input_fingerprint(root):
    paths=[root/'lesson/lesson-data.json',root/'lesson/scenes.js',root/'engine/config.json',root/'engine/lib/scene-dsl.js',root/'engine/lib/render.js',root/'engine/lib/render.html',root/'engine/lib/captions.cjs',root/'engine/lib/paths.cjs',root/'engine/bin/wb',root/'engine/package-lock.json',root/'adapter-receipt.json',root/'voice-and-music.swift',root/'assemble-audio.py']
    for folder in (root/'lesson/assets',root/'build/lesson/work/audio',root/'lesson/audio-source',root/'lesson/scenes'):
        if folder.is_dir():paths.extend(p for p in folder.rglob('*') if p.is_file())
    hashes={str(p.relative_to(root)):sha(p) for p in sorted(set(paths))}
    return hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
def record_pilot(root,scene,visual,perceptual):
    if not visual.strip():raise SystemExit('Actual visual review note required')
    if not scene or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in scene):raise SystemExit('Invalid stable scene ID')
    f=root/'build/lesson/work/out'/(scene+'.mp4')
    audio=root/'build/lesson/work/audio'/(scene+'.json')
    if not f.is_file() or not audio.is_file():raise SystemExit('Actual rendered pilot and measured timing required')
    q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(f)]))
    v=next(x for x in q['streams'] if x['codec_type']=='video');a=next(x for x in q['streams'] if x['codec_type']=='audio')
    t=json.loads(audio.read_text())
    if (v['width'],v['height'],v['r_frame_rate'],a['sample_rate'])!=(1920,1080,'24/1','48000') or abs(float(q['format']['duration'])-(t['duration']+.75))>=.18:raise SystemExit('Pilot media/timing mismatch')
    if not t.get('exactCues') or not t.get('windows'):raise SystemExit('Missing measured cue/window evidence')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(f),'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
    qa=root/'pilot-qa';qa.mkdir(exist_ok=True)
    stored=qa/'approved-pilot.mp4';shutil.copy2(f,stored)
    receipt={'status':'technical_pilot_pass_visual_review_recorded','scene':scene,'input_fingerprint':input_fingerprint(root),'video_sha256':sha(stored),'duration':float(q['format']['duration']),'visual_review_attestation':visual,'perceptual_review':perceptual,'note':'Visual/perceptual claims are reviewer attestations, not inferred from media checks. This gate is not final music validation.'}
    (qa/'pilot-gate.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
    print(json.dumps(receipt,ensure_ascii=False))
def verify_pilot(root):
    qa=root/'pilot-qa';r=qa/'pilot-gate.json';f=qa/'approved-pilot.mp4'
    if not r.is_file() or not f.is_file():raise SystemExit('Full Mochi render blocked: actual current pilot and review receipt required')
    d=json.loads(r.read_text())
    if d.get('status')!='technical_pilot_pass_visual_review_recorded' or not d.get('visual_review_attestation') or d.get('input_fingerprint')!=input_fingerprint(root) or d.get('video_sha256')!=sha(f):raise SystemExit('Full Mochi render blocked: stale or invalid pilot receipt; re-render and review changed revision')
    print('Current Mochi pilot gate verified')
def init(root):
    p=doctor()
    if p['errors']:raise SystemExit(json.dumps(p,indent=2))
    if root.exists():raise SystemExit('Use a new revision directory; refusing overwrite')
    root.mkdir(parents=True)
    e=root/'engine';e.mkdir()
    for n in ('lib','bin','references'):
        shutil.copytree(W/n,e/n)
    (e/'assets').mkdir()
    shutil.copytree(W/'assets/fonts',e/'assets/fonts')
    for n in ('package.json','package-lock.json'):
        shutil.copy2(R/n,e/n)
    (e/'node_modules').symlink_to(R/'node_modules',target_is_directory=True)
    for n in M['adapted']:shutil.copy2(A/'lib'/n,e/'lib'/n)
    shutil.copy2(A/'config.json',e/'config.json')
    # Guard all generic social-video commands, especially remote TTS, Codex
    # image generation and auto-clean. Only isolated local steps are allowed.
    b=e/'bin/wb';s=b.read_text()
    marker='cmd="$1"; shift || true'
    assert marker in s
    guard='''
invalid() { echo "Blocked in Mochi local teaching mode: $cmd. Use the current lesson, an optional stable scene ID, and verified local audio." >&2; exit 64; }
case "$cmd" in
  list) [ "$#" -eq 0 ] || invalid ;;
  scenes) [ "$#" -eq 1 ] || invalid ;;
  stills|render)
    [ "$#" -ge 1 ] && [ "$#" -le 2 ] || invalid
    if [ "$#" -eq 2 ]; then
      case "$2" in ''|--*|*[!a-zA-Z0-9_-]*) invalid ;; esac
    fi ;;
  *) invalid ;;
esac
if [ "$cmd" != list ]; then
  project=$(resolve "$1") || invalid
  project=$(cd "$project" && pwd -P) || invalid
  expected=$(cd "$ROOT/../lesson" && pwd -P) || invalid
  [ "$project" = "$expected" ] || invalid
fi
if [ "$cmd" = render ] && [ "$#" -eq 1 ]; then
  '''+shlex.quote(sys.executable)+' '+shlex.quote(str(pathlib.Path(__file__).resolve()))+''' verify-pilot "$ROOT/.." || exit 65
fi
export MOCHI_CHROMIUM_EXECUTABLE='''+shlex.quote(p['chromium'])
    s=s.replace(marker,marker+guard)
    b.write_text(s);b.chmod(0o755)
    lesson=root/'lesson';lesson.mkdir()
    shutil.copytree(A/'poses',lesson/'assets')
    for n in ('voice-and-music.swift','assemble-audio.py'):
        shutil.copy2(A/n,root/n)
    (root/'adapter-receipt.json').write_text(json.dumps({'doctor':p,'baseline':M,'source_status':'not yet supplied','pilot_status':'not run'},indent=2,ensure_ascii=False))
    print('Initialized isolated project:',root)
if __name__=='__main__':
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='cmd',required=True);sub.add_parser('doctor');i=sub.add_parser('init');i.add_argument('workspace',type=pathlib.Path)
    v=sub.add_parser('verify-pilot');v.add_argument('workspace',type=pathlib.Path)
    r=sub.add_parser('record-pilot');r.add_argument('workspace',type=pathlib.Path);r.add_argument('scene');r.add_argument('--visual-review',required=True);r.add_argument('--perceptual-review',choices=['passed','validation_unavailable'],default='validation_unavailable')
    a=ap.parse_args()
    if a.cmd=='doctor':
        d=doctor();print(json.dumps(d,indent=2));sys.exit(bool(d['errors']))
    root=a.workspace.expanduser().resolve()
    if a.cmd=='verify-pilot':verify_pilot(root)
    elif a.cmd=='record-pilot':record_pilot(root,a.scene,a.visual_review,a.perceptual_review)
    else:init(root)

#!/usr/bin/env python3
"""Bootstrap the verified Mochi rendering route, never invoke AI CLI or remote TTS."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys
H=pathlib.Path.home()
C=pathlib.Path(__file__).resolve().parents[1]
A=C/'assets/mochi-whiteboard-v3-adapter'
W=H/'.codex/skills/whiteboard-video'
R=H/'.local/share/caplin-mochi-runtime/whiteboard-v3'
M=json.loads((A/'baseline.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def doctor():
    errors=[]
    for n,v in M['upstream_files'].items():
        p=W/'lib'/n
        if not p.is_file() or sha(p)!=v:errors.append('upstream drift: '+n)
    if sha(C/'assets/mochi-character-sheet.png')!=M['master_sha256']:errors.append('canonical master changed; revalidate poses')
    for n,v in M['poses'].items():
        if sha(A/'poses'/n)!=v:errors.append('pose hash mismatch: '+n)
    for n,v in M['adapted'].items():
        if sha(A/'lib'/n)!=v['adapter_sha256']:errors.append('adapter hash mismatch: '+n)
    for n,v in M.get('helper_files',{}).items():
        if sha(A/n)!=v:errors.append('helper hash mismatch: '+n)
    for t in ('node','swift','swiftc','ffmpeg','ffprobe'):
        if not shutil.which(t):errors.append('missing '+t)
    if not (R/'node_modules/playwright').is_dir() or not (R/'package-lock.json').is_file() or sha(R/'package-lock.json')!=M['runtime_package_lock_sha256']:errors.append('verified local dependency snapshot missing or drifted')
    candidates=list((H/'Library/Caches/ms-playwright'/('chromium_headless_shell-'+M['tested_chromium_revision'])).glob('*/chrome-headless-shell'))
    browser=pathlib.Path(os.environ['MOCHI_CHROMIUM_EXECUTABLE']).expanduser() if os.environ.get('MOCHI_CHROMIUM_EXECUTABLE') else (candidates[0] if candidates else None)
    if not browser or not browser.is_file() or not os.access(browser,os.X_OK):errors.append('verified Chromium executable unavailable')
    if not pathlib.Path('/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls').is_file():errors.append('sampled piano bank unavailable')
    return {'status':'blocked' if errors else 'ready','errors':errors,'chromium':str(browser) if browser else None,'version':M['version'],'note':'Dependency readiness is not a render or perceptual QA pass.'}
def input_fingerprint(root):
    paths=[root/'lesson/lesson-data.json',root/'lesson/scenes.js',root/'engine/config.json',root/'engine/lib/scene-dsl.js',root/'engine/lib/render.js',root/'engine/lib/render.html',root/'engine/lib/captions.cjs',root/'voice-and-music.swift',root/'assemble-audio.py']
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
    s=s.replace(marker,marker+'''
case "$cmd" in scenes|stills|render|list) ;; *) echo "Blocked in Mochi local teaching mode: $cmd. Use verified local audio and manifest finalization." >&2; exit 64 ;; esac
if [ "$cmd" = render ] && [ "$#" -eq 1 ]; then
  python3 "/Users/jamesau0723/.agents/skills/caplin-form-tutor/scripts/mochi_whiteboard.py" verify-pilot "$ROOT/.." || exit 65
fi
export MOCHI_CHROMIUM_EXECUTABLE="${MOCHI_CHROMIUM_EXECUTABLE:-'''+p['chromium']+'''}"''')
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

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('mochi_whiteboard', ROOT / 'scripts/mochi_whiteboard.py')
MOCHI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOCHI)


class MochiPortability(unittest.TestCase):
    def test_doctor_rejects_runtime_browser_and_voice_drift(self):
        supplied_runtime=ROOT.parents[2]/'setup/references/runtime-sources/mochi-node-lock'
        if not (supplied_runtime/'package-lock.json').is_file():supplied_runtime=MOCHI.R
        with tempfile.TemporaryDirectory() as folder:
            runtime=Path(folder)
            for name in ('package.json','package-lock.json'):
                shutil.copy2(supplied_runtime/name,runtime/name)
            packages=json.loads((runtime/'package-lock.json').read_text())['packages']
            for name,data in packages.items():
                if not name:continue
                directory=runtime/name
                directory.mkdir(parents=True)
                (directory/'package.json').write_text(json.dumps({'version':data['version']}))
            browser=runtime/'chrome-headless-shell'
            browser.touch()
            browser.chmod(0o755)

            def check(browser_output,voice_output):
                def fake_probe(command):
                    return browser_output if command[1]=='--version' else voice_output
                with patch.object(MOCHI,'R',runtime), patch.object(MOCHI,'browser_path',return_value=browser), patch.object(MOCHI,'probe',side_effect=fake_probe), patch.object(MOCHI.shutil,'which',return_value='/fixture/tool'), patch.object(MOCHI.sys,'platform','darwin'):
                    return MOCHI.doctor()

            good=check(('Google Chrome for Testing 153.0.8010.12',None),('Voice com.apple.siri.natural.Nora quality 2',None))
            self.assertFalse(any('drifted:' in error or 'Chromium' in error or 'voice' in error for error in good['errors']))
            wrong=check(('Google Chrome for Testing 159.0.8154.6',None),(None,'voice unavailable'))
            self.assertTrue(any('Chromium version mismatch' in error for error in wrong['errors']))
            self.assertTrue(any('voice validation failed' in error for error in wrong['errors']))
            (runtime/'node_modules/lz-string/package.json').unlink()
            missing=check(('Google Chrome for Testing 153.0.8010.12',None),('Voice com.apple.siri.natural.Nora quality 2',None))
            self.assertIn('runtime dependency missing or drifted: node_modules/lz-string',missing['errors'])

    def test_probe_reports_timeout_stderr(self):
        error=subprocess.TimeoutExpired(['fixture'],30,stderr=b'fixture timed out')
        with patch.object(MOCHI.subprocess,'run',side_effect=error):
            self.assertEqual(MOCHI.probe(['fixture']),(None,'fixture timed out'))

    def test_renderer_paths_remain_literal(self):
        if not shutil.which('node'):self.skipTest('Node required for path fixture')
        renderer=(MOCHI.A/'lib/render.js').read_text().splitlines()
        goto=next(line for line in renderer if 'await page.goto(' in line)
        concat=next(line for line in renderer if 'fs.writeFileSync(list, all.map' in line)
        with tempfile.TemporaryDirectory(prefix="recipient's #? workspace ") as folder:
            root=Path(folder)
            script='''
const fs=require('fs'), path=require('path'), {pathToFileURL}=require('url');
const LIB=process.argv[1], all=[path.join(LIB,'normal.mp4'),path.join(LIB,"quote'd.mp4")];
const list=path.join(LIB,'concat.txt');
const page={goto:async (url)=>console.log(url)};
(async()=>{'''+goto+'\n'+concat+'})();'
            result=subprocess.run(['node','-e',script,str(root)],check=True,capture_output=True,text=True)
            self.assertEqual(unquote(urlsplit(result.stdout.strip()).path),str(root/'render.html'))
            self.assertEqual((root/'concat.txt').read_text(),"file 'normal.mp4'\nfile 'quote'\\''d.mp4'")

    def test_portable_guard_requires_pilot_and_keeps_shell_arguments_literal(self):
        if not shutil.which('node') or not shutil.which('bash'):
            self.skipTest('Node and Bash required for the guard fixture')
        source = MOCHI.W
        with tempfile.TemporaryDirectory(prefix="mochi recipient's workspace ") as folder:
            fixture = Path(folder)
            upstream = fixture / 'whiteboard'
            for name in ('lib', 'bin', 'references', 'assets/fonts'):
                (upstream / name).mkdir(parents=True)
            for name in ('lib/paths.cjs', 'lib/scene-dsl.js', 'bin/wb'):
                shutil.copy2(source / name, upstream / name)
            runtime = fixture / 'runtime'
            (runtime / 'node_modules').mkdir(parents=True)
            for name in ('package.json', 'package-lock.json'):
                (runtime / name).write_text('{}')
            browser = str(fixture / "browser '$HOME' literal")
            project = fixture / 'lesson revision'
            with patch.object(MOCHI, 'W', upstream), patch.object(MOCHI, 'R', runtime), patch.object(MOCHI, 'doctor', return_value={'errors': [], 'chromium': browser}):
                MOCHI.init(project)

            guard = project / 'engine/bin/wb'
            subprocess.run(['bash', '-n', str(guard)], check=True)
            (project / 'engine/lib/render.js').write_text('console.log(process.env.MOCHI_CHROMIUM_EXECUTABLE);')
            (project / 'lesson/scenes.js').write_text('')
            (project / 'lesson/lesson-data.json').write_text('[]')

            def run(*args):
                return subprocess.run([str(guard), *args], capture_output=True, text=True)

            self.assertEqual(run('render', 'lesson').returncode, 65)
            self.assertEqual(run('render', 'lesson', '--unused').returncode, 64)
            self.assertEqual(run('stills', 'lesson', '--clean').returncode, 64)
            self.assertEqual(run('build', 'lesson').returncode, 64)
            self.assertEqual(run('render', str(fixture), 'pilot').returncode, 64)
            pilot = run('render', 'lesson', 'pilot')
            self.assertEqual(pilot.returncode, 0, pilot.stderr)
            self.assertEqual(pilot.stdout.strip(), browser)

            # A synthetic receipt tests the local gate only. No media is rendered.
            qa = project / 'pilot-qa'
            qa.mkdir()
            fake_video = qa / 'approved-pilot.mp4'
            fake_video.write_bytes(b'test fixture only')
            (qa / 'pilot-gate.json').write_text(json.dumps({
                'status': 'technical_pilot_pass_visual_review_recorded',
                'visual_review_attestation': 'fixture',
                'input_fingerprint': MOCHI.input_fingerprint(project),
                'video_sha256': MOCHI.sha(fake_video),
            }))
            full = run('render', 'lesson')
            self.assertEqual(full.returncode, 0, full.stderr)
            self.assertIn(browser, full.stdout)
            (project / 'lesson/scenes.js').write_text('// changed revision')
            self.assertEqual(run('render', 'lesson').returncode, 65)


if __name__ == '__main__':
    unittest.main()

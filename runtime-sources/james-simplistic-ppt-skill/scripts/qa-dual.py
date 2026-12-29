#!/usr/bin/env python3
"""Create fresh local HTML/PPTX comparison evidence; manual review remains required."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--deck',required=True,type=Path)
    p.add_argument('--qa',required=True,type=Path,help='new output directory')
    p.add_argument('--node',required=True)
    p.add_argument('--modules',required=True)
    p.add_argument('--chrome',required=True)
    p.add_argument('--soffice',required=True)
    args=p.parse_args()
    deck=args.deck.resolve(); qa=args.qa.resolve()
    qa.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy(); env['JAMES_NODE_MODULES']=args.modules
    steps=[]
    def run(name,command):
        try:
            result=subprocess.run(command,text=True,capture_output=True,env=env,timeout=55)
            (qa/f'{name}.log').write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
            steps.append({'name':name,'status':'PASS' if result.returncode==0 else 'FAIL','exit_code':result.returncode})
            return result.returncode==0
        except (OSError,subprocess.TimeoutExpired) as exc:
            partial=''
            if isinstance(exc,subprocess.TimeoutExpired):
                for item in (exc.stdout,exc.stderr):
                    if item: partial += item.decode(errors='replace') if isinstance(item,bytes) else item
            (qa/f'{name}.log').write_text(partial+'\n'+str(exc),encoding='utf-8')
            steps.append({'name':name,'status':'NOT RUN' if isinstance(exc,OSError) else 'FAIL','error':str(exc)})
            return False
    native=run('native-package',[sys.executable,str(HERE/'inspect-pptx.py'),str(deck)])
    browser=run('browser',[args.node,str(HERE/'qa-browser.mjs'),str(deck),str(qa),args.chrome])
    profile=Path(tempfile.mkdtemp(prefix='james-presentation-lo-profile-')).resolve()
    lo=run('libreoffice',[args.soffice,'-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to','pdf','--outdir',str(qa),str(deck/'deck.pptx')])
    render=False
    if lo and (qa/'deck.pdf').is_file():
        try:
            import pypdfium2 as pdfium
            pdf=pdfium.PdfDocument(qa/'deck.pdf')
            expected=len(json.loads((deck/'spec.json').read_text(encoding='utf-8'))['slides'])
            if len(pdf)!=expected: raise ValueError(f'PDF has {len(pdf)} pages; expected {expected}')
            for index,page in enumerate(pdf,1):
                width,_=page.get_size(); image=page.render(scale=1280/width).to_pil()
                if image.size != (1280,720): raise ValueError(f'unexpected page image size: {image.size}')
                image.save(qa/f'pptx-{index:02}.png')
            steps.append({'name':'pdf-raster','status':'PASS','pages':len(pdf)}); render=True
        except Exception as exc:
            steps.append({'name':'pdf-raster','status':'FAIL','error':str(exc)})
    else: steps.append({'name':'pdf-raster','status':'NOT RUN','error':'LibreOffice PDF was not produced'})
    compare=run('compare',[args.node,str(HERE/'compare-images.mjs'),str(deck),str(qa)]) if browser and render else False
    if not (browser and render): steps.append({'name':'compare','status':'NOT RUN'})
    report={'automated_status':'PASS' if native and browser and lo and render and compare else 'INCOMPLETE OR FAIL',
            'manual_visual_review':'REQUIRED: inspect each compare-NN.png; a pixel metric is not sign-off',
            'notation_review':'REQUIRED: verify the source, engraving and musical meaning separately',
            'powerpoint_application':'NOT RUN','projector':'NOT RUN','steps':steps}
    (qa/'qa-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report['automated_status']=='PASS' else 1

if __name__=='__main__': sys.exit(main())

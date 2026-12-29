#!/usr/bin/env node
// Rebuild offline visual previews using the real shared renderer and local browser.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {spawnSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {sha256} from './template-selection.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const require=createRequire(import.meta.url);
const labels={'monocle-classic':'墨水經典','indigo-porcelain':'靛藍瓷','forest-ink':'森林墨','kraft-paper':'牛皮紙','dune':'沙丘','ikb':'克萊因藍','lemon-yellow':'檸檬黃','lemon-green':'檸檬綠','safety-orange':'安全橙','academic-clean':'乾淨譜例','sc-paper-ink':'紙與墨','sc-swiss-modern':'現代瑞士','sc-notebook-tabs':'筆記分頁','sc-electric-studio':'藍白工作室','ed-white-red':'白紙紅線'};
async function absent(p){try{await fs.lstat(p);throw Error(`Output already exists: ${p}`)}catch(e){if(e.code!=='ENOENT')throw e}}
async function stableScreenshot(page,file){let previous=null;for(let n=0;n<4;n++){await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));const bytes=await page.screenshot({animations:'disabled'});if(previous&&sha256(previous)===sha256(bytes)){await fs.writeFile(file,bytes);return}previous=bytes;}throw Error('Screenshot did not stabilize');}
async function main(){
  const args={};const argv=process.argv.slice(2);for(let i=0;i<argv.length;i+=2){if(!['--out','--chrome','--work'].includes(argv[i])||!argv[i+1]||args[argv[i]])throw Error('Use --out NEW_GALLERY_DIR --chrome EXISTING_CHROME [--work NEW_BUILD_DIR]');args[argv[i]]=argv[i+1];}
  if(!args['--out']||!args['--chrome'])throw Error('Use --out NEW_GALLERY_DIR --chrome EXISTING_CHROME [--work NEW_BUILD_DIR]');
  const out=path.resolve(args['--out']);await absent(out);
  const work=args['--work']?path.resolve(args['--work']):await fs.mkdtemp(path.join(os.tmpdir(),'kynlo-gallery-'));
  if(args['--work']){await absent(work);await fs.mkdir(work,{recursive:true});}
  await fs.mkdir(path.join(out,'previews'),{recursive:true});
  const catalog=JSON.parse(await fs.readFile(path.join(root,'assets/guizang-style-catalog.json'),'utf8'));
  const ordered=Object.entries(catalog.themes).sort(([,a],[,b])=>['editorial','swiss','opensource','academic'].indexOf(a.family)-['editorial','swiss','opensource','academic'].indexOf(b.family));
  const playwright=process.env.KYNLO_NODE_MODULES?require(path.join(process.env.KYNLO_NODE_MODULES,'playwright')):require('playwright');
  const browser=await playwright.chromium.launch({headless:true,executablePath:args['--chrome']});
  const context=await browser.newContext({viewport:{width:1280,height:720},deviceScaleFactor:1,reducedMotion:'reduce'});
  const requests=[],errors=[];await context.route('**/*',async route=>{if(/^(file:|data:|blob:|about:)/.test(route.request().url()))await route.continue();else{requests.push(route.request().url());await route.abort();}});
  const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
  const themes=[],counters={editorial:0,swiss:0,opensource:0,academic:0};let success=false;
  try{
    for(const [id,t] of ordered){
      const source=t.family==='academic'?'listening-example.spec.json':t.family==='opensource'?`${id}.spec.json`:`guizang-${t.family}.spec.json`;
      const sourceDir=path.join(root,'examples'),spec=JSON.parse(await fs.readFile(path.join(sourceDir,source),'utf8'));
      spec.theme=id;spec.title=`Template preview · ${id}`;
      for(const slide of spec.slides)for(const obj of slide.objects){if(obj.type==='score'){obj.musicxml=path.resolve(sourceDir,obj.musicxml);obj.engraving=path.resolve(sourceDir,obj.engraving);}if(id==='safety-orange'&&slide.surface==='accent'&&obj.type==='text'&&!obj.color)obj.color='ink';}
      const input=path.join(work,`${id}.json`),deck=path.join(work,id);await fs.writeFile(input,JSON.stringify(spec,null,2)+'\n');
      const result=spawnSync(process.execPath,[path.join(root,'scripts/render-dual.mjs'),'--spec',input,'--out',deck],{encoding:'utf8',timeout:30000,env:process.env});
      if(result.status!==0)throw Error(`Preview build failed for ${id}: ${result.stderr||result.error?.message}`);
      const indexes=t.family==='academic'?[0,1,3]:[0,1,2],previews=[];
      for(const [i,index] of indexes.entries()){
        const url=pathToFileURL(path.join(deck,'deck.html'));url.searchParams.set('slide',String(index+1));
        await page.goto(url.href,{waitUntil:'load',timeout:30000});await page.evaluate(async()=>{await document.fonts.ready;window.__setLowPowerMode?.(true,{persist:false});});
        await page.addStyleTag({content:'#hint,#nav{visibility:hidden!important}'});
        if(await page.evaluate(()=>window.__currentSlideIndex)!==index)throw Error('Gallery screenshot slide index differs');
        const visible=await page.evaluate(id=>{const e=document.querySelector(`[data-slide-id="${id}"]`);const r=e?.getBoundingClientRect();return !!r&&Math.abs(r.left)<2&&Math.abs(r.right-innerWidth)<2},spec.slides[index].id);if(!visible)throw Error('Preview slide is outside the viewport');
        const file=`previews/${id}-${i+1}.png`;await stableScreenshot(page,path.join(out,file));previews.push({file,sha256:sha256(await fs.readFile(path.join(out,file))),slide_id:spec.slides[index].id});
      }
      const code=`${{editorial:'E',swiss:'S',opensource:'N',academic:'A'}[t.family]}${++counters[t.family]}`;
      themes.push({code,style:t.family,theme:id,label:labels[id],english_label:t.label,source_label:t.designSource?.project||(t.family==='academic'?'Kynlo Labs':'Guizang'),previews});console.log(`Previewed ${code}: ${id}`);
    }
    const shell=await fs.readFile(path.join(root,'assets/template-gallery-shell.html'),'utf8');const html=shell.replace('__GALLERY_DATA__',JSON.stringify({themes}).replaceAll('<','\\u003c'));
    await fs.writeFile(path.join(out,'index.html'),html);
    await page.setViewportSize({width:1360,height:900});await page.goto(pathToFileURL(path.join(out,'index.html')).href,{waitUntil:'load'});await page.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()));document.body.classList.add('board-mode')});
    const boards={};for(const family of ['editorial','swiss','opensource','academic']){const file=`board-${family}.png`;await page.locator(`[data-family-board="${family}"]`).screenshot({path:path.join(out,file),animations:'disabled'});boards[family]=file;}
    const files={};for(const item of themes)for(const p of item.previews)files[p.file]=p.sha256;
    for(const file of ['index.html',...Object.values(boards)])files[file]=sha256(await fs.readFile(path.join(out,file)));
    const sources=['scripts/render-dual.mjs','scripts/template-selection.mjs','scripts/build-template-gallery.mjs','scripts/template-gallery.mjs','assets/template-gallery-shell.html','assets/guizang-style-catalog.json','examples/guizang-editorial.spec.json','examples/guizang-swiss.spec.json','examples/listening-example.spec.json',...Object.entries(catalog.themes).filter(([,t])=>t.family==='opensource').map(([id])=>`examples/${id}.spec.json`),'vendor/open-source/slidecraft/LICENSE','vendor/open-source/slidecraft/references/STYLE_PRESETS.md','vendor/open-source/slidecraft/SOURCE.json','vendor/open-source/editorial-pptx-deck/LICENSE','vendor/open-source/editorial-pptx-deck/shared/tokens.css','vendor/open-source/editorial-pptx-deck/SOURCE.json','vendor/guizang-ppt-skill/assets/template.html','vendor/guizang-ppt-skill/assets/template-swiss.html'];
    for(const entry of await fs.readdir(path.join(root,'examples/assets'),{withFileTypes:true}).catch(()=>[]))if(entry.isFile())sources.push(`examples/assets/${entry.name}`);
    // The score fixture may live in a named subdirectory; bind every example artifact.
    async function collect(dir){for(const e of await fs.readdir(dir,{withFileTypes:true})){const p=path.join(dir,e.name);if(e.isDirectory())await collect(p);else if(/\.(png|jpe?g|musicxml|xml)$/.test(e.name)){const rel=path.relative(root,p).split(path.sep).join('/');if(!sources.includes(rel))sources.push(rel);}}}await collect(path.join(root,'examples'));
    const source_fingerprints={};for(const file of sources)source_fingerprints[file]=sha256(await fs.readFile(path.join(root,file)));
    if(requests.length||errors.length)throw Error(`Gallery browser errors: ${JSON.stringify({requests,errors})}`);
    await fs.writeFile(path.join(out,'manifest.json'),JSON.stringify({version:1,generated_at:new Date().toISOString(),guizang_commit:catalog.upstream_commit,preview_basis:'Actual output of the shared slide renderer; sample content is illustrative, not course evidence.',themes,boards,files,source_fingerprints,network_requests:requests,browser_errors:errors},null,2)+'\n');
    success=true;console.log(JSON.stringify({status:'built',gallery:out,themes:themes.length,previews:themes.length*3,work},null,2));
  }finally{await browser.close();if(success&&!args['--work'])await fs.rm(work,{recursive:true,force:true});else if(!success)console.error(`Partial previews and build data retained: ${out}; ${work}`);}
}
main().catch(e=>{console.error(e.stack||e.message);process.exitCode=1});

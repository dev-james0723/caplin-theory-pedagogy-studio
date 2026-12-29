#!/usr/bin/env node
// Local browser screenshots and layout checks; all network traffic is blocked.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const require=createRequire(import.meta.url);
const modules=process.env.JAMES_NODE_MODULES;
const playwright=modules ? require(path.join(modules,'playwright')) : require('playwright');
const [deck, qa, chrome] = process.argv.slice(2);
if (!deck || !qa || !chrome) throw new Error('Usage: qa-browser.mjs DECK_DIR QA_DIR CHROME_EXECUTABLE');
const trace=message=>{if(process.env.JAMES_QA_TRACE==='1')console.error(`[qa-browser ${new Date().toISOString()}] ${message}`);};
const spec=JSON.parse(await fs.readFile(path.join(deck,'spec.json'),'utf8'));
await fs.mkdir(qa,{recursive:true});
trace('launching browser');
const browser=await playwright.chromium.launch({headless:true,executablePath:chrome});
trace('browser launched');
const context=await browser.newContext({viewport:{width:1280,height:720},deviceScaleFactor:1,reducedMotion:'reduce'});
const requests=[], errors=[], overflows=[], missingImages=[];
await context.route('**/*',async route=>{const u=route.request().url();if (/^(file:|data:|blob:|about:)/.test(u)) await route.continue();else {requests.push(u);await route.abort();}});
const page=await context.newPage();
page.on('pageerror',e=>errors.push(e.message));
let noteIds=[], notesMatch=false, navigation='NOT RUN';
for (const [i,slide] of spec.slides.entries()) {
  trace(`loading ${slide.id}`);
  const url=pathToFileURL(path.join(deck,'deck.html'));url.searchParams.set('slide',String(i+1));
  await page.goto(url.href,{waitUntil:'load',timeout:30000});
  await page.waitForTimeout(150);
  await page.addStyleTag({content:'#hint,#nav{visibility:hidden!important}'});
  if (i===0) {
    const notes=await page.evaluate(()=>window.__SPEAKER_NOTES__||[]);
    noteIds=notes.map(n=>n.id);
    notesMatch=JSON.stringify(notes)===JSON.stringify(spec.slides.map(s=>({id:s.id,title:s.title,...s.notes})));
  }
  const capturedIndex=await page.evaluate(()=>window.__currentSlideIndex);
  if(capturedIndex!==i) errors.push(`${slide.id}: expected screenshot index ${i}, saw ${capturedIndex}`);
  const found=await page.evaluate(id=>{
    const slide=[...document.querySelectorAll('.jp-slide')].find(s=>s.dataset.slideId===id);
    if (!slide) return {missing:true,overflow:[],images:[]};
    const rect=slide.getBoundingClientRect();
    return {transition:slide.dataset.jpTransition,visible:Math.abs(rect.left)<2&&Math.abs(rect.right-innerWidth)<2,overflow:[...slide.querySelectorAll('.jp-text,.jp-table')].filter(x=>x.scrollWidth>x.clientWidth+2||x.scrollHeight>x.clientHeight+2).map(x=>x.dataset.objectId),images:[...slide.querySelectorAll('img')].filter(x=>!x.complete||!x.naturalWidth).map(x=>x.dataset.objectId)};
  },slide.id);
  if(found.missing) errors.push(`${slide.id}: HTML slide missing`);
  if(found.visible===false) errors.push(`${slide.id}: expected slide is not aligned to the viewport`);
  if(found.transition!==(slide.transition||'none')) errors.push(`${slide.id}: HTML transition differs from spec`);
  overflows.push(...found.overflow.map(id=>`${slide.id}/${id}`));missingImages.push(...found.images.map(id=>`${slide.id}/${id}`));
  await page.screenshot({path:path.join(qa,`html-${String(i+1).padStart(2,'0')}.png`)});
  trace(`captured ${slide.id}`);
  // Exercise navigation after the reference image has been captured. Returning
  // immediately can be ignored by the template's navigation debounce.
  if (i===0 && spec.slides.length>1) {
    await page.waitForTimeout(800); // Guizang's 700 ms navigation lock.
    await page.keyboard.press('ArrowRight');
    try { await page.waitForFunction(()=>window.__currentSlideIndex===1,null,{timeout:3000}); navigation='PASS'; }
    catch { navigation='FAIL'; }
  } else if (i===0) navigation='NOT APPLICABLE';
}
const fades=spec.slides.map((s,i)=>s.transition==='fade'?i:-1).filter(i=>i>=0);
let fadePlayback=fades.length?'PASS':'NOT APPLICABLE';
if(fades.length) {
  await page.emulateMedia({reducedMotion:'no-preference'});
  for(const i of fades) {
    const plays=await page.evaluate(index=>{
      window.__setLowPowerMode?.(false,{persist:false});
      window.go(index,{force:true});
      const stage=document.querySelectorAll('.jp-slide')[index]?.querySelector('.jp-stage');
      return !!stage?.getAnimations().some(animation=>animation.playState==='running');
    },i);
    if(!plays){fadePlayback='FAIL';errors.push(`${spec.slides[i].id}: HTML fade did not start`);}
  }
}
let presenter='PASS';
try {
  trace('checking presenter and audience');
  const speaker=await context.newPage();
  speaker.on('pageerror',e=>errors.push(e.message));
  await speaker.goto(pathToFileURL(path.join(deck,'deck.html')).href,{waitUntil:'load',timeout:30000});
  const popup=speaker.waitForEvent('popup',{timeout:8000});
  await speaker.locator('#ppt-presenter-btn').click();
  const audience=await popup;
  await audience.waitForLoadState('load');
  await speaker.waitForFunction(()=>window.__pptPresenter?.debugState().syncState==='synced',null,{timeout:8000});
  await speaker.waitForTimeout(300);
  const info=await speaker.evaluate(()=>({
    mode:window.__pptPresenter.debugState().mode,
    title:document.querySelector('#ppt-notes-title')?.textContent,
    purpose:document.querySelector('#ppt-notes-purpose')?.textContent,
    notes:document.querySelector('#ppt-note-editor')?.value,
    frames:[...document.querySelectorAll('iframe.ppt-frame')].map(f=>{const r=f.getBoundingClientRect();return {width:r.width,height:r.height,src:f.src};})
  }));
  if(info.mode!=='presenter'||info.title!==spec.slides[0].title||info.purpose!==spec.slides[0].notes.purpose||!spec.slides[0].notes.talk.every(t=>info.notes.includes(t))) throw new Error('presenter title, purpose or notes differ from the master');
  if(info.frames.length!==2||info.frames.some(f=>f.height<=0||Math.abs(f.width/f.height-16/9)>.02||!f.src.includes('mode=preview'))) throw new Error('current/next presenter previews are not 16:9');
  if(spec.slides.length>1){
    await speaker.locator('#ppt-next').click();
    await speaker.waitForFunction(()=>window.__pptPresenter.debugState().idx===1&&window.__pptPresenter.debugState().syncState==='synced',null,{timeout:8000});
    if(await audience.evaluate(()=>window.__currentSlideIndex)!==1) throw new Error('audience did not follow the presenter');
    if(await speaker.locator('#ppt-notes-title').textContent()!==spec.slides[1].title) throw new Error('presenter notes did not follow slide navigation');
  }
  await speaker.screenshot({path:path.join(qa,'presenter.png')});
  await audience.close(); await speaker.close();
  trace('presenter and audience checked');
} catch(e) { presenter='FAIL';errors.push(`presenter: ${e.message}`); }
trace('closing browser');
await browser.close();
trace('browser closed');
const result={status:errors.length||overflows.length||missingImages.length||requests.length||navigation==='FAIL'||presenter==='FAIL'||!notesMatch||JSON.stringify(noteIds)!==JSON.stringify(spec.slides.map(s=>s.id))?'FAIL':'PASS',navigation,presenter_and_audience_sync:presenter,html_fade_playback:fadePlayback,network_requests_blocked:requests,errors,overflows,missing_images:missingImages,notes_ids:noteIds,notes_match_spec:notesMatch};
await fs.writeFile(path.join(qa,'browser.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));
if(result.status==='FAIL')process.exitCode=1;

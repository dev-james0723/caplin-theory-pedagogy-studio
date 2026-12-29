#!/usr/bin/env node
// Exercise the offline visual chooser without touching the system clipboard.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),require=createRequire(import.meta.url);
const [qa,chrome]=process.argv.slice(2);if(!qa||!chrome)throw Error('Use qa-gallery.mjs NEW_QA_DIR CHROME');
await fs.mkdir(qa);const {chromium}=process.env.JAMES_NODE_MODULES?require(path.join(process.env.JAMES_NODE_MODULES,'playwright')):require('playwright');
const browser=await chromium.launch({headless:true,executablePath:chrome});const context=await browser.newContext({viewport:{width:1360,height:900},reducedMotion:'reduce'});
const network=[],errors=[];await context.route('**/*',async route=>{if(/^(file:|data:|blob:|about:)/.test(route.request().url()))await route.continue();else{network.push(route.request().url());await route.abort();}});
const p=await context.newPage();p.on('pageerror',e=>errors.push(e.message));const checks=[];const assert=(ok,name)=>{checks.push({name,status:ok?'PASS':'FAIL'});if(!ok)throw Error(name);};
try{
 await p.goto(pathToFileURL(path.join(root,'assets/template-gallery/index.html')).href);await p.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))});
 assert(await p.locator('.card').count()===15,'Fifteen visible template choices');
 assert(await p.locator('.card img').count()===45,'Forty-five actual slide previews');
 assert(await p.evaluate(()=>[...document.images].every(i=>i.complete&&i.naturalWidth>0)),'All preview images loaded');
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Desktop has no horizontal overflow');
 await p.screenshot({path:path.join(qa,'gallery-desktop.png')});
 await p.getByRole('button',{name:'精選開源 · 5 款',exact:true}).click();
 assert(await p.locator('.family:not([hidden]) .card').count()===5,'Open-source filter exposes five choices');
 await p.locator('input[value="sc-paper-ink"]').check();
 assert(await p.evaluate(()=>window.selectedTemplate?.style==='opensource'&&window.selectedTemplate?.theme==='sc-paper-ink'),'Open-source choice records its real family and ID');
 await p.getByRole('button',{name:'Swiss · 4 款',exact:true}).click();
 assert(await p.locator('.family:not([hidden]) .card').count()===4,'Swiss filter exposes four choices');
 await p.locator('[data-theme="lemon-yellow"] .preview-button').first().click();
 assert(await p.locator('dialog').evaluate(e=>e.open),'Image preview dialog opens');
 assert(await p.locator('dialog img').count()===3,'Enlarged preview includes cover and content slides');
 await p.keyboard.press('Escape');assert(await p.locator('dialog').evaluate(e=>!e.open),'Escape closes preview');
 await p.locator('input[value="lemon-yellow"]').check();
 assert(await p.evaluate(()=>window.selectedTemplate?.style==='swiss'&&window.selectedTemplate?.theme==='lemon-yellow'),'Choosing an image-backed palette records its real family and ID');
 assert((await p.locator('#choice-text').inputValue()).includes('palette: lemon-yellow'),'Choice text can be returned to the chat');
 await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.testCopiedChoice=text;}}}));
 await p.getByRole('button',{name:'複製選擇',exact:true}).click();
 assert(await p.evaluate(()=>window.testCopiedChoice?.includes('lemon-yellow')),'Copy control uses the selected choice');
 await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:undefined}));await p.getByRole('button',{name:'複製選擇',exact:true}).click();
 assert((await p.locator('#status').textContent()).includes('手動複製'),'File-browser clipboard fallback is usable');
 await p.setViewportSize({width:390,height:844});await p.getByRole('button',{name:'全部款式',exact:true}).click();await p.evaluate(()=>scrollTo(0,0));
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Mobile has no horizontal overflow');
 await p.screenshot({path:path.join(qa,'gallery-mobile.png')});
 assert(network.length===0&&errors.length===0,'Gallery remains offline with no browser errors');
 const result={status:'PASS',checks,network,errors};await fs.writeFile(path.join(qa,'gallery-qa.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result,null,2));
}finally{await browser.close()}

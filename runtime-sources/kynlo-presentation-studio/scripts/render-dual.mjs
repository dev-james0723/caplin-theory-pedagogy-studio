#!/usr/bin/env node
// One validated source model feeds the Guizang HTML shell and native PPTX.
// Uses existing local PPTX backends; never installs packages.
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import {validateSelection} from './template-selection.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const W = 1280, H = 720;
const catalog=JSON.parse(await fs.readFile(path.join(root,'assets/guizang-style-catalog.json'),'utf8'));
const idPattern = /^[a-z][a-z0-9-]{0,63}$/;
const colorPattern = /^#[0-9a-fA-F]{6}$/;
const hash = b => crypto.createHash('sha256').update(b).digest('hex');
const fail = m => { throw new Error(m); };
const keys = (o, allowed, where) => { for (const key of Object.keys(o)) if (!allowed.includes(key)) fail(`${where}: unsupported field ${key}`); };
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const validText = (s, where) => {
  if (typeof s !== 'string' || !s.trim() || /[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/u.test(s)) fail(`${where}: nonempty XML-safe text required`);
  for (const ch of s) { const cp=ch.codePointAt(0); if ((cp>=0xd800&&cp<=0xdfff)||(cp>=0xfdd0&&cp<=0xfdef)||(cp&0xffff)>=0xfffe) fail(`${where}: invalid XML character`); }
  return s;
};
const validId = (s, where) => { if (typeof s !== 'string' || !idPattern.test(s)) fail(`${where}: use a stable lowercase slug`); };
const color = (v, theme, fallback) => {
  const x = v || fallback;
  if (x === 'none') return 'none';
  const resolved = theme[x] || x;
  if (!colorPattern.test(resolved)) fail(`Invalid color: ${x}`);
  return resolved;
};
const intersects = (a,b) => a[0]<b[0]+b[2] && b[0]<a[0]+a[2] && a[1]<b[1]+b[3] && b[1]<a[1]+a[3];
const rgbValues = c => [1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
const luminance = c => rgbValues(c).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
const contrast = (a,b) => {const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
function surfaceTheme(theme,surface='paper') {
  const background=theme[surface], foreground=surface==='paper'?theme.ink:(surface==='ink'?theme.paper:theme.accentOn);
  return {...theme,background,foreground,helper:surface==='paper'?theme.muted:foreground,border:surface==='paper'?theme.muted:foreground};
}

function args(argv) {
  if (argv.length===1 && argv[0]==='--list-styles') return {list:'styles'};
  if (argv.length===1 && argv[0]==='--list-templates') return {list:'templates'};
  if (argv.includes('--help')) { console.log('Usage: node render-dual.mjs --spec /path/spec.json --out /new/output-directory [--selection VISUAL_CHOICE_JSON] [--template editorial|swiss|academic|opensource] [--theme PALETTE] [--backend pptxgenjs|artifact]\n       node render-dual.mjs --list-templates | --list-styles\nShow the visual gallery before recording a new presentation choice. When switching template families, select a compatible theme. Source layout IDs remain authored references, not generated layouts.\nSet KYNLO_NODE_MODULES to the host Node modules directory when needed.'); process.exit(0); }
  const result = {};
  for (let i=0;i<argv.length;i+=2) {
    if (!['--spec','--out','--backend','--template','--theme','--selection'].includes(argv[i]) || !argv[i+1] || argv[i+1].startsWith('--')) fail('Expected --spec FILE --out NEW_DIRECTORY with optional --selection, --template, --theme and --backend');
    const key=argv[i].slice(2); if (key in result) fail(`Duplicate option --${key}`); result[key]=argv[i+1];
  }
  if (!result.spec || !result.out) fail('Expected --spec FILE --out NEW_DIRECTORY');
  result.backend ||= 'pptxgenjs'; if (!['pptxgenjs','artifact'].includes(result.backend)) fail('Unsupported PPTX backend');
  if (result.template && !Object.hasOwn(catalog.defaults,result.template)) fail('Unknown template family; use --list-templates');
  return result;
}

function parseMusicXml(file) {
  // Python's standard XML parser does not fetch a public MusicXML DTD. Explicit
  // entities are rejected to avoid entity expansion and external resolution.
  const code = 'import pathlib,sys,xml.etree.ElementTree as E\np=pathlib.Path(sys.argv[1]); b=p.read_bytes()\nif len(b)>10000000 or b"<!ENTITY" in b.upper(): raise SystemExit("unsafe or oversized XML")\nr=E.fromstring(b)\nif r.tag.split("}")[-1] not in ("score-partwise","score-timewise"): raise SystemExit("not MusicXML")';
  const run = spawnSync(process.env.KYNLO_PYTHON || 'python3', ['-c',code,file], {encoding:'utf8',timeout:15000});
  if (run.error || run.status !== 0) fail(`MusicXML validation failed for ${file}: ${run.error?.message || run.stderr || run.stdout}`);
}

async function validate(spec, specDir) {
  if (!spec || spec.version !== 1 || !Object.hasOwn(catalog.defaults,spec.style)) fail('spec.version must be 1 and style must be an available template family');
  keys(spec,['version','title','style','theme','fonts','slides'],'deck');
  if (spec.theme === undefined) spec.theme=catalog.defaults[spec.style];
  const selected=catalog.themes[spec.theme];
  if (!selected || selected.family!==spec.style) fail(`Theme ${spec.theme} is not available for ${spec.style}; use --list-styles`);
  const theme={...selected};
  if (spec.fonts !== undefined) {
    if (!spec.fonts || typeof spec.fonts!=='object' || Array.isArray(spec.fonts)) fail('fonts must be an object');
    keys(spec.fonts,['title','body','mono'],'fonts');
    for (const [role,font] of Object.entries(spec.fonts)) {
      if (typeof font!=='string' || !/^[\p{L}\p{M}\p{N} ._-]{1,80}$/u.test(font)) fail(`Invalid font name for ${role}`);
      theme[`${role}Font`]=font;
    }
  }
  validText(spec.title,'deck title');
  if (!Array.isArray(spec.slides) || !spec.slides.length) fail('At least one slide is required');
  const slideIds = new Set(), scoreGroups = new Map(), assets = new Map(), warnings=[];
  for (const [index, slide] of spec.slides.entries()) {
    keys(slide,['id','title','notes','objects','transition','surface','design_reference'],`slide ${index+1}`);
    validId(slide.id,`slide ${index+1} id`); if (slideIds.has(slide.id)) fail(`Duplicate slide id ${slide.id}`); slideIds.add(slide.id);
    validText(slide.title,`${slide.id} title`);
    if (slide.transition !== undefined && !['none','fade'].includes(slide.transition)) fail(`${slide.id}: supported transitions are none and fade`);
    if (slide.surface !== undefined && !['paper','ink','accent'].includes(slide.surface)) fail(`${slide.id}: surface must be paper, ink or accent`);
    if (slide.design_reference !== undefined) {
      const validA=/^A(0[1-9]|10)$/.test(slide.design_reference), validS=/^S(0[1-9]|1[0-9]|2[0-2])$/.test(slide.design_reference);
      if ((!validA&&!validS) || (spec.style==='editorial'&&!validA) || (spec.style==='swiss'&&!validS) || spec.style==='opensource') fail(`${slide.id}: design_reference does not match the selected Guizang family`);
    }
    const slideTheme=surfaceTheme(theme,slide.surface);
    const n = slide.notes;
    if (!n || !Array.isArray(n.talk) || !n.talk.length) fail(`${slide.id}: notes need purpose, talk and transition`);
    const noteKeys=new Set(['purpose','talk','transition','section','minutes','cue','interaction','delivery','advance','fallback','pronunciation']);
    if (Object.keys(n).some(k=>!noteKeys.has(k))) fail(`${slide.id}: unsupported notes field`);
    validText(n.purpose,`${slide.id} purpose`); validText(n.transition,`${slide.id} transition`); n.talk.forEach((t,i)=>validText(t,`${slide.id} talk ${i}`));
    if (n.section !== undefined) validText(n.section,`${slide.id} section`);
    if (n.minutes !== undefined && (!(typeof n.minutes === 'number') || !Number.isFinite(n.minutes) || n.minutes <= 0)) fail(`${slide.id}: minutes must be positive`);
    for (const key of ['cue','interaction','delivery','advance','fallback','pronunciation']) if (n[key] !== undefined) validText(n[key],`${slide.id} ${key}`);
    if (!Array.isArray(slide.objects)) fail(`${slide.id}: objects must be an array`);
    const objIds = new Set();
    for (const obj of slide.objects) {
      validId(obj.id,`${slide.id} object id`); if (objIds.has(obj.id)) fail(`${slide.id}: duplicate object id ${obj.id}`); objIds.add(obj.id);
      if (!Array.isArray(obj.box) || obj.box.length!==4 || obj.box.some(x=>typeof x!=='number'||!Number.isFinite(x)) || obj.box[0]<0 || obj.box[1]<0 || obj.box[2]<=0 || obj.box[3]<=0 || obj.box[0]+obj.box[2]>W || obj.box[1]+obj.box[3]>H) fail(`${slide.id}/${obj.id}: box must fit 1280x720`);
      if (obj.role === 'score-annotation') { validText(obj.meaning,`${slide.id}/${obj.id} annotation meaning`); validId(obj.score_ref,`${slide.id}/${obj.id} score_ref`); }
      else if (obj.role !== undefined || obj.score_ref !== undefined || obj.meaning !== undefined) fail(`${slide.id}/${obj.id}: invalid score annotation fields`);
      const common=['id','type','box','role','score_ref','meaning'];
      if (obj.type === 'text') {
        keys(obj,[...common,'text','style','size','bold','color','align'],`${slide.id}/${obj.id}`);
        validText(obj.text,`${slide.id}/${obj.id} text`);
        if (obj.bold !== undefined && typeof obj.bold!=='boolean') fail(`${slide.id}/${obj.id}: bold must be boolean`);
        if (!['title','body','caption','mono'].includes(obj.style || 'body')) fail(`${slide.id}/${obj.id}: unknown text style`);
        if (obj.size !== undefined && (!(typeof obj.size==='number') || obj.size < 8 || obj.size > 150)) fail(`${slide.id}/${obj.id}: invalid size`);
        if (obj.align !== undefined && !['left','center','right'].includes(obj.align)) fail(`${slide.id}/${obj.id}: invalid alignment`);
        color(obj.color,slideTheme,'foreground');
      } else if (obj.type === 'shape') {
        keys(obj,[...common,'geometry','fill','stroke','stroke_width'],`${slide.id}/${obj.id}`);
        if (!['rect','ellipse','line'].includes(obj.geometry)) fail(`${slide.id}/${obj.id}: unsupported shape`);
        if (obj.geometry==='line' && !(obj.box[2]<=2 || obj.box[3]<=2)) fail(`${slide.id}/${obj.id}: lines must be horizontal or vertical and at most 2px thick`);
        if (obj.stroke_width !== undefined && (typeof obj.stroke_width!=='number'||!Number.isFinite(obj.stroke_width)||obj.stroke_width<0||obj.stroke_width>20)) fail(`${slide.id}/${obj.id}: invalid stroke width`);
        color(obj.fill,slideTheme,'none'); color(obj.stroke,slideTheme,'foreground');
      } else if (obj.type === 'table') {
        keys(obj,[...common,'rows','size','header'],`${slide.id}/${obj.id}`);
        if (obj.header !== undefined && typeof obj.header!=='boolean') fail(`${slide.id}/${obj.id}: header must be boolean`);
        if (!Array.isArray(obj.rows) || !obj.rows.length || !Array.isArray(obj.rows[0]) || !obj.rows[0].length || obj.rows.some(r=>!Array.isArray(r)||r.length!==obj.rows[0].length)) fail(`${slide.id}/${obj.id}: table must be rectangular`);
        obj.rows.flat().forEach((t,i)=>validText(t,`${slide.id}/${obj.id} cell ${i}`));
        if (obj.size !== undefined && (!(typeof obj.size==='number') || obj.size < 8 || obj.size > 80)) fail(`${slide.id}/${obj.id}: invalid table size`);
      } else if (obj.type === 'score') {
        keys(obj,[...common,'example_id','stage','clean','alt','musicxml','engraving','source_sha256','engraving_source_sha256','engraving_sha256','source_identity','review_status'],`${slide.id}/${obj.id}`);
        validId(obj.example_id,`${slide.id}/${obj.id} example_id`); validText(obj.alt,`${slide.id}/${obj.id} alt`); validText(obj.source_identity,`${slide.id}/${obj.id} source_identity`);
        if (!['clean','reveal','transfer'].includes(obj.stage)) fail(`${slide.id}/${obj.id}: invalid score stage`);
        if (!['verified','requires_review','unverified'].includes(obj.review_status)) fail(`${slide.id}/${obj.id}: review_status required`);
        if (obj.stage === 'clean' && obj.clean !== true) fail(`${slide.id}/${obj.id}: clean stage requires an explicit clean-score assertion`);
        if (typeof obj.musicxml !== 'string' || typeof obj.engraving !== 'string') fail(`${slide.id}/${obj.id}: MusicXML and engraving paths required`);
        const xmlPath = path.resolve(specDir,obj.musicxml), imgPath = path.resolve(specDir,obj.engraving);
        if (!['.musicxml','.xml'].includes(path.extname(xmlPath).toLowerCase()) || !['.png','.jpg','.jpeg'].includes(path.extname(imgPath).toLowerCase())) fail(`${slide.id}/${obj.id}: use MusicXML and a PNG/JPEG engraving`);
        parseMusicXml(xmlPath);
        const xml = await fs.readFile(xmlPath), img = await fs.readFile(imgPath), xhash=hash(xml), ihash=hash(img);
        const ext=path.extname(imgPath).toLowerCase();
        if (img.length>20_000_000 || (ext==='.png' && !img.subarray(0,8).equals(Buffer.from('89504e470d0a1a0a','hex'))) || (ext!=='.png' && !(img[0]===0xff&&img[1]===0xd8))) fail(`${slide.id}/${obj.id}: invalid or oversized engraving image`);
        if (obj.source_sha256 !== xhash || obj.engraving_source_sha256 !== xhash || obj.engraving_sha256 !== ihash) fail(`${slide.id}/${obj.id}: score source or engraving hash mismatch`);
        const prior = scoreGroups.get(obj.example_id);
        if (!prior && obj.stage !== 'clean') fail(`${slide.id}/${obj.id}: show the clean score before a reveal or transfer`);
        if (prior && (prior.xml !== xhash || prior.image !== ihash)) fail(`${slide.id}/${obj.id}: an example must reuse its original score and engraving; add annotations as separate objects`);
        if (!prior) scoreGroups.set(obj.example_id,{xml:xhash,image:ihash});
        const imageExt = path.extname(imgPath).toLowerCase()==='.jpeg' ? '.jpg' : path.extname(imgPath).toLowerCase();
        assets.set(`sources/${xhash}.musicxml`,xml); assets.set(`assets/${ihash}${imageExt}`,img);
        obj.musicxml = `sources/${xhash}.musicxml`; obj.engraving = `assets/${ihash}${imageExt}`;
        obj._imageData = img.toString('base64'); obj._mime = imageExt === '.png' ? 'image/png' : 'image/jpeg';
      } else if (obj.type === 'image') {
        keys(obj,[...common,'image','image_sha256','alt','source_identity'],`${slide.id}/${obj.id}`);
        validText(obj.alt,`${slide.id}/${obj.id} alt`); validText(obj.source_identity,`${slide.id}/${obj.id} source_identity`);
        if (typeof obj.image!=='string') fail(`${slide.id}/${obj.id}: image path required`);
        const imgPath=path.resolve(specDir,obj.image), ext=path.extname(imgPath).toLowerCase();
        if (!['.png','.jpg','.jpeg'].includes(ext)) fail(`${slide.id}/${obj.id}: use a PNG/JPEG image`);
        const img=await fs.readFile(imgPath), ihash=hash(img);
        if (img.length>20_000_000 || (ext==='.png' && !img.subarray(0,8).equals(Buffer.from('89504e470d0a1a0a','hex'))) || (ext!=='.png' && !(img[0]===0xff&&img[1]===0xd8))) fail(`${slide.id}/${obj.id}: invalid or oversized image`);
        if (obj.image_sha256!==ihash) fail(`${slide.id}/${obj.id}: image hash mismatch`);
        const imageExt=ext==='.jpeg'?'.jpg':ext; obj.image=`assets/${ihash}${imageExt}`;
        assets.set(obj.image,img); obj._imageData=img.toString('base64'); obj._mime=imageExt==='.png'?'image/png':'image/jpeg';
      } else fail(`${slide.id}/${obj.id}: unsupported object type ${obj.type}`);
    }
    const scores = slide.objects.filter(o=>o.type==='score');
    for (const annotation of slide.objects.filter(o=>o.role==='score-annotation')) {
      const target = scores.find(o=>o.id===annotation.score_ref);
      if (!target || target.stage === 'clean') fail(`${slide.id}/${annotation.id}: annotation needs a non-clean score on the same slide`);
    }
    for (const score of scores.filter(o=>o.stage==='clean')) {
      for (const other of slide.objects.filter(o=>o!==score)) if (intersects(score.box,other.box)) fail(`${slide.id}/${score.id}: clean score overlaps ${other.id}`);
    }
    if (slide.surface==='accent' && contrast(slideTheme.foreground,slideTheme.background)<4.5 && slide.objects.some(o=>o.type==='text' && !o.color)) warnings.push(`${slide.id}: upstream accent-on color contrast is ${contrast(slideTheme.foreground,slideTheme.background).toFixed(2)}:1; review the actual text and choose a readable color`);
  }
  return {theme, assets, warnings};
}

function textStyle(o,t) {
  const kind = o.style || 'body';
  return {size:o.size || ({title:46,body:28,caption:17,mono:17})[kind], font:kind==='title' ? t.titleFont : (kind==='mono'?t.monoFont:t.bodyFont),
    bold:o.bold ?? (kind==='title'&&t.titleBold), color:color(o.color,t,kind==='caption'?'helper':'foreground'), align:o.align || 'left'};
}
function objectHtml(o,t) {
  const [x,y,w,h]=o.box, base=`position:absolute;left:${x}px;top:${y}px;width:${w}px;height:${h}px;`;
  const id=`data-object-id="${esc(o.id)}"`;
  if (o.type==='text') { const s=textStyle(o,t); return `<div ${id} class="jp-text" style="${base}font:${s.bold?'700':'400'} ${s.size}px/1.15 '${s.font}';color:${s.color};text-align:${s.align};">${esc(o.text).replaceAll('\n','<br>')}</div>`; }
  if (o.type==='shape') { const fill=color(o.fill,t,'none'), stroke=color(o.stroke,t,'foreground'), sw=o.stroke_width ?? (o.geometry==='line'?2:0); if(o.geometry==='line'){const horizontal=w>h;return `<div ${id} class="jp-shape" style="${base}background:${stroke==='none'?'transparent':stroke};${horizontal?`top:${y+h/2-sw/2}px;height:${sw}px;`:`left:${x+w/2-sw/2}px;width:${sw}px;`}"></div>`;} return `<div ${id} class="jp-shape" style="${base}background:${fill==='none'?'transparent':fill};border:${sw}px solid ${stroke==='none'?'transparent':stroke};${o.geometry==='ellipse'?'border-radius:50%;':''}"></div>`; }
  if (o.type==='table') { const rows=o.rows.map((r,i)=>`<tr>${r.map(c=>`<${i===0&&o.header?'th':'td'}>${esc(c)}</${i===0&&o.header?'th':'td'}>`).join('')}</tr>`).join(''); return `<table ${id} class="jp-table" style="${base}font:${o.size||24}px/1.15 '${t.bodyFont}';color:${t.foreground};--jp-border:${t.border};"><tbody>${rows}</tbody></table>`; }
  return `<img ${id} class="jp-score" alt="${esc(o.alt)}" style="${base}object-fit:contain;" src="data:${o._mime};base64,${o._imageData}">`;
}
function noteRecord(slide) { return {id:slide.id,title:slide.title,...slide.notes}; }
function noteText(slide) {
  const n=slide.notes, lines=[`Purpose: ${n.purpose}`,'Talk:',...n.talk.map(x=>`- ${x}`),`Transition: ${n.transition}`];
  for (const k of ['section','minutes','cue','interaction','delivery','advance','fallback','pronunciation']) if (n[k] !== undefined) lines.push(`${k}: ${n[k]}`);
  return lines.join('\n');
}
async function html(spec,t) {
  let page=await fs.readFile(path.join(root,'vendor/guizang-ppt-skill/assets',t.template),'utf8');
  const checksum=(await fs.readFile(path.join(root,'VENDOR_SHA256SUMS.txt'),'utf8')).split('\n').find(line=>line.endsWith(`  assets/${t.template}`))?.split('  ')[0];
  if (!checksum || checksum!==hash(Buffer.from(page))) fail(`Guizang template integrity mismatch: ${t.template}`);
  page=page.replace(/<title>[\s\S]*?<\/title>/,`<title>${esc(spec.title)}</title>`);
  page=page.replace(/^<link\b[^>]*https?:\/\/[^>]*>\s*$/gm,'');
  page=page.replace(/<script src="https:\/\/unpkg\.com\/lucide[^>]*><\/script>\s*<script>lucide\.createIcons\(\);<\/script>/,'');
  page=page.replace(/<script type="module">[\s\S]*?<\/script>/g,'');
  // No generated layout uses the decorative WebGL field. Suppress its RAF
  // even when an explicitly requested slide fade enables motion.
  page=page.replace("startGL();\naddEventListener('ppt-low-power-change', e=>{e.detail.on ? stopGL() : startGL();});",'/* Unified static background: decorative WebGL disabled. */');
  const css=`<style>\n:root{--paper:${t.paper};--paper-rgb:${rgbValues(t.paper).join(',')};--ink:${t.ink};--ink-rgb:${rgbValues(t.ink).join(',')};--paper-tint:${t.paperTint};--ink-tint:${t.inkTint};--accent:${t.accent};--accent-rgb:${rgbValues(t.accent).join(',')};--accent-on:${t.accentOn}}.slide.jp-slide{padding:0!important;display:flex!important;align-items:center!important;justify-content:center!important}.slide.jp-slide::before,.slide.jp-slide::after{display:none!important}canvas.bg{display:none!important}.jp-stage{position:relative;width:1280px;height:720px;flex:none;transform-origin:center center;overflow:hidden}.jp-text{white-space:normal;overflow:hidden;box-sizing:border-box}.jp-shape,.jp-score{box-sizing:border-box}.jp-table{border-collapse:collapse;table-layout:fixed}.jp-table td,.jp-table th{border:1px solid var(--jp-border);padding:7px 10px;text-align:left;overflow:hidden;vertical-align:middle}.jp-table th{font-weight:700}.jp-slide img{max-width:none!important}body.low-power #deck{transition:none!important}\n</style>`;
  page=page.replace('</head>',`${css}\n</head>`);
  const sections=spec.slides.map(s=>{const st=surfaceTheme(t,s.surface),surface=s.surface||'paper', mode=surface==='ink'?'dark':surface==='accent'?'accent':'light';return `<section class="slide ${mode} jp-slide" style="background:${st.background};color:${st.foreground}" aria-label="${esc(s.title)}" data-slide-id="${esc(s.id)}" data-jp-transition="${s.transition||'none'}" data-guizang-theme="${esc(spec.theme)}" data-guizang-reference="${esc(s.design_reference||'')}"><div class="jp-stage" style="background:${st.background}">${s.objects.map(o=>objectHtml(o,st)).join('\n')}</div></section>`;}).join('\n');
  page=page.replace(/<div id="deck">[\s\S]*?(?=<div id="nav">)/,`<div id="deck">\n${sections}\n</div>\n\n`);
  const notes=JSON.stringify(spec.slides.map(noteRecord)).replaceAll('<','\\u003c').replaceAll('\u2028','\\u2028').replaceAll('\u2029','\\u2029');
  page=page.replace(/const SPEAKER_NOTES = \[[\s\S]*?\];\s*window\.__SPEAKER_NOTES__ = SPEAKER_NOTES;/,`const SPEAKER_NOTES = ${notes};\nwindow.__SPEAKER_NOTES__ = SPEAKER_NOTES;`);
  page=page.replace('window.__pptPresenter?.onSlideChange(idx);',`window.__pptPresenter?.onSlideChange(idx); if (el.dataset.jpTransition==='fade' && !window.__lowPowerMode && !matchMedia('(prefers-reduced-motion: reduce)').matches) el.querySelector('.jp-stage')?.animate([{opacity:0},{opacity:1}],{duration:400,easing:'ease-out'});`);
  const hasFade=spec.slides.some(s=>s.transition==='fade');
  page=page.replace('</body>',`<script>(function(){function fit(){const k=Math.min(innerWidth/1280,innerHeight/720);document.querySelectorAll('.jp-stage').forEach(e=>e.style.transform='scale('+k+')')}addEventListener('resize',fit);fit();window.__setLowPowerMode?.(${hasFade?'window.__lowPowerMode':'true'},{persist:false})})();</script>\n</body>`);
  return page;
}

async function artifactModule() {
  if (process.env.KYNLO_NODE_MODULES) return import(pathToFileURL(path.join(process.env.KYNLO_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
  const require=createRequire(import.meta.url);
  try { return import(pathToFileURL(require.resolve('@oai/artifact-tool')).href); }
  catch { fail('Cannot find @oai/artifact-tool. Set KYNLO_NODE_MODULES to the existing bundled modules path; do not install automatically.'); }
}
async function artifactPptx(spec,t,out) {
  const {Presentation,PresentationFile}=await artifactModule();
  const p=Presentation.create({slideSize:{width:W,height:H}});
  for (const slide of spec.slides) {
    const stheme=surfaceTheme(t,slide.surface), s=p.slides.add(); s.background.fill=stheme.background;
    for (const o of slide.objects) {
      const [left,top,width,height]=o.box, position={left,top,width,height};
      if (o.type==='text') {
        const st=textStyle(o,stheme), shape=s.shapes.add({geometry:'textbox',name:o.id,position,fill:'none',line:{fill:'none',width:0}});
        shape.text=o.text; shape.text.style={fontSize:st.size,bold:st.bold,color:st.color,typeface:st.font,alignment:st.align,verticalAlignment:'top',insets:0,autoFit:'none'};
      } else if (o.type==='shape') {
        const linePosition=o.geometry==='line'?(width>height?{left,top:top+height/2,width,height:0}:{left:left+width/2,top,width:0,height}):position;
        s.shapes.add({geometry:o.geometry,name:o.id,position:linePosition,fill:color(o.fill,stheme,'none'),line:{style:'solid',fill:color(o.stroke,stheme,'foreground'),width:o.stroke_width ?? (o.geometry==='line'?2:0)}});
      } else if (o.type==='table') {
        const table=s.tables.add({rows:o.rows.length,columns:o.rows[0].length,left,top,width,height,values:o.rows});
        table.borders.assign({style:'solid',fill:stheme.border,width:1});
        for(let r=0;r<o.rows.length;r++) for(let c=0;c<o.rows[0].length;c++) {
          const cell=table.getCell(r,c); cell.fill=stheme.background; cell.text.style={fontSize:o.size||24,color:stheme.foreground,typeface:t.bodyFont,bold:!!(o.header&&r===0)};
        }
      } else {
        const bytes=Buffer.from(o._imageData,'base64');
        s.images.add({blob:bytes,contentType:o._mime,alt:o.alt,fit:'contain',position});
      }
    }
    s.speakerNotes.text=noteText(slide);
  }
  await (await PresentationFile.exportPptx(p)).save(out);
}

async function pptxGenJs(spec,t,out) {
  const require=createRequire(import.meta.url);
  let PptxGenJS;
  try { PptxGenJS=process.env.KYNLO_NODE_MODULES ? require(path.join(process.env.KYNLO_NODE_MODULES,'pptxgenjs')) : require('pptxgenjs'); }
  catch { fail('Cannot find the existing PptxGenJS dependency. Set KYNLO_NODE_MODULES; do not install automatically.'); }
  const p=new PptxGenJS();
  p.defineLayout({name:'KYNLO_1280',width:W/96,height:H/96}); p.layout='KYNLO_1280'; p.title=spec.title;
  const rgb=c=>c==='none'?'FFFFFF':c.slice(1);
  for (const slide of spec.slides) {
    const stheme=surfaceTheme(t,slide.surface), s=p.addSlide(); s.background={color:rgb(stheme.background)};
    for (const o of slide.objects) {
      const [x,y,w,h]=o.box.map(v=>v/96), position={x,y,w,h};
      if (o.type==='text') {
        const st=textStyle(o,stheme);
        s.addText(o.text,{...position,objectName:o.id,fontFace:st.font,fontSize:st.size*.75,bold:st.bold,color:rgb(st.color),align:st.align,valign:'top',margin:0,breakLine:false});
      } else if (o.type==='shape') {
        const fill=color(o.fill,stheme,'none'),stroke=color(o.stroke,stheme,'foreground'),width=o.stroke_width ?? (o.geometry==='line'?2:0);
        const linePosition=o.geometry==='line'?(w>h?{x,y:y+h/2,w,h:0}:{x:x+w/2,y,w:0,h}):position;
        s.addShape(o.geometry,{...linePosition,objectName:o.id,fill:{color:rgb(fill),transparency:fill==='none'?100:0},line:{color:rgb(stroke),transparency:stroke==='none'||width===0?100:0,width:width*.75}});
      } else if (o.type==='table') {
        const values=o.rows.map((row,r)=>row.map(value=>({text:value,options:{bold:!!(o.header&&r===0)}})));
        s.addTable(values,{...position,objectName:o.id,fontFace:t.bodyFont,fontSize:(o.size||24)*.75,color:rgb(stheme.foreground),fill:{color:rgb(stheme.background)},border:{pt:.75,color:rgb(stheme.border)},margin:[5,7.5,5,7.5],rowH:h/o.rows.length,autoPage:false});
      } else {
        s.addImage({...position,objectName:o.id,altText:o.alt,data:`${o._mime};base64,${o._imageData}`,sizing:{type:'contain',w,h}});
      }
    }
    s.addNotes(noteText(slide));
  }
  await p.writeFile({fileName:out});
}

async function addNativeTransitions(spec,out) {
  if (!spec.slides.some(s=>s.transition==='fade')) return;
  const require=createRequire(import.meta.url);
  let JSZip;
  try { JSZip=process.env.KYNLO_NODE_MODULES ? require(path.join(process.env.KYNLO_NODE_MODULES,'jszip')) : require('jszip'); }
  catch { fail('The existing JSZip dependency is required to write native fade transitions.'); }
  const zip=await JSZip.loadAsync(await fs.readFile(out));
  for (const [i,slide] of spec.slides.entries()) if(slide.transition==='fade') {
    const name=`ppt/slides/slide${i+1}.xml`, item=zip.file(name);
    if(!item) fail(`${slide.id}: slide XML missing while adding transition`);
    let xml=await item.async('string');
    const tail=xml.slice(xml.lastIndexOf('</p:cSld>')+9);
    if(!xml.includes('</p:cSld>') || /<p:(transition|timing|extLst)\b/.test(tail) || !/<\/p:sld>\s*$/.test(xml)) fail(`${slide.id}: unexpected slide structure; cannot safely insert native transition`);
    xml=xml.replace(/<\/p:sld>\s*$/, '<p:transition spd="med"><p:fade/></p:transition></p:sld>');
    zip.file(name,xml);
  }
  await fs.writeFile(out,await zip.generateAsync({type:'nodebuffer',compression:'DEFLATE'}));
}

async function main() {
  const a=args(process.argv.slice(2));
  if (a.list==='styles') { console.log(JSON.stringify({source:catalog.sources,themes:Object.entries(catalog.themes).map(([id,t])=>({id,family:t.family,label:t.label,ink:t.ink,paper:t.paper,accent:t.accent}))},null,2)); return; }
  if (a.list==='templates') {
    const options=[['editorial','Guizang Editorial','vendor/guizang-ppt-skill/assets/template.html','A01–A10'],['swiss','Guizang Swiss','vendor/guizang-ppt-skill/assets/template-swiss.html','S01–S22'],['opensource','Open-source minimalist adaptations','vendor/open-source',null],['academic','Academic clean-score adaptation','vendor/guizang-ppt-skill/assets/template.html',null]];
    console.log(JSON.stringify({templates:options.map(([id,label,source,layout_references])=>({id,label,source,palettes:Object.entries(catalog.themes).filter(([,t])=>t.family===id).map(([palette,t])=>({id:palette,label:t.label,designSource:t.designSource||null})),layout_references,automatic_layout_generation:false})),note:'Source layouts and downloadable reference templates guide editable reconstruction; they are not automatic or certified exact conversions.'},null,2)); return;
  }
  const specPath=path.resolve(a.spec), output=path.resolve(a.out);
  const raw=await fs.readFile(specPath,'utf8'); const spec=JSON.parse(raw), originalHash=hash(Buffer.from(raw));
  let selection=null,selectionStatus=null;
  if(a.selection){
    const verified=await validateSelection(root,JSON.parse(await fs.readFile(path.resolve(a.selection),'utf8')));selection=verified.selection;selectionStatus=verified.status;
    if((a.template&&a.template!==selection.style)||(a.theme&&a.theme!==selection.theme))fail('CLI template/theme conflict with the selected visual preview');
    a.template=selection.style;a.theme=selection.theme;
  }
  if (a.template && a.template!==spec.style && !a.theme) fail('Switching template families requires a compatible --theme; use --list-templates');
  if (a.template) spec.style=a.template;
  if (a.theme) spec.theme=a.theme;
  const {theme,assets,warnings}=await validate(spec,path.dirname(specPath));
  if(selectionStatus==='historical')warnings.push('This selection uses an archived gallery preview; inspect the rebuilt slides before delivery.');
  try { await fs.lstat(output); fail(`Output already exists: ${output}`); } catch(e) { if (e.code!=='ENOENT') throw e; }
  await fs.mkdir(path.dirname(output),{recursive:true});
  const temporary=await fs.mkdtemp(path.join(path.dirname(output),`.${path.basename(output)}-building-`));
  try {
    for (const [name,bytes] of assets) { const target=path.join(temporary,name); await fs.mkdir(path.dirname(target),{recursive:true}); await fs.writeFile(target,bytes); }
    await fs.writeFile(path.join(temporary,'deck.html'),await html(spec,theme),'utf8');
    if (a.backend==='artifact') await artifactPptx(spec,theme,path.join(temporary,'deck.pptx'));
    else await pptxGenJs(spec,theme,path.join(temporary,'deck.pptx'));
    await addNativeTransitions(spec,path.join(temporary,'deck.pptx'));
    const persisted=JSON.parse(JSON.stringify(spec));
    for (const s of persisted.slides) for (const o of s.objects) { delete o._imageData; delete o._mime; }
    await fs.writeFile(path.join(temporary,'spec.json'),JSON.stringify(persisted,null,2)+'\n');
    const manifest={schema:1,source_spec_sha256:originalHash,guizang_commit:catalog.upstream_commit,style:spec.style,theme:spec.theme,theme_label:theme.label,source_template:`vendor/guizang-ppt-skill/assets/${theme.template}`,selection_overrides:{...(a.template?{template:a.template}:{}),...(a.theme?{theme:a.theme}:{})},fonts:{title:theme.titleFont,body:theme.bodyFont,mono:theme.monoFont},design_references:spec.slides.map(s=>({slide_id:s.id,reference:s.design_reference||null})),warnings,pptx_backend:a.backend,slide_ids:spec.slides.map(s=>s.id),assets:[...assets].map(([file,bytes])=>({file,sha256:hash(bytes)})),visual_qa:'NOT RUN',music_review:'NOT RUN'};
    if(theme.designSource)manifest.visual_source=theme.designSource;
    if(selection){manifest.template_selection=selection;manifest.template_selection_status=selectionStatus;await fs.writeFile(path.join(temporary,'template-selection.json'),JSON.stringify(selection,null,2)+'\n');}
    await fs.writeFile(path.join(temporary,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
    await fs.rename(temporary,output);
    console.log(JSON.stringify({status:'built',output,style:spec.style,theme:spec.theme,warnings,slides:spec.slides.length,visual_qa:'NOT RUN',music_review:'NOT RUN'},null,2));
  } catch(e) { console.error(`Build failed; partial files retained for inspection at ${temporary}`); throw e; }
}
main().catch(e=>{console.error(e.stack || String(e));process.exitCode=1});

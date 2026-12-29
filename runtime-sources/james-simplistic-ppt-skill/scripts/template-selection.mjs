import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';

export const sha256=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const hex=/^[a-f0-9]{64}$/;
function safe(root,relative){if(typeof relative!=='string'||path.isAbsolute(relative)||relative.split(/[\\/]/).some(x=>x==='..'||x===''))throw Error('Unsafe gallery path');return path.join(root,relative);}

export async function checkGallery(root){
  const directory=path.join(root,'assets/template-gallery');
  const raw=await fs.readFile(path.join(directory,'manifest.json'));
  const manifest=JSON.parse(raw),catalog=JSON.parse(await fs.readFile(path.join(root,'assets/guizang-style-catalog.json'),'utf8'));
  if(manifest.version!==1||!Array.isArray(manifest.themes)||!manifest.files||!manifest.source_fingerprints)throw Error('Invalid visual gallery manifest');
  if(new Set(manifest.themes.map(t=>t.theme)).size!==manifest.themes.length||manifest.themes.length!==Object.keys(catalog.themes).length)throw Error('Visual gallery palette inventory differs');
  for(const [file,expected] of Object.entries(manifest.source_fingerprints)){if(!hex.test(expected)||sha256(await fs.readFile(safe(root,file)))!==expected)throw Error(`Visual gallery is stale: ${file}`);}
  for(const [file,expected] of Object.entries(manifest.files)){if(!hex.test(expected)||sha256(await fs.readFile(safe(directory,file)))!==expected)throw Error(`Visual gallery file missing or changed: ${file}`);}
  for(const item of manifest.themes){if(!catalog.themes[item.theme]||catalog.themes[item.theme].family!==item.style||!Array.isArray(item.previews)||item.previews.length!==3)throw Error('Invalid gallery theme');for(const preview of item.previews)if(manifest.files[preview.file]!==preview.sha256)throw Error('Preview is not bound to the gallery manifest');}
  return {directory,manifest,gallery_sha256:sha256(raw)};
}

export async function createSelection(root,theme,selectedBy){
  if(!['user','delegated'].includes(selectedBy))throw Error('selected_by must be user or delegated');
  const gallery=await checkGallery(root),item=gallery.manifest.themes.find(t=>t.theme===theme);
  if(!item)throw Error('Choose a palette shown in the visual gallery');
  return {version:1,style:item.style,theme,selected_by:selectedBy,gallery_sha256:gallery.gallery_sha256,preview_sha256:item.previews[0].sha256};
}

export async function validateSelection(root,selection){
  if(!selection||Object.keys(selection).some(k=>!['version','style','theme','selected_by','gallery_sha256','preview_sha256'].includes(k)))throw Error('Invalid visual template selection receipt');
  const expected=await createSelection(root,selection.theme,selection.selected_by);
  if(Object.keys(expected).every(k=>selection[k]===expected[k]))return {selection:expected,status:'current'};
  if(!hex.test(selection.gallery_sha256||'')||selection.gallery_sha256===expected.gallery_sha256)throw Error('Template selection does not match the current visual gallery; show its previews and record the choice again');
  const history=path.join(root,'assets/template-gallery-history',selection.gallery_sha256);
  try{
    const bytes=await fs.readFile(path.join(history,'manifest.json'));if(sha256(bytes)!==selection.gallery_sha256)throw Error('Archive hash differs');
    const old=JSON.parse(bytes),item=old.themes.find(t=>t.theme===selection.theme&&t.style===selection.style);
    if(!item||selection.version!==1||item.previews[0].sha256!==selection.preview_sha256)throw Error('Archive choice differs');
    if(sha256(await fs.readFile(safe(history,item.previews[0].file)))!==selection.preview_sha256)throw Error('Archive preview changed');
    const oldCatalogBytes=await fs.readFile(path.join(history,'source-catalog.json'));
    if(sha256(oldCatalogBytes)!==old.source_fingerprints['assets/guizang-style-catalog.json'])throw Error('Archive catalog changed');
    const oldCatalog=JSON.parse(oldCatalogBytes),now=JSON.parse(await fs.readFile(path.join(root,'assets/guizang-style-catalog.json')));
    if(JSON.stringify(oldCatalog.themes[selection.theme])!==JSON.stringify(now.themes[selection.theme]))throw Error('Selected theme changed');
    return {selection:{...selection},status:'historical'};
  }catch{throw Error('Template selection does not match the current or a verified archived visual gallery; show its previews and record the choice again');}
}

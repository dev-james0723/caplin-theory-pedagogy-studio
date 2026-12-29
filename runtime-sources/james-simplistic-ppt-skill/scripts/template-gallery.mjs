#!/usr/bin/env node
// Read/show the local gallery, or record an already-made user choice.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {checkGallery,createSelection} from './template-selection.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
async function main(){
  const args=process.argv.slice(2);
  if(args.length===1&&['--show','--check'].includes(args[0])){
    const g=await checkGallery(root);
    console.log(JSON.stringify({status:'PASS',gallery:path.join(g.directory,'index.html'),boards:Object.fromEntries(Object.entries(g.manifest.boards).map(([k,v])=>[k,path.join(g.directory,v)])),themes:g.manifest.themes.map(t=>({code:t.code,style:t.style,theme:t.theme,label:t.label,preview:path.join(g.directory,t.previews[0].file)})),instruction:'Display the board images or open the visual gallery before asking for a choice. This command does not prove a user saw or selected a preview.'},null,2));return;
  }
  const values={};for(let i=0;i<args.length;i+=2){if(!['--select','--selected-by','--out'].includes(args[i])||!args[i+1]||values[args[i]])throw Error('Use --show, --check, or --select PALETTE --selected-by user|delegated --out NEW_JSON');values[args[i]]=args[i+1];}
  if(!values['--select']||!values['--selected-by']||!values['--out'])throw Error('Use --show, --check, or --select PALETTE --selected-by user|delegated --out NEW_JSON');
  const selection=await createSelection(root,values['--select'],values['--selected-by']);
  await fs.writeFile(path.resolve(values['--out']),JSON.stringify(selection,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({status:'recorded',path:path.resolve(values['--out']),...selection},null,2));
}
main().catch(e=>{console.error(e.message);process.exitCode=1});

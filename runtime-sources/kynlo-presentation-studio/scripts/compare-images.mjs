#!/usr/bin/env node
// Side-by-side evidence and a diagnostic pixel difference, never visual sign-off.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
const require=createRequire(import.meta.url);
const sharp=process.env.KYNLO_NODE_MODULES ? require(path.join(process.env.KYNLO_NODE_MODULES,'sharp')) : require('sharp');
const [deck,qa]=process.argv.slice(2);
const spec=JSON.parse(await fs.readFile(path.join(deck,'spec.json'),'utf8'));
const slides=[];
for(let i=0;i<spec.slides.length;i++) {
  const n=String(i+1).padStart(2,'0'), left=path.join(qa,`html-${n}.png`), right=path.join(qa,`pptx-${n}.png`);
  const [a,b]=await Promise.all([sharp(left).resize(1280,720).removeAlpha().raw().toBuffer(),sharp(right).resize(1280,720).removeAlpha().raw().toBuffer()]);
  let sum=0;for(let j=0;j<a.length;j++)sum+=Math.abs(a[j]-b[j]);
  const mean=sum/(a.length*255);
  await sharp({create:{width:2560,height:720,channels:3,background:'#ffffff'}}).composite([{input:left,left:0,top:0},{input:right,left:1280,top:0}]).png().toFile(path.join(qa,`compare-${n}.png`));
  slides.push({id:spec.slides[i].id,mean_pixel_difference:Number(mean.toFixed(4)),manual_review:'REQUIRED'});
}
await fs.writeFile(path.join(qa,'visual-comparison.json'),JSON.stringify({status:'REVIEW REQUIRED',meaning:'Pixel difference is diagnostic; inspect every side-by-side image and score independently.',slides},null,2)+'\n');
console.log(JSON.stringify(slides,null,2));

import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {FIX_ACCESSORY_LAYER,FIX_FRINGE_LAYER,ACCESSORY_WINDOW,FRINGE_WINDOW,EYE_CORNERS,OBSERVED_FIRST,
 layerOpacity,fitSimilarity,applySimilarity,invertSimilarity,pushPullFill,distanceTo,prepareAccessoryLayers,ownerEndComposite,accessoryFrame} from '../Taquin deux visages interpolés/accessory-layers.mjs';

// Public data only: landmarks detected on the five attributed internet
// portraits. The portrait pixels and segmentation planes below are synthetic
// (drawn from those landmarks), so no photograph is needed.
const base=new URL('../Taquin deux visages interpolés/qa/internet-five/',import.meta.url);
const readJson=name=>JSON.parse(readFileSync(new URL(name,base),'utf8'));
const fixture=readJson('detected-landmarks.json'),topology=readJson('mediapipe-topology.json');
const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
const between=(start,end)=>page.slice(page.indexOf(start),page.indexOf(end,page.indexOf(start)));

test('layer opacity is exactly 1 at its owner end and exactly 0 at the other end, with a short window',()=>{
 assert.ok(FIX_ACCESSORY_LAYER||FIX_FRINGE_LAYER,'at least one layer is enabled');
 for(const window of [ACCESSORY_WINDOW,FRINGE_WINDOW]){
  assert.equal(layerOpacity(0,'A',window),1);assert.equal(layerOpacity(1,'A',window),0);
  assert.equal(layerOpacity(0,'B',window),0);assert.equal(layerOpacity(1,'B',window),1);
  assert.equal(layerOpacity(-1,'A',window),1);assert.equal(layerOpacity(2,'B',window),1);
  // Clearly present or absent outside the window: no long translucent ghost.
  assert.equal(layerOpacity(window.start,'A',window),1);assert.equal(layerOpacity(window.end,'A',window),0);
  assert.ok(Math.abs(layerOpacity((window.start+window.end)/2,'B',window)-.5)<1e-12);
  assert.ok(window.end-window.start<=.4,'transition window stays short');
  let previous=-1;for(let t=0;t<=1.0000001;t+=.01){const v=layerOpacity(t,'B',window);assert.ok(v>=previous-1e-15);previous=v;
   assert.ok(Math.abs(layerOpacity(t,'A',window)+v-1)<1e-12)}
 }
 assert.throws(()=>layerOpacity(.5,'C',ACCESSORY_WINDOW),TypeError);
 assert.throws(()=>layerOpacity(.5,'A',{start:.7,end:.3}),RangeError);
});

test('rigid similarity from public eye corners: identity at the owner end, exact recovery and inverse',()=>{
 const points=fixture.portraits[3].landmarks.map(p=>({x:p.x*768,y:p.y*768}));
 const corners=EYE_CORNERS.map(id=>points[id]);
 const identity=fitSimilarity(corners,corners);
 for(const [key,value] of Object.entries({a:1,b:0,tx:0,ty:0}))assert.ok(Math.abs(identity[key]-value)<1e-9,key);
 const truth={a:Math.cos(.2)*1.1,b:Math.sin(.2)*1.1,tx:13.5,ty:-7.25};
 const moved=corners.map(p=>applySimilarity(truth,p)),fitted=fitSimilarity(corners,moved);
 for(const key of ['a','b','tx','ty'])assert.ok(Math.abs(fitted[key]-truth[key])<1e-9,key);
 const back=invertSimilarity(fitted);
 for(const p of corners){const q=applySimilarity(back,applySimilarity(fitted,p));assert.ok(Math.hypot(q.x-p.x,q.y-p.y)<1e-9)}
 assert.equal(fitSimilarity(corners,corners.slice(1)),null);
 assert.equal(fitSimilarity([corners[0],corners[0]],[corners[0],corners[0]]),null);
});

test('push-pull keeps known colours exactly and fills holes with neighbouring colours only',()=>{
 const width=32,height=16,rgba=new Uint8Array(width*height*4),known=new Float32Array(width*height);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){const i=y*width+x,left=x<16;rgba.set(left?[200,120,90,255]:[100,60,40,255],i*4);known[i]=x>=12&&x<20?0:1}
 // a hole whose interior is garbage: it must not leak into the fill
 for(let y=0;y<height;y++)for(let x=12;x<20;x++)rgba.set([0,255,0,255],(y*width+x)*4);
 const fill=pushPullFill(rgba,width,height,known);
 for(let i=0;i<width*height;i++){
  if(known[i])for(let c=0;c<3;c++)assert.ok(Math.abs(fill[i*3+c]-rgba[i*4+c])<1e-3);
  else{assert.ok(fill[i*3+1]<=120.001&&fill[i*3+1]>=59.999,'green only from known neighbours');assert.ok(fill[i*3]>=99.999&&fill[i*3]<=200.001)}
 }
 const left=fill[(8*width+12)*3],right=fill[(8*width+19)*3];assert.ok(left>right,'fill follows the nearest known side');
});

// Synthetic 384-px portrait drawn from a public landmark set: skin, two dark
// brows, a black frame around the eyes with class-5 confidence on it only,
// and a fringe (class 1) over the upper oval.
function syntheticPortrait(index=0,size=384){
 const points=fixture.portraits[index].landmarks.map(p=>({x:p.x*size,y:p.y*size})),count=size*size;
 const rgba=new Uint8Array(count*4),hair=new Float32Array(count),accessories=new Float32Array(count),alpha=new Uint8Array(count).fill(255);
 const skin=[205,160,130],brow=[60,40,30],frame=[15,15,18],fringe=[70,45,30];
 const centre=(i,j)=>({x:(points[i].x+points[j].x)/2,y:(points[i].y+points[j].y)/2});
 const eyes=[centre(33,133),centre(362,263)],iod=Math.hypot(eyes[1].x-eyes[0].x,eyes[1].y-eyes[0].y);
 // Brows sit 2 px above the frame's top, where a dark-structure refinement could absorb them.
 const browCentres=eyes.map(e=>({x:e.x,y:e.y-.24*iod-2-.035*iod})),top=points[10];
 const kind=new Uint8Array(count);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const i=y*size+x;let colour=skin.map((v,c)=>v-(c===0?y*.02:0));
  for(const b of browCentres)if(Math.abs(x-b.x)<.22*iod&&Math.abs(y-b.y)<.035*iod){colour=brow;kind[i]=2}
  for(const e of eyes){const r=Math.hypot((x-e.x)/(.32*iod),(y-e.y)/(.24*iod));if(r>.86&&r<1){colour=frame;kind[i]=1;accessories[i]=.95}}
  if(Math.abs(y-eyes[0].y)<.02*iod&&x>eyes[0].x+.3*iod&&x<eyes[1].x-.3*iod){colour=frame;kind[i]=1;accessories[i]=.95}
  if(y<top.y+.35*iod&&Math.abs(x-top.x)<.6*iod){colour=fringe;kind[i]=3;hair[i]=.95}
  rgba.set([...colour.map(Math.round),255],i*4);
 }
 return {size,points,rgba,hair,accessories,alpha,kind,eyes,iod,browCentres};
}

test('glasses layer: class-5 frame becomes one rigid group, brows are not absorbed, owner end is exact',{skip:!FIX_ACCESSORY_LAYER},()=>{
 const d=syntheticPortrait();
 const layers=prepareAccessoryLayers({rgba:d.rgba,width:d.size,height:d.size,points:d.points,faceOval:topology.faceOval,matteAlpha:d.alpha,
  segmentation:{width:d.size,height:d.size,hair:d.hair,accessories:d.accessories}});
 assert.ok(layers);
 const glasses=layers.groups.filter(g=>g.kind==='glasses');
 assert.equal(glasses.length,1);assert.deepEqual(glasses[0].anchors,[...EYE_CORNERS]);
 let frameFilled=0,frameCount=0,browAlpha=0,browCount=0;
 const nearFrame=distanceTo(Uint8Array.from(d.kind,k=>k===1?1:0),d.size,d.size);
 for(let i=0;i<d.size*d.size;i++){
  if(d.kind[i]===1){frameCount++;assert.equal(layers.aux[i*4+3],255,'frame is opaque in its layer');assert.ok(layers.mask[i*4+1]>0,'frame pixel flagged synthesized in the base');
   if(Math.abs(layers.aux[i*4]-205)<25&&Math.abs(layers.aux[i*4+1]-160)<25)frameFilled++}
  // Within 4 px the layer keeps its feathered margin; beyond it a brow must stay skin.
  if(d.kind[i]===2&&nearFrame[i]>4.5){browCount++;browAlpha+=layers.aux[i*4+3]}
 }
 assert.ok(frameFilled/frameCount>.95,'clean base shows skin under the frame');
 assert.ok(browCount>50);assert.equal(browAlpha,0,'dark brows next to the frame stay in the skin layer');
 const composite=ownerEndComposite(d.rgba,layers);let worst=0;
 for(let i=0;i<d.size*d.size;i++)for(let c=0;c<3;c++)worst=Math.max(worst,Math.abs(composite[i*3+c]-d.rgba[i*4+c]));
 assert.ok(worst<=1,'base + layers at the owner end reproduce the prepared portrait');
 // At the owner end the placement is the identity; at the other end the layer is invisible.
 const start=accessoryFrame(layers,d.points,d.points,0,'A',{size:d.size});
 assert.ok(start.length>=1);for(const f of start){assert.equal(f.opacity,1);for(const [v,e] of f.inverse.map((v,k)=>[v,[1,0,0,0][k]]))assert.ok(Math.abs(v-e)<1e-9)}
 for(const f of accessoryFrame(layers,d.points,d.points,1,'A',{size:d.size}))assert.equal(f.opacity,0);
 for(const f of accessoryFrame(layers,d.points,d.points,1,'B',{size:d.size}))assert.equal(f.opacity,1);
});

test('fringe layer: hair in the oval is synthesized under an opaque layer, observed-first weight is bounded',{skip:!FIX_FRINGE_LAYER},()=>{
 const d=syntheticPortrait(1);
 const layers=prepareAccessoryLayers({rgba:d.rgba,width:d.size,height:d.size,points:d.points,faceOval:topology.faceOval,matteAlpha:d.alpha,
  segmentation:{width:d.size,height:d.size,hair:d.hair,accessories:new Float32Array(d.size*d.size)}});
 assert.ok(layers.stats.hairPixels>0);assert.equal(layers.groups.length,0);
 let checked=0;
 for(let i=0;i<d.size*d.size;i++){
  const synth=layers.mask[i*4+1],alpha=layers.mask[i*4],observed=layers.mask[i*4+2];
  if(synth>0){assert.equal(alpha,255,'every synthesized texel is covered by its layer at the owner end');checked++}
  assert.ok(observed<=255&&observed>=0);
  if(!synth)assert.ok(observed===0||layers.aux[i*4+3]===0,'hair weight never leaks outside hair holes');
 }
 assert.ok(checked>100);
 assert.ok(OBSERVED_FIRST>0&&OBSERVED_FIRST<1,'synthesized texels keep a nonzero weight: no division by zero');
 const composite=ownerEndComposite(d.rgba,layers);
 for(let i=0;i<d.size*d.size;i++)for(let c=0;c<3;c++)assert.ok(Math.abs(composite[i*3+c]-d.rgba[i*4+c])<=1);
});

test('without segmentation planes no layer is built (announced oval fallback keeps the old path)',()=>{
 const d=syntheticPortrait();
 assert.equal(prepareAccessoryLayers({rgba:d.rgba,width:d.size,height:d.size,points:d.points,faceOval:topology.faceOval,matteAlpha:d.alpha,segmentation:null}),null);
 assert.equal(prepareAccessoryLayers({rgba:d.rgba,width:d.size,height:d.size,points:d.points.slice(0,10),faceOval:topology.faceOval,matteAlpha:d.alpha,segmentation:{width:1,height:1,hair:[0],accessories:[0]}}),null);
});

test('preparation keeps the hair and accessory confidence planes, copied before the model result is released',async()=>{
 const prepareSource=between('async function prepareWhitePortrait(','async function extractHeadRing(');
 const size=40,input=new Uint8ClampedArray(size*size*4).fill(200);
 const planes=Array.from({length:6},(_,k)=>new Float32Array(size*size).fill(k/10));
 const result={confidenceMasks:planes.map(data=>({width:size,height:size,getAsFloat32Array:()=>data})),close(){planes.forEach(p=>p.fill(-1))}};
 const prepare=new Function('SIZE','state','headRingBasis','ensureSegmenter','createPortraitMatte','compositePortraitOnWhite','makeCanvas','headRingFromMaskSampler','bilinearMaskValue','console',prepareSource+';return prepareWhitePortrait')(
  size,{faceOval:[0,1,2,3]},()=>({down:{x:0,y:1}}),async()=>({segment:()=>result}),
  options=>({width:size,height:size,alpha:new Uint8ClampedArray(size*size).fill(255),method:'head-segmentation',warning:'',options}),(rgba)=>rgba,
  ()=>({getContext:()=>({createImageData:()=>({data:new Uint8ClampedArray(input.length)}),putImageData(){}})}),()=>null,()=>0,{warn(){}});
 const photo={getContext:()=>({getImageData:()=>({data:input})})};
 const matte=await prepare(photo,[{x:.3,y:.3},{x:.7,y:.3},{x:.7,y:.7},{x:.3,y:.7}]);
 assert.equal(matte.segmentation.width,size);assert.equal(matte.segmentation.height,size);
 assert.ok(matte.segmentation.hair.every(v=>Math.abs(v-.1)<1e-6),'class 1 kept after close()');
 assert.ok(matte.segmentation.accessories.every(v=>Math.abs(v-.5)<1e-6),'class 5 kept after close()');
});

test('the WebGL full morph applies layers only to the prepared pair and keeps exact endpoints',()=>{
 const uniforms=between('function accessoryUniforms(','function applyLayerUniforms(');
 assert.match(uniforms,/sources\[0\]!==state\.photos\[0\]\|\|sources\[1\]!==state\.photos\[1\]\)return null/);
 const renderSource=between('function renderFullMorph(','function manualGeometryIsSafe(');
 assert.match(renderSource,/if\(v\.a<=0\)return renderPortraitEndpoint\(canvas,0,sources\[0\]\);/);
 assert.match(renderSource,/if\(v\.a>=1\)return renderPortraitEndpoint\(canvas,1,sources\[1\]\);/);
 // Output alpha is unchanged by the observed-first colour weights.
 assert.match(page,/if\(uLayers>0\.5\)\{float colorA=weightA\*\(1\.0-uObservedFirst\*m1\.b\);float colorB=weightB\*\(1\.0-uObservedFirst\*m2\.b\)/);
});

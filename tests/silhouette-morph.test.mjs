import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {assessSampledMorphPath} from '../Taquin deux visages interpolés/full-face-morph.mjs';
import {createPortraitMatte,compositePortraitOnWhite,extendPortraitColors,matteSignedDistance} from '../Taquin deux visages interpolés/portrait-matte.mjs';

// Head and silhouette (C1) of the 2D "Morphing complet": synthetic data only.
const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
const between=(start,end)=>page.slice(page.indexOf(start),page.indexOf(end,page.indexOf(start)));
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));

test('sampled path details list the folding triangles by input index',()=>{
 const first=[{x:0,y:0},{x:10,y:0},{x:0,y:10},{x:20,y:0},{x:21,y:0},{x:20,y:1}],triangles=[[3,4,5],[0,1,2]];
 const folded=assessSampledMorphPath(first,first,triangles,t=>first.map((p,i)=>i===2?{x:p.x,y:p.y*(1-2*Math.sin(Math.PI*t))}:{...p}),{details:true});
 assert.equal(folded.failed.length,1);assert.equal(folded.failed[0].index,1);assert.equal(folded.failed[0].flipped,true);
 assert.ok(Math.abs(folded.failed[0].weight-100/101)<1e-9);
 const plain=assessSampledMorphPath(first,first,triangles,()=>first);
 assert.equal('failed' in plain,false,'without details the result keeps its previous shape');
});

// Canvas fallback of FIX_SDF_SILHOUETTE, with the real colour tables of the page.
function canvasBlend(){
 const tables=between('const MORPH_LINEAR=','function blendMorphPixels(');
 const source=between('function blendSilhouettePixels(','function morphTopologyMatches(');
 return new Function('clamp','warpDistanceFields','silhouetteFeather',tables+source+';return blendSilhouettePixels')(
  clamp,(_size,silhouette)=>silhouette.fields,(silhouette,t)=>silhouette.feathers[0]+(silhouette.feathers[1]-silhouette.feathers[0])*t);
}

test('silhouette blend: plain colour mix inside the interpolated head, white outside, no single-head rim',()=>{
 const blend=canvasBlend(),dark=[20,20,20,255],skin=[200,150,120,255];
 // Pixel 0: deep in A only (A's hair beside B's jaw); pixel 1: outside both heads; pixel 2: inside both.
 const fields=[new Float32Array([-20,30,-20]),new Float32Array([4,40,-20])];
 const run=t=>{const first=new Uint8ClampedArray([...dark,...dark,...dark]),second=new Uint8ClampedArray([...skin,...skin,...skin]);
  return blend(first,second,{t,textureMix:t,silhouette:{fields,feathers:[1,1]}},3)};
 const linear=c=>{c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4},srgb=c=>255*(c<=.0031308?c*12.92:1.055*c**(1/2.4)-.055);
 for(const t of [.1,.5,.75,.9]){
  const out=run(t),covered=(1-t)*-20+t*4<-1;
  for(let c=0;c<3;c++){
   const mixed=srgb(linear(dark[c])*(1-t)+linear(skin[c])*t);
   if(covered)assert.ok(Math.abs(out[c]-mixed)<=1.5,`pixel 0 at ${t}: ${out[c]} vs mix ${mixed}`);
   assert.equal(out[4+c],255);
   assert.ok(Math.abs(out[8+c]-mixed)<=1.5);
  }
  assert.equal(out[3],255);
 }
 // At 75 % the A-only pixel is no longer A's dark colour (the old rim) but mostly B.
 const rim=run(.75);assert.ok(rim[0]>150,'no dark rim: '+rim[0]);
});

test('silhouette data reproduces the prepared portrait as the limit of the blend at both ends',()=>{
 const size=24,rgba=new Uint8ClampedArray(size*size*4),faceOval=Array.from({length:24},(_,k)=>({x:11.5+7*Math.cos(k*Math.PI/12),y:11.5+8*Math.sin(k*Math.PI/12)}));
 for(let y=0;y<size;y++)for(let x=0;x<size;x++)rgba.set([40+x*5,90,200-y*4,255],(y*size+x)*4);
 // No segmentation: the real matte falls back to the face oval with its usual feather.
 const matte=createPortraitMatte({width:size,height:size,faceOval,featherPx:2}),prepared=compositePortraitOnWhite(rgba,matte);
 assert.ok(matte.alpha.some(value=>value>0&&value<255),'the matte has a soft edge');
 const extended=extendPortraitColors(rgba,matte),distance=matteSignedDistance(matte),blend=canvasBlend(),other=new Uint8ClampedArray(rgba.length).fill(255);
 for(const [t,first,second] of [[1e-9,extended,other],[1-1e-9,other,extended]]){
  const out=blend(first.slice(),second.slice(),{t,textureMix:t,silhouette:{fields:t<.5?[distance,new Float32Array(size*size).fill(99)]:[new Float32Array(size*size).fill(99),distance],feathers:[matte.featherPx/2,matte.featherPx/2]}},size);
  for(let i=0;i<out.length;i++)assert.ok(Math.abs(out[i]-prepared[i])<=1,`t=${t} byte ${i}: ${out[i]} vs ${prepared[i]}`);
 }
});

test('WebGL shader composites on white from interpolated signed distances, without per-head colour gating',()=>{
 const shader=between("const fragment=compileShader(gl,gl.FRAGMENT_SHADER,","const program=gl.createProgram()");
 assert.match(shader,/coverage=smoothstep\(-uFeather,uFeather,-mix\(signedDistance\(uDistance1,vUv1\),signedDistance\(uDistance2,vUv2\),uShapeMix\)\)/);
 assert.match(shader,/vec4\(mix\(vec3\(1\.0\),toSrgb\(linearColor\),coverage\),1\.0\)/);
 assert.doesNotMatch(shader,/headWeight|uColorRamp/);
});

// FIX_HEAD_RING_SECTORS with stubbed geometry: a fold touching one sector relaxes that
// sector toward the generic ring and its neighbours by at most one step; the rest stay detected.
function sectorSetup(foldAt){
 const source=between('const HEAD_RING_STEPS=','// Coarse raster of a source-space triangle');
 const count=8,offset=3,face=[{x:0,y:0},{x:1,y:0},{x:0,y:1}];
 const extendToFullFrame=(points,head)=>{
  const triangles=[];for(let i=0;i<count;i++)triangles.push([0,offset+i,offset+(i+1)%count],[offset+i,offset+count+i,offset+(i+1)%count]);
  return{points:points.concat(head,head.map(p=>({x:p.x*2,y:p.y*2}))),triangles,head};
 };
 const calls=[];
 const assess=(first,_second,triangles,targetAt,options)=>{
  const head=first.slice(offset,offset+count),failed=[];calls.push(head.map(p=>p.amount));
  triangles.forEach((ids,index)=>{const sectors=ids.filter(id=>id>=offset).map(id=>(id-offset)%count);if(foldAt(index,ids,sectors,head))failed.push({index,flipped:true,weight:.01})});
  assert.equal(options.details,true);return{valid:true,flipArea:failed.length?.01:0,collapseArea:0,triangles:triangles.length,samples:33,failed};
 };
 const select=new Function('state','extendToFullFrame','assessMorphTopology','assessSampledMorphPath','bilinearMaskValue','SIZE',source+';return sectorHeadSelection')(
  {portraitMattes:[]},extendToFullFrame,()=>({p99Stretch:2}),assess,()=>0,768);
 const ring=k=>Array.from({length:count},(_,i)=>({x:k+i,y:k,amount:k}));
 const mixRing=(fallback,detected,amount)=>fallback.map((p,i)=>({x:p.x+(detected[i].x-p.x)*amount[i],y:p.y,amount:amount[i]}));
 const geometry={raw1:face,raw2:face,sampleFace:()=>face,interpolateContext:a=>a};
 return{select:()=>select(geometry,ring(0),ring(0),ring(1),ring(1),mixRing,'v1'),calls};
}

test('head ring sectors: only the folding sector is relaxed, neighbours within one step',()=>{
 // Sector 3 folds while its detected amount is above one half.
 const d=sectorSetup((index,ids,sectors,head)=>index===6&&head[3].amount>.5);
 const selection=d.select();
 assert.ok(selection,'a selection is found');assert.equal(selection.sectors,true);assert.equal(selection.version,'v1');
 assert.deepEqual(selection.amount,[1,1,.75,.5,.5,.75,1,1]);
});

test('head ring sectors: nothing to relax keeps the detected ring; an unfixable fold falls back',()=>{
 const clean=sectorSetup(()=>false).select();
 assert.deepEqual(clean.amount,new Array(8).fill(1));
 // A fold inside the face band that no ring amount removes: the caller falls back to the global loop.
 assert.equal(sectorSetup(index=>index===0).select(),null);
});

// FIX_SURFACE3D_HYBRID_HEAD: opt-in only, frontal only, exact prepared portraits at the endpoints.
test('the 3D hybrid head is off by default, frontal only, and returns the prepared portraits at its endpoints',()=>{
 const adapters=between('function surface3DModel(','function manualGeometryIsSafe(');
 const calls=[],geometry={points:[{x:.2,y:.3,z:0}]},image={name:'3D'};
 const state={photos:[{name:'A'},{name:'B'}],marks:[[],[]],pair:{},photoVersion:1,morphTopologyVersion:1,faceOval:[0],meshTriangles:[],surfaceMaterial:'texture',surfaceYaw:0,surfacePitch:0,
  surface3DCache:{key:'1|1',model:{sample:()=>geometry}},fullMorphCache:{visibility:null}};
 const ctx={setTransform(){},fillRect(){},drawImage(){calls.push('draw3D')}},canvas={width:64,height:64,getContext:()=>ctx};
 const deps={state,SIZE:768,canMeshMorph:()=>true,fullMorphGeometry:()=>({}),assessSampledMorphPath:()=>({valid:true,flipArea:0,collapseArea:0}),createFaceSurface3D:()=>null,
  openingMixMap:()=>null,createSurface3DRenderer:()=>({render:()=>image,dispose(){}}),clamp,getBuffer:name=>({name,getContext:()=>({})}),
  renderFullMorph:()=>{calls.push('full2d');return{fallback:true}},renderPortraitEndpoint:(_canvas,index)=>{calls.push('endpoint'+index);return{fallback:false,renderer:'canvas'}}};
 const api=new Function(...Object.keys(deps),adapters+';return{renderSurface3DMorph,surface3DModel}')(...Object.values(deps));
 const model=api.surface3DModel;
 const render=(a,options)=>{calls.length=0;state.surface3DCache={key:state.photoVersion+'|'+state.morphTopologyVersion,model:{sample:()=>geometry},quality:{valid:true}};return api.renderSurface3DMorph(canvas,{a},null,options)};
 render(.5,{material:'texture',yaw:0,pitch:0});assert.ok(!calls.includes('full2d'),'default: plain Surface 3D');
 render(.5,{material:'texture',yaw:.2,pitch:0,hybridHead:true});assert.ok(!calls.includes('full2d'),'rotated views stay plain 3D');
 for(const [a,index] of [[0,0],[1,1]]){const result=render(a,{material:'texture',yaw:0,pitch:0,hybridHead:true});assert.deepEqual(calls,['endpoint'+index]);assert.equal(result.hybrid,true)}
 const result=render(.5,{material:'texture',yaw:0,pitch:0,hybridHead:true});assert.ok(calls.includes('full2d'));assert.equal(result.hybrid,undefined,'no 2D head: falls back to the plain 3D render');assert.ok(calls.includes('draw3D'));
 assert.equal(typeof model,'function');
});

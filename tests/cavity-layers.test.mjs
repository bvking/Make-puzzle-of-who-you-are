import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {MOUTH_UPPER,MOUTH_LOWER,EYE_UPPER,EYE_LOWER,createFullFaceMorph} from '../Taquin deux visages interpolés/full-face-morph.mjs';
import {openingTextureMix} from '../Taquin deux visages interpolés/opening-visibility.mjs';
import {createCavityLayers,renderCavityLayer,cavityHandledVisibility,eyeOpenness,mouthInteriorGate,dentitionWeight,
 EYE_BLINK,MOUTH_DARK_PX,MOUTH_OPEN_PX,FIX_MOUTH_APERTURE,FIX_RIGID_TEETH,FIX_INCISOR_SWITCH,FIX_EYE_LIDS} from '../Taquin deux visages interpolés/cavity-layers.mjs';

// Public portraits only (qa/internet-five); images below are synthetic patterns.
const fixture=JSON.parse(readFileSync(new URL('../Taquin deux visages interpolés/qa/internet-five/detected-landmarks.json',import.meta.url),'utf8'));
const topology=JSON.parse(readFileSync(new URL('../Taquin deux visages interpolés/qa/internet-five/mediapipe-topology.json',import.meta.url),'utf8'));
const face=id=>fixture.portraits.find(p=>p.id===id).landmarks.map(p=>({x:p.x*768,y:p.y*768}));
// eyeBlink scores detected for the public closed-eyes portrait (subject's left 0.66, right 0.51).
const closedBlink=[{name:'eyeBlinkLeft',score:.66},{name:'eyeBlinkRight',score:.51}],openBlink=[{name:'eyeBlinkLeft',score:.16},{name:'eyeBlinkRight',score:.15}];
function pair(a,b,blendshapes=null){
 const first=face(a),second=face(b),morph=createFullFaceMorph(first,second,topology.triangles,topology.faceOval);
 return {first,second,morph,layers:createCavityLayers(first,second,{blendshapes}),at(t){return this.layers.sample(t,this.morph.sample(t).target)}};
}
const mouthOf=sample=>sample.regions.find(r=>r.kind==='mouth');
const openShare=(region,i)=>region.layers[i].weight*region.layers[i].gate;
function noise(seed){
 const data=new Uint8ClampedArray(768*768*4);let s=seed;
 for(let i=0;i<data.length;i+=4){for(let c=0;c<3;c++){s=(s*1103515245+12345)>>>0;data[i+c]=s>>>24}data[i+3]=255}
 return {width:768,height:768,data};
}

// Each behaviour is tested only when its switch is on, so sub-patches stay consistent.
test('a closed mouth never lends an interior and the open interior waits for a real aperture (no .025 floor)',{skip:!FIX_MOUTH_APERTURE},()=>{
 const d=pair('closed-mouth','open-laugh');
 for(const t of [.01,.05,.1]){
  const mouth=mouthOf(d.at(t));
  assert.ok(mouth.height<MOUTH_DARK_PX*1.1,`aperture ${mouth.height} px at ${t}`);
  assert.ok(openShare(mouth,1)<.01,'neutral dark cavity while the lips are only slightly apart');
  assert.equal(openShare(mouth,0),0,'the closed source has no interior to show');
 }
 // The old reliability floor selected the open texture at 68 % after 5 % of the path.
 assert.ok(openingTextureMix(.05,.0032,.2979)>.6);
 for(const t of [.25,.5,.75]){const mouth=mouthOf(d.at(t));assert.ok(mouth.height>MOUTH_OPEN_PX);assert.ok(openShare(mouth,1)>.99)}
 // Closing towards a closed mouth: the open source's teeth disappear before the lips meet.
 const closing=pair('open-laugh','brow-frown');
 for(const t of [.9,.95])assert.equal(openShare(mouthOf(closing.at(t)),0),0);
 assert.equal(mouthInteriorGate(3,60),0);assert.equal(mouthInteriorGate(20,60),1);
 assert.equal(mouthInteriorGate(8,8),1,'a slightly open source is never darkened inside its own aperture');
});

test('teeth rows keep an isotropic scale instead of being squeezed by the opening',{skip:!FIX_RIGID_TEETH},()=>{
 const d=pair('closed-mouth','open-laugh'),[w0,w1]=[d.first,d.second].map(p=>Math.hypot(p[308].x-p[78].x,p[308].y-p[78].y));
 // Synthetic B: a white 12 px band hangs below its upper inner lip (mouth centre).
 const A={width:768,height:768,data:new Uint8ClampedArray(768*768*4).fill(90)},B={width:768,height:768,data:new Uint8ClampedArray(768*768*4).fill(30)};
 for(let i=3;i<A.data.length;i+=4){A.data[i]=255;B.data[i]=255}
 const top=d.second[13],band=12;
 for(let y=Math.round(top.y);y<Math.round(top.y)+band;y++)for(let x=Math.round(top.x)-40;x<Math.round(top.x)+40;x++){const o=(y*768+x)*4;B.data[o]=B.data[o+1]=B.data[o+2]=255}
 for(const t of [.25,.5]){
  const sample=d.at(t),mouth=mouthOf(sample),target=d.morph.sample(t).target,width=Math.hypot(target[308].x-target[78].x,target[308].y-target[78].y);
  assert.ok(Math.abs(mouth.layers[1].scale-width/w1)<1e-9,'scale is the mouth-width ratio');
  const [patch]=renderCavityLayer(sample,[A,B],768,{}),x=Math.round(target[13].x)-patch.x;
  // Layer colour (straight alpha), including the feathered rows under the lip.
  let white=0;for(let y=0;y<patch.height;y++){const o=(y*patch.width+x)*4;if(patch.data[o+3]>0&&patch.data[o]>200)white++}
  const iso=band*mouth.layers[1].scale,stretched=band*mouth.height/(d.layers.analysis.mouth[1].height);
  assert.ok(Math.abs(white-iso)<=2,`white run ${white} px, isotropic ${iso.toFixed(1)}, strip ${stretched.toFixed(1)}`);
 }
 assert.ok(w0>0);
});

test('every layer reproduces its own photograph exactly at both endpoints',{skip:!FIX_RIGID_TEETH&&!FIX_EYE_LIDS},()=>{
 const images=[noise(7),noise(11)];
 for(const [a,b,blend] of [...FIX_RIGID_TEETH?[['closed-mouth','open-laugh',null],['teeth-smile','open-laugh',null]]:[],...FIX_EYE_LIDS?[['brow-frown','closed-eyes',[openBlink,closedBlink]]]:[]]){
  const d=pair(a,b,blend);
  for(const [t,source] of [[1e-7,0],[1-1e-7,1]]){
   const patches=renderCavityLayer(d.at(t),images,768,{});let checked=0;
   for(const p of patches)for(let y=0;y<p.height;y++)for(let x=0;x<p.width;x++){
    const i=(y*p.width+x)*4;if(p.data[i+3]<255)continue;const o=((p.y+y)*768+p.x+x)*4;
    for(let c=0;c<3;c++)assert.ok(Math.abs(p.data[i+c]-images[source].data[o+c])<=1,`${a}→${b} ${t} ${p.id}`);checked++;
   }
   assert.ok(checked>0||t>.5&&b==='open-laugh'||t<.5&&a==='closed-mouth');
  }
 }
});

test('eye openness uses eyeBlink with the contour, so a closed lid is not read as half open',{skip:!FIX_EYE_LIDS},()=>{
 assert.deepEqual(EYE_BLINK,['eyeBlinkRight','eyeBlinkLeft']);
 // Public closed-eyes contours stay open (0.071 / 0.037) although the eyes are shut.
 assert.ok(eyeOpenness(.0708)>.5,'contour alone: half open');
 assert.equal(eyeOpenness(.0708,.506),0);assert.equal(eyeOpenness(.0374,.66),0);
 assert.equal(eyeOpenness(.17,.15),1);assert.ok(eyeOpenness(.126,.29)>.9,'a laughing squint stays open');
 const d=pair('closed-mouth','closed-eyes',[openBlink,closedBlink]);
 assert.deepEqual(d.layers.analysis.eyes.map(e=>e.map(x=>x.openness)),[[1,0],[1,0]]);
 for(const [t,open] of [[.25,.75],[.5,.5],[.9,.1]]){
  const eyes=d.at(t).regions.filter(r=>r.kind==='eye');assert.equal(eyes.length,2);
  for(const eye of eyes){
   assert.ok(Math.abs(eye.openFraction-open)<1e-12,'the lid covers 1-O(t) of the current eye');
   assert.equal(eye.layers[1].ball,0,'only the open eye has an eyeball to show');
   assert.equal(eye.mix,t,'the replaced cavity keeps the plain blend underneath');
  }
 }
 // Two open eyes keep the existing iris-fan path: no eye layer.
 assert.equal(pair('closed-mouth','open-laugh').at(.5).regions.filter(r=>r.kind==='eye').length,0);
});

test('the iris stays round: one rigid similarity per source eye, anchored at the observed iris',{skip:!FIX_EYE_LIDS},()=>{
 const d=pair('brow-frown','closed-eyes',[openBlink,closedBlink]),eye=d.at(.5).regions.find(r=>r.id==='eye-left'),m=eye.layers[0].inverse;
 assert.ok(Math.abs(m[0]-m[4])<1e-12&&Math.abs(m[1]+m[3])<1e-12,'similarity (no shear, no anisotropic squash)');
 // The open eye's iris centre maps to a point inside the current eye, between the corners.
 const det=m[0]*m[4]-m[1]*m[3],ix=d.first[468].x-m[2],iy=d.first[468].y-m[5];
 const target={x:(m[4]*ix-m[1]*iy)/det,y:(-m[3]*ix+m[0]*iy)/det},c=eye.frame,u=((target.x-c.o.x)*c.x.x+(target.y-c.o.y)*c.x.y)/c.width;
 assert.ok(u>.2&&u<.8,`iris anchor u=${u}`);
});

test('two open mouths switch dentitions over a short window, symmetrically',{skip:!FIX_INCISOR_SWITCH||!FIX_MOUTH_APERTURE},()=>{
 let previous=0;
 for(let i=0;i<=1000;i++){
  const t=i/1000,w=dentitionWeight(t,1,1);assert.ok(w>=previous-1e-12&&w>=0&&w<=1);previous=w;
  assert.ok(Math.abs(w-(1-dentitionWeight(1-t,1,1)))<1e-12);
  if(t<=.4)assert.ok(w<.002);if(t>=.6)assert.ok(w>.998);
 }
 assert.equal(dentitionWeight(0,1,1),0);assert.equal(dentitionWeight(1,1,1),1);
 assert.equal(dentitionWeight(.01,0,1),1,'a closed mouth has no dentition to keep');
 const forward=pair('teeth-smile','open-laugh'),reverse=pair('open-laugh','teeth-smile');
 for(const t of [.2,.45,.5,.7]){
  const f=mouthOf(forward.at(t)),r=mouthOf(reverse.at(1-t));
  assert.ok(Math.abs(openShare(f,1)-openShare(r,0))<1e-9&&Math.abs(openShare(f,0)-openShare(r,1))<1e-9);
 }
});

test('only replaced regions leave the reliability-weighted map, and malformed input fails closed',()=>{
 const visibility={t:.3,regions:[{id:'mouth',textureMix:.95},{id:'eye-left',textureMix:.4},{id:'eye-right',textureMix:.2}]};
 const layer={regions:[{id:'mouth',mix:.3},{id:'eye-left',mix:null}]};
 assert.deepEqual(cavityHandledVisibility(visibility,layer).regions.map(r=>r.textureMix),[.3,.4,.2]);
 assert.equal(cavityHandledVisibility(visibility,null),visibility);
 assert.equal(createCavityLayers(null,face('closed-mouth')),null);
 assert.equal(createCavityLayers(face('closed-mouth').slice(0,400),face('open-laugh')),null);
 const broken=face('open-laugh');broken[13]={x:NaN,y:1};assert.equal(createCavityLayers(face('closed-mouth'),broken),null);
 const d=pair('closed-mouth','open-laugh');assert.equal(d.layers.sample(NaN,d.second),null);assert.equal(d.layers.sample(.5,[]),null);
 assert.deepEqual(renderCavityLayer(d.at(.5),[],512),[]);
 // Two closed mouths: nothing to reveal, the ordinary blend is kept.
 assert.equal(mouthOf(pair('closed-mouth','brow-frown').at(.5)),undefined);
 assert.ok(MOUTH_UPPER.length===MOUTH_LOWER.length&&EYE_UPPER.length===EYE_LOWER.length);
});

test('the full morph paints observed cavity layers after the face, with the same sources, never at endpoints',()=>{
 const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
 const between=(start,end)=>page.slice(page.indexOf(start),page.indexOf(end,page.indexOf(start)));
 const cavityGeometry=new Function('cavityHandledVisibility',between('function cavityGeometry(','// Pixel copies')+';return cavityGeometry')(cavityHandledVisibility);
 const cache={visibility:{sample:t=>({t,regions:[{id:'mouth',textureMix:.97},{id:'eye-left',textureMix:.4}]})},cavities:{sample:t=>({t,regions:[{id:'mouth',mix:t}]})}};
 const g=cavityGeometry(cache,.3,[]);
 assert.deepEqual(g.openingVisibility.regions.map(r=>r.textureMix),[.3,.4]);assert.equal(g.cavityLayer.regions[0].id,'mouth');
 assert.equal(cavityGeometry({visibility:cache.visibility},.3,[]).cavityLayer,null);
 const calls=[],photos=[{name:'A'},{name:'B'}],layer={regions:[{id:'mouth'}]},ctx={setTransform(){},clearRect(){},fillRect(){},drawImage(image){calls.push(image.name)}};
 const canvas={width:256,height:256,getContext:()=>ctx};
 const render=new Function('state','renderPortraitEndpoint','fullMorphGeometry','renderWebGLFace','renderCanvasMorph','drawCavityLayer',
  between('function renderFullMorph(','// This is an open estimated 3D surface')+';return renderFullMorph')(
  {photos},(c,i)=>{calls.push('endpoint'+i);return{fallback:false}},()=>({cavityLayer:layer}),()=>({name:'face'}),()=>({fallback:false}),
  (c,l,size,sources)=>{calls.push('cavity');assert.equal(l,layer);assert.equal(size,256);assert.equal(sources,photos)});
 render(canvas,{a:.5});assert.deepEqual(calls,['face','cavity']);
 calls.length=0;render(canvas,{a:0});render(canvas,{a:1});assert.deepEqual(calls,['endpoint0','endpoint1']);
});

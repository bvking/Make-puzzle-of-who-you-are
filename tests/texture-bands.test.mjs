import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {FIX_TWO_BAND_BLEND,FIX_DETAIL_KNEE,DETAIL_KNEE,BAND_SIGMA_IOD,LOW_BAND_SIZE,STRUCTURE_WINDOW,STRUCTURE_LANDMARKS,IDENTITY_BLEND_GLSL,
 srgbToOklab,oklabToSrgb,smoothWindow,blendIdentityColor,blendIdentityPixels,interOcularDistance,polygonMask,
 gaussianBoxRadius,lowBandPixels,vertexDetailMask,rasterizeVertexValues} from '../Taquin deux visages interpolés/texture-bands.mjs';

// Public data only: the five attributed internet portraits' detected landmarks
// and the MediaPipe topology published with them. No image is decoded here.
const base=new URL('../Taquin deux visages interpolés/qa/internet-five/',import.meta.url);
const readJson=name=>JSON.parse(readFileSync(new URL(name,base),'utf8'));
const fixture=readJson('detected-landmarks.json'),topology=readJson('mediapipe-topology.json');
const close=(actual,expected,tolerance,label='')=>assert.ok(Math.abs(actual-expected)<=tolerance,`${label} ${actual} != ${expected} (±${tolerance})`);
function random(seed=1){let s=seed>>>0;return()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}}
const lab=rgb=>srgbToOklab(...rgb);
const rgbOf=([L,a,b])=>oklabToSrgb(L,a,b);

test('OKLab conversion: reference white and black, and a round trip far below one 8-bit level',()=>{
 const white=srgbToOklab(1,1,1),black=srgbToOklab(0,0,0);
 close(white[0],1,1e-6,'white L');close(white[1],0,1e-6,'white a');close(white[2],0,1e-6,'white b');
 assert.deepEqual(black.map(v=>Math.abs(v)<1e-12?0:v),[0,0,0]);
 // The published 10-digit matrices are inverse to ~1e-7; endpoints never rely on it (exact guard).
 const next=random(7);
 for(let i=0;i<500;i++){const c=[next(),next(),next()],back=oklabToSrgb(...srgbToOklab(...c));for(let k=0;k<3;k++)close(back[k],c[k],2e-6,'round trip')}
});

test('identity blend returns each source exactly at both endpoints, whatever the bands, masks and cavity',()=>{
 const next=random(11);
 for(let i=0;i<300;i++){
  const a=[next(),next(),next()],b=[next(),next(),next()],fa=[next(),next(),next()],fb=[next(),next(),next()];
  for(const options of [{},{bands:false},{gain:1},{gain:1,structure:1},{gain:next(),structure:next(),cavity:next()},{gain:1,knee:0}]){
   assert.deepEqual(blendIdentityColor(a,b,fa,fb,0,options),a);
   assert.deepEqual(blendIdentityColor(a,b,fa,fb,1,options),b);
  }
 }
});

test('perceptual pacing (C7): OKLab lightness moves linearly with the identity weight, unlike linear light',()=>{
 const hair=[18/255,18/255,18/255],white=[1,1,1],L0=lab(hair)[0],L1=lab(white)[0];
 for(const w of [.01,.02,.05,.1,.25,.5,.75,.9]){
  const mixed=blendIdentityColor(hair,white,null,null,w,{bands:false});
  close(lab(mixed)[0],L0+(L1-L0)*w,1e-6,`L at ${w}`);
 }
 // Linear light at 5 % already puts black hair 24 % of the way to white (5× ahead of t).
 const linear=c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4,srgb=c=>c<=.0031308?c*12.92:1.055*c**(1/2.4)-.055;
 const legacy=srgb(linear(18/255)*.95+.05);
 assert.ok((lab([legacy,legacy,legacy])[0]-L0)/(L1-L0)>.2,'the old blend is far ahead of t at 5 %');
});

test('two bands: with the gain off (inner cavity) the low bands cancel and the plain OKLab blend remains',()=>{
 const next=random(23);
 for(let i=0;i<200;i++){
  const a=[next(),next(),next()],b=[next(),next(),next()],fa=[next(),next(),next()],fb=[next(),next(),next()],w=next();
  const plain=blendIdentityColor(a,b,null,null,w,{bands:false}),cavity=blendIdentityColor(a,b,fa,fb,w,{gain:1,structure:1,cavity:1});
  for(let k=0;k<3;k++)close(cavity[k],plain[k],1e-9,'cavity');
 }
});

// Uncorrelated detail fields around one skin tone, in OKLab, inside the sRGB gamut.
function detailStd(amplitude,w,options){
 const next=random(97),skin=[.62,.035,.045],n=4000;let sum=0,sum2=0,sumIn=0,sum2In=0;
 for(let i=0;i<n;i++){
  const dA=(next()-.5)*2*amplitude,dB=(next()-.5)*2*amplitude;
  const a=rgbOf([skin[0]+dA,skin[1],skin[2]]),b=rgbOf([skin[0]+dB,skin[1],skin[2]]),low=rgbOf(skin);
  const out=lab(blendIdentityColor(a,b,low,low,w,options))[0]-skin[0];
  sum+=out;sum2+=out*out;sumIn+=dA;sum2In+=dA*dA;
 }
 return Math.sqrt(sum2/n-(sum/n)**2)/Math.sqrt(sum2In/n-(sumIn/n)**2);
}
test('variance preservation (C2) restores uncorrelated skin detail at 50 %; the knee spares strong unmatched details',()=>{
 close(detailStd(.015,.5,{bands:true,gain:0,knee:0}),Math.SQRT1_2,.03,'plain blend halves the detail variance');
 close(detailStd(.015,.5,{bands:true,gain:1,knee:0}),1,.03,'variance preserved');
 close(detailStd(.015,.25,{bands:true,gain:1,knee:0}),1,.03,'variance preserved at 25 %');
 const knee=1/(DETAIL_KNEE*DETAIL_KNEE);assert.equal(DETAIL_KNEE,.06);
 assert.ok(detailStd(.015,.5,{bands:true,gain:1,knee})>.93,'fine skin grain keeps most of the gain');
 const strong=detailStd(.25,.5,{bands:true,gain:1,knee});
 assert.ok(strong<.8&&strong>Math.SQRT1_2-.02,`a fringe or frame stays near its plain 50 % contrast (${strong.toFixed(3)})`);
 assert.ok(detailStd(.25,.5,{bands:true,gain:1,knee:0})>.97,'without the knee a strong ghost would be fully amplified');
});

test('steeper schedule (C2 b): structured details belong to A before 35 %, to B after 65 %, while the low band follows w',()=>{
 const fa=rgbOf([.6,.03,.04]),fb=rgbOf([.7,.02,.05]),a=rgbOf([.45,.03,.04]),b=rgbOf([.85,.02,.05]);
 const LA=lab(a),LB=lab(b),FA=lab(fa),FB=lab(fb);
 for(const w of [.1,.2,.35,.5,.65,.8,.9]){
  const s=smoothWindow(w),out=lab(blendIdentityColor(a,b,fa,fb,w,{bands:true,gain:1,structure:1,schedule:true}));
  for(let k=0;k<3;k++)close(out[k],FA[k]*(1-w)+FB[k]*w+(LA[k]-FA[k])*(1-s)+(LB[k]-FB[k])*s,1e-6,`channel ${k} at ${w}`);
 }
 assert.equal(smoothWindow(STRUCTURE_WINDOW[0]),0);assert.equal(smoothWindow(STRUCTURE_WINDOW[1]),1);close(smoothWindow(.5),.5,1e-12);
});

test('the blend is symmetric: B→A at 1 − t equals A→B at t',()=>{
 const next=random(41);
 for(let i=0;i<300;i++){
  const a=[next(),next(),next()],b=[next(),next(),next()],fa=[next(),next(),next()],fb=[next(),next(),next()],w=next();
  const options={gain:next(),structure:next(),cavity:next()};
  const forward=blendIdentityColor(a,b,fa,fb,w,options),backward=blendIdentityColor(b,a,fb,fa,1-w,options);
  for(let k=0;k<3;k++)close(forward[k],backward[k],1e-9,'symmetry');
 }
});

test('masked low band: flat skin stays flat, outside colours cannot bleed in, and outside pixels are returned unchanged',()=>{
 const size=64,square=[{x:16,y:16},{x:48,y:16},{x:48,y:48},{x:16,y:48}],mask=polygonMask(square,size,size),rgba=new Uint8ClampedArray(size*size*4);
 for(let p=0;p<size*size;p++){const inside=mask[p]>0;rgba.set(inside?[201,150,120,255]:[10,10,10,255],p*4)}
 const low=lowBandPixels(rgba,size,size,{mask,sigma:6});
 for(let p=0;p<size*size;p++)for(let k=0;k<3;k++){
  if(mask[p]>0)close(low[p*4+k],rgba[p*4+k],1,'inside');else assert.equal(low[p*4+k],rgba[p*4+k],'outside');
 }
 for(const sigma of [2,4.5,9,15]){const r=gaussianBoxRadius(sigma);close(Math.sqrt(r*(r+1)),sigma,.75,'three box passes')}
});

test('public portraits: eye distance, sigma and face-oval mask in the 256 px low-band frame are in range',()=>{
 assert.equal(LOW_BAND_SIZE,256);assert.equal(topology.faceOval.length,36);
 for(const portrait of fixture.portraits){
  const points=portrait.landmarks.map(p=>({x:p.x*LOW_BAND_SIZE,y:p.y*LOW_BAND_SIZE})),iod=interOcularDistance(points),sigma=BAND_SIGMA_IOD*iod;
  assert.ok(iod>30&&iod<90,`${portrait.id} eye distance ${iod}`);assert.ok(sigma>2.5&&sigma<8,`${portrait.id} sigma ${sigma}`);
  const mask=polygonMask(topology.faceOval.map(id=>points[id]),LOW_BAND_SIZE,LOW_BAND_SIZE),area=mask.reduce((s,v)=>s+v,0)/mask.length;
  assert.ok(area>.1&&area<.5,`${portrait.id} oval covers ${area}`);
  for(const id of [1,4,33,263,61,291,105,334])assert.equal(mask[Math.floor(points[id].y)*LOW_BAND_SIZE+Math.floor(points[id].x)],1,`${portrait.id} landmark ${id} inside the oval`);
 }
});

test('per-vertex masks: no gain on the face contour or extra vertices, structure only on brows, lid margins and lips',()=>{
 const count=478,mask=vertexDetailMask(count+12,count,topology.faceOval),oval=new Set(topology.faceOval),structure=new Set(STRUCTURE_LANDMARKS);
 assert.equal(mask.length,(count+12)*2);
 for(let i=0;i<count+12;i++){
  if(i>=count){assert.deepEqual([mask[i*2],mask[i*2+1]],[0,0]);continue}
  assert.equal(mask[i*2],oval.has(i)?0:1);assert.equal(mask[i*2+1],structure.has(i)?1:0);
 }
 for(const id of STRUCTURE_LANDMARKS){assert.ok(!oval.has(id)&&id<468,`structure landmark ${id} is interior and not an iris point`)}
 const used=new Set(topology.triangles.flat());for(const id of STRUCTURE_LANDMARKS)assert.ok(used.has(id),`structure landmark ${id} belongs to the mesh`);
});

test('software interpolation of vertex masks matches barycentric varyings (Canvas fallback = GPU)',()=>{
 const points=[{x:2,y:2},{x:30,y:2},{x:2,y:30}],values=new Float32Array([1,0,0,1,.5,.5]);
 const out=rasterizeVertexValues([[0,1,2]],points,values,2,32,32);
 const at=(x,y,c)=>out[(y*32+x)*2+c];
 // Pixel centre (10.5,10.5): barycentric (0.6964, 0.3036, 0) along the two legs of the triangle.
 const b1=(10.5-2)/28,b2=(10.5-2)/28,b0=1-b1-b2;
 close(at(10,10,0),b0*1+b1*0+b2*.5,1e-6);close(at(10,10,1),b0*0+b1*1+b2*.5,1e-6);
 assert.equal(at(31,31,0),0,'outside the triangle stays empty');
});

test('pixel pipeline (Canvas) keeps both endpoints exact with bands, masks and partial alpha',()=>{
 const next=random(5),n=64,first=new Uint8ClampedArray(n*4),second=new Uint8ClampedArray(n*4),lowA=new Uint8ClampedArray(n*4),lowB=new Uint8ClampedArray(n*4);
 for(let i=0;i<n*4;i++){first[i]=next()*256;second[i]=next()*256;lowA[i]=next()*256;lowB[i]=next()*256}
 const detail=new Float32Array(n*2).map(()=>next()),cavity=new Float32Array(n).map(()=>next()>.7?1:0),bands={lowA,lowB,detail,cavity};
 assert.deepEqual([...blendIdentityPixels(first,second,0,new Uint8ClampedArray(n*4),null,bands)],[...first].map((v,i)=>i%4===3||first[i-(i%4)+3]>0?v:0));
 const at1=blendIdentityPixels(first,second,1,new Uint8ClampedArray(n*4),null,bands);
 for(let p=0;p<n;p++){assert.equal(at1[p*4+3],second[p*4+3]);if(second[p*4+3]>0)for(let k=0;k<3;k++)assert.equal(at1[p*4+k],second[p*4+k])}
});

test('the table-based Canvas pixel blend matches the per-pixel reference within one 8-bit level',()=>{
 const next=random(19),n=4096,first=new Uint8ClampedArray(n*4),second=new Uint8ClampedArray(n*4),lowA=new Uint8ClampedArray(n*4),lowB=new Uint8ClampedArray(n*4);
 for(let i=0;i<n*4;i++){first[i]=i%4===3?255:next()*256;second[i]=i%4===3?255:next()*256;lowA[i]=next()*256;lowB[i]=next()*256}
 const detail=new Float32Array(n*2).map(()=>next()),cavity=new Float32Array(n).map(()=>next()>.8?next():0),weights=new Float32Array(n).map(()=>next());
 for(const bands of [null,{lowA,lowB,detail,cavity}]){
  const fast=blendIdentityPixels(first,second,.5,new Uint8ClampedArray(n*4),weights,bands);let worst=0;
  for(let p=0;p<n;p++){
   const c=k=>[k[p*4]/255,k[p*4+1]/255,k[p*4+2]/255],w=weights[p];
   const ref=blendIdentityColor(c(first),c(second),bands?c(lowA):null,bands?c(lowB):null,w,{bands:!!bands&&FIX_TWO_BAND_BLEND,gain:detail[p*2],structure:detail[p*2+1],cavity:cavity[p]});
   for(let k=0;k<3;k++)worst=Math.max(worst,Math.abs(fast[p*4+k]-Math.round(ref[k]*255)));
  }
  assert.ok(worst<=1,`table blend differs by ${worst} levels`);
 }
});

test('the GLSL shared by both WebGL renderers embeds the same constants and endpoint guard as the JS reference',()=>{
 assert.match(IDENTITY_BLEND_GLSL,/if\(w<=0\.0\)return a;if\(w>=1\.0\)return b;/);
 assert.ok(IDENTITY_BLEND_GLSL.includes(`(w-${STRUCTURE_WINDOW[0].toFixed(4)})/${(STRUCTURE_WINDOW[1]-STRUCTURE_WINDOW[0]).toFixed(4)}`));
 assert.ok(IDENTITY_BLEND_GLSL.includes(`dot(d,d)*${(FIX_DETAIL_KNEE?1/(DETAIL_KNEE*DETAIL_KNEE):0).toFixed(4)}`),'knee constant (0 when FIX_DETAIL_KNEE is off)');
 assert.match(IDENTITY_BLEND_GLSL,/inversesqrt\(\(1\.0-wd\)\*\(1\.0-wd\)\+wd\*wd\)/);
 assert.doesNotMatch(IDENTITY_BLEND_GLSL,/#version|texture\(|textureLod|dFdx/,'GLSL ES 1.00 only (WebGL 1)');
});

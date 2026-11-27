import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createFullFaceMorph} from '../Taquin deux visages interpolés/full-face-morph.mjs';
import {createFaceSurface3D} from '../Taquin deux visages interpolés/face-surface3d.mjs';

// C8 regression: at 0 % and 100 % the 3D mouth cavity must be rasterized where
// its texture was observed. A small orthographic z-buffer rasterizer replays the
// real sample() buffers at 768 px with an analytic texture, so any position/UV
// offset of the cavity (formerly 5.3 px for teeth-smile, 11.5 px for open-laugh)
// shows up as a PSNR drop in the mouth region. Public landmarks only.
const base=new URL('../Taquin deux visages interpolés/qa/internet-five/',import.meta.url);
const readJson=name=>JSON.parse(readFileSync(new URL(name,base),'utf8'));
const fixture=readJson('detected-landmarks.json'),topology=readJson('mediapipe-topology.json');
const SIZE=768,pixels=points=>points.map(({x,y})=>({x:x*SIZE,y:y*SIZE}));
const OUTER_LIPS=[61,40,37,0,267,270,291,321,314,17,84,91];
// Deterministic texture with 7-23 px structure: a shift of one pixel is visible.
const texture=(x,y)=>.5+.25*Math.sin(2*Math.PI*x/9.7)*Math.cos(2*Math.PI*y/7.3)+.2*Math.sin(2*Math.PI*(x+y)/23);

function mouthPSNR(sample,uv,source){
 const lips=OUTER_LIPS.map(id=>({x:source[id].x*SIZE,y:source[id].y*SIZE})),margin=12;
 const x0=Math.floor(Math.min(...lips.map(p=>p.x))-margin),x1=Math.ceil(Math.max(...lips.map(p=>p.x))+margin);
 const y0=Math.floor(Math.min(...lips.map(p=>p.y))-margin),y1=Math.ceil(Math.max(...lips.map(p=>p.y))+margin);
 const width=x1-x0+1,height=y1-y0+1,depth=new Float64Array(width*height).fill(Infinity),value=new Float64Array(width*height);
 const P=sample.positions,X=i=>(P[i*3]+1)/2*SIZE,Y=i=>(1-P[i*3+1])/2*SIZE,Z=i=>P[i*3+2];
 for(let n=0;n<sample.indices.length;n+=3){
  const [i,j,k]=[sample.indices[n],sample.indices[n+1],sample.indices[n+2]],xs=[X(i),X(j),X(k)],ys=[Y(i),Y(j),Y(k)];
  const den=(ys[1]-ys[2])*(xs[0]-xs[2])+(xs[2]-xs[1])*(ys[0]-ys[2]);if(Math.abs(den)<1e-12)continue;
  const bx0=Math.max(x0,Math.floor(Math.min(...xs))),bx1=Math.min(x1,Math.ceil(Math.max(...xs))),by0=Math.max(y0,Math.floor(Math.min(...ys))),by1=Math.min(y1,Math.ceil(Math.max(...ys)));
  for(let py=by0;py<=by1;py++)for(let px=bx0;px<=bx1;px++){
   const cx=px+.5,cy=py+.5,w0=((ys[1]-ys[2])*(cx-xs[2])+(xs[2]-xs[1])*(cy-ys[2]))/den,w1=((ys[2]-ys[0])*(cx-xs[2])+(xs[0]-xs[2])*(cy-ys[2]))/den,w2=1-w0-w1;
   if(w0<-1e-9||w1<-1e-9||w2<-1e-9)continue;
   const z=w0*Z(i)+w1*Z(j)+w2*Z(k),p=(py-y0)*width+(px-x0);if(z>=depth[p])continue;
   const u=(w0*uv[i*2]+w1*uv[j*2]+w2*uv[k*2])*SIZE,v=(w0*uv[i*2+1]+w1*uv[j*2+1]+w2*uv[k*2+1])*SIZE;
   depth[p]=z;value[p]=texture(u,v);
  }
 }
 let error=0,covered=0;
 for(let py=y0;py<=y1;py++)for(let px=x0;px<=x1;px++){const p=(py-y0)*width+(px-x0);if(!Number.isFinite(depth[p]))continue;covered++;error+=(value[p]-texture(px+.5,py+.5))**2}
 assert.ok(covered>2000,'the mouth region must be rasterized');
 return error>0?10*Math.log10(covered/error):Infinity;
}

const P=fixture.portraits;
for(let ia=0;ia<5;ia++)for(let ib=ia+1;ib<5;ib++){
 const first=P[ia],second=P[ib];
 test(`3D mouth cavity reproduces the observed mouth at 0 and 100 %: ${first.id} / ${second.id}`,()=>{
  const a=first.landmarks,b=second.landmarks,full=createFullFaceMorph(pixels(a),pixels(b),topology.triangles,topology.faceOval);
  const model=createFaceSurface3D(a,b,full.sample(.5).triangles,{faceOval:topology.faceOval,size:SIZE});
  assert.ok(model?.hasCavity);
  for(const [t,source] of [[0,a],[1,b]]){
   const sample=model.sample(t),uv=t===0?sample.uvA:sample.uvB;
   // Every vertex, cavity included, is drawn exactly where its texel was observed.
   for(let k=0;k<model.vertexCount;k++){
    const x=(sample.positions[k*3]+1)/2,y=(1-sample.positions[k*3+1])/2;
    assert.ok(Math.hypot(x-uv[k*2],y-uv[k*2+1])*SIZE<1e-3,`vertex ${k} at t=${t} is ${Math.hypot(x-uv[k*2],y-uv[k*2+1])*SIZE} px from its UV`);
   }
   const psnr=mouthPSNR(sample,uv,source);
   assert.ok(psnr>=50,`mouth PSNR ${psnr.toFixed(1)} dB at t=${t}`);
   // No pop: the cavity leaves the endpoint continuously.
   const near=model.sample(t===0?1e-6:1-1e-6);
   for(let k=model.landmarkCount;k<model.vertexCount;k++)assert.ok(Math.hypot(near.positions[k*3]-sample.positions[k*3],near.positions[k*3+1]-sample.positions[k*3+1])*SIZE/2<1e-2);
  }
 });
}

// Full cross-identity morph geometry. Canonical image pixels in, geometry out.
// All features travel from A to B; no texture, capture or landmark is stored.
import {sourceConfidence,mirrorTwins,sourceBlend,synthesizedShare,vertexStretch,vertexFacing} from './source-visibility.mjs';
import {rigidHeadPose,rotationFromQuaternion,slerpQuaternion} from './head-pose.mjs';

// C5: landmark depth (MediaPipe z, in the same pixels as x/y) travels with the
// 2D target, so the renderer resolves a folded cheek with a depth test instead
// of the triangle index order. Inputs without z keep the former behaviour.
export const FIX_DEPTH_2D=true;
// C5: each photo is weighted per vertex by how well it observed that vertex,
// with the mirrored twin as flagged completion, exactly as on the 3D surface.
export const FIX_SOURCE_VISIBILITY_2D=true;
// C5: texels hidden in both photos (and facing the drawn view) take their
// mirrored twin's texel, reported as synthesized; off = plain t blend there.
export const FIX_MIRROR_COMPLETION_2D=true;
// C10: with depth, each face is frontalised by its rigid 3D pose (weighted
// Procrustes of MediaPipe's canonical face); the frontal shapes are interpolated,
// then the slerped pose is applied and projected orthographically, as on the 3D
// surface. Without depth or a usable fit, the 2D similarity frame remains.
export const FIX_POSE_PATH_2D=true;
const finite=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
const lerp=(a,b,t)=>({x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t});
const area=(a,b,c)=>(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
const clone=points=>points.map(p=>({x:p.x,y:p.y}));

export const MOUTH_UPPER=[78,191,80,81,82,13,312,311,310,415,308];
export const MOUTH_LOWER=[78,95,88,178,87,14,317,402,318,324,308];
export const EYE_UPPER=[[33,246,161,160,159,158,157,173,133],[362,398,384,385,386,387,388,466,263]];
export const EYE_LOWER=[[33,7,163,144,145,153,154,155,133],[362,382,381,380,374,373,390,249,263]];
const OUTER_LIPS=[61,40,37,0,267,270,291,321,314,17,84,91];
const BROWS=[70,63,105,66,107,55,65,52,53,46,300,293,334,296,336,285,295,282,283,276];
const NOSE=[168,6,197,195,5,4,1,2,98,327];
const CHEEKS=[50,101,205,206,207,187,123,280,330,425,426,427,411,352];

// Separate a camera's 2D scale/roll from facial shape before interpolating it.
// Eye corners are used rather than the iris/eyelid centres: a blink or an open
// mouth must not change the frame. This does not estimate 3D camera perspective.
function faceFrame(points){
 const left=lerp(points[33],points[133],.5),right=lerp(points[362],points[263],.5);
 const x=right.x-left.x,y=right.y-left.y,scale=Math.hypot(x,y);
 if(!Number.isFinite(scale)||scale<1e-4)return null;
 return {center:lerp(left,right,.5),scale,angle:Math.atan2(y,x)};
}
function normalizeFace(points,frame){
 const c=Math.cos(frame.angle),s=Math.sin(frame.angle);
 return points.map(p=>{const x=(p.x-frame.center.x)/frame.scale,y=(p.y-frame.center.y)/frame.scale;
  return {x:c*x+s*y,y:-s*x+c*y};
 });
}
function interpolateFrame(a,b,t){
 const difference=b.angle-a.angle,turn=Math.atan2(Math.sin(difference),Math.cos(difference));
 const angle=a.angle+t*turn,scale=Math.exp((1-t)*Math.log(a.scale)+t*Math.log(b.scale));
 return {center:lerp(a.center,b.center,t),scale,c:Math.cos(angle),s:Math.sin(angle)};
}
function placeFace(point,frame){
 return {x:frame.center.x+frame.scale*(frame.c*point.x-frame.s*point.y),
  y:frame.center.y+frame.scale*(frame.s*point.x+frame.c*point.y)};
}
// Rigid pose path (C10). Frames are anchored at the eye centre like the 2D frame;
// rotation/scale come from the canonical Procrustes fit (image axes, z in pixels).
function rigidPosePath(first,second,count){
 const frameOf=points=>{
  const p=points.slice(0,count);if(!p.every(q=>Number.isFinite(q?.z)))return null;
  const pose=rigidHeadPose(p);if(!pose?.usable)return null;
  const center=[33,133,362,263].reduce((s,id)=>({x:s.x+p[id].x/4,y:s.y+p[id].y/4,z:s.z+p[id].z/4}),{x:0,y:0,z:0});
  return {center,scale:pose.scale,q:pose.q,rotation:pose.rotation};
 };
 const A=frameOf(first),B=frameOf(second);if(!A||!B)return null;
 // Frontal coordinates: R^T (p - centre) / scale.
 const frontal=(p,f)=>{const r=f.rotation,x=(p.x-f.center.x)/f.scale,y=(p.y-f.center.y)/f.scale,z=(p.z-f.center.z)/f.scale;
  return {x:r[0]*x+r[3]*y+r[6]*z,y:r[1]*x+r[4]*y+r[7]*z,z:r[2]*x+r[5]*y+r[8]*z}};
 const frameAt=t=>({center:{x:A.center.x+(B.center.x-A.center.x)*t,y:A.center.y+(B.center.y-A.center.y)*t,z:A.center.z+(B.center.z-A.center.z)*t},
  scale:Math.exp((1-t)*Math.log(A.scale)+t*Math.log(B.scale)),rotation:rotationFromQuaternion(slerpQuaternion(A.q,B.q,t))});
 const place=(p,f)=>{const r=f.rotation;return {x:f.center.x+f.scale*(r[0]*p.x+r[1]*p.y+r[2]*p.z),y:f.center.y+f.scale*(r[3]*p.x+r[4]*p.y+r[5]*p.z),z:f.center.z+f.scale*(r[6]*p.x+r[7]*p.y+r[8]*p.z)}};
 return {A,B,frontal,frameAt,place,shapeA:first.slice(0,count).map(p=>frontal(p,A)),shapeB:second.slice(0,count).map(p=>frontal(p,B))};
}

// Pair corresponding upper/lower contour segments. Unlike unconstrained
// Delaunay, these strips cannot connect non-neighbouring parts of an opening.
export function contourStrip(upper,lower){
 if(upper.length!==lower.length||upper.length<2)throw new Error('Contours incompatibles');
 const out=[];
 for(let i=0;i<upper.length-1;i++)for(const ids of [
  [upper[i],lower[i],upper[i+1]],[upper[i+1],lower[i],lower[i+1]]
 ])if(new Set(ids).size===3)out.push(ids);
 return out;
}

// An iris anchor aligns the two pupils only when both visible eye cavities
// support it. A fan is safe only for a simple contour whose kernel contains
// the centre strictly: merely being inside a concave polygon is insufficient.
export function irisFan(points,upper,lower,centerId){
 if(!Array.isArray(points)||!Array.isArray(upper)||!Array.isArray(lower)||upper.length!==lower.length||upper.length<3||
  upper[0]!==lower[0]||upper.at(-1)!==lower.at(-1)||!Number.isInteger(centerId))return null;
 const boundary=[...upper,...lower.slice(1,-1).reverse()];
 if(new Set(boundary).size!==boundary.length||boundary.includes(centerId)||
  ![...boundary,centerId].every(id=>Number.isInteger(id)&&id>=0&&finite(points[id])))return null;
 const origin=points[upper[0]],last=points[upper.at(-1)],width=Math.hypot(last.x-origin.x,last.y-origin.y);
 if(!Number.isFinite(width)||width<=0)return null;
 const normalize=p=>({x:(p.x-origin.x)/width,y:(p.y-origin.y)/width});
 const polygon=boundary.map(id=>normalize(points[id])),center=normalize(points[centerId]),epsilon=1e-9;
 if(![...polygon,center].every(finite))return null;
 const signed=polygon.reduce((sum,p,i)=>{const q=polygon[(i+1)%polygon.length];return sum+p.x*q.y-p.y*q.x},0);
 // Treat a slit as a closed eye even if the detector still estimates an iris.
 if(!Number.isFinite(signed)||Math.abs(signed)<.02)return null;
 const orientation=Math.sign(signed);
 if(polygon.some((p,i)=>area(p,polygon[(i+1)%polygon.length],center)*orientation<=epsilon))return null;
 const onSegment=(a,b,p)=>p.x>=Math.min(a.x,b.x)-epsilon&&p.x<=Math.max(a.x,b.x)+epsilon&&
  p.y>=Math.min(a.y,b.y)-epsilon&&p.y<=Math.max(a.y,b.y)+epsilon;
 const intersects=(a,b,c,d)=>{
  const ac=area(a,b,c),ad=area(a,b,d),ca=area(c,d,a),cb=area(c,d,b);
  return (ac*ad<0&&ca*cb<0)||Math.abs(ac)<=epsilon&&onSegment(a,b,c)||
   Math.abs(ad)<=epsilon&&onSegment(a,b,d)||Math.abs(ca)<=epsilon&&onSegment(c,d,a)||Math.abs(cb)<=epsilon&&onSegment(c,d,b);
 };
 for(let i=0;i<polygon.length;i++)for(let j=i+1;j<polygon.length;j++){
  if(j===i+1||i===0&&j===polygon.length-1)continue;
  if(intersects(polygon[i],polygon[(i+1)%polygon.length],polygon[j],polygon[(j+1)%polygon.length]))return null;
 }
 return boundary.map((id,i)=>[id,centerId,boundary[(i+1)%boundary.length]]);
}

// Similarity Moving Least Squares (Schaefer et al., 2006). Weights are
// normalized and computed in local coordinates for scale/translation stability.
export function similarityMLS(point,source,target){
 if(!finite(point)||!Array.isArray(source)||!Array.isArray(target)||
  source.length!==target.length||source.length<2||!source.every(finite)||!target.every(finite))return null;
 const distances=source.map(p=>Math.hypot(p.x-point.x,p.y-point.y));
 const nearest=Math.min(...distances),hit=distances.indexOf(0);
 if(hit>=0)return {...target[hit]};
 const weights=distances.map(d=>(nearest/d)**2),sum=weights.reduce((a,b)=>a+b,0);
 const px=source.reduce((v,p,i)=>v+(p.x-point.x)*weights[i]/sum,0);
 const py=source.reduce((v,p,i)=>v+(p.y-point.y)*weights[i]/sum,0);
 const anchor=target[0];
 const qx=target.reduce((v,p,i)=>v+(p.x-anchor.x)*weights[i]/sum,0);
 const qy=target.reduce((v,p,i)=>v+(p.y-anchor.y)*weights[i]/sum,0);
 let mu=0,a=0,b=0;
 for(let i=0;i<source.length;i++){
  const x=source[i].x-point.x-px,y=source[i].y-point.y-py;
  const u=target[i].x-anchor.x-qx,v=target[i].y-anchor.y-qy,w=weights[i]/sum;
  mu+=w*(x*x+y*y);a+=w*(x*u+y*v);b+=w*(x*v-y*u);
 }
 if(!Number.isFinite(mu)||mu<=Number.EPSILON*nearest*nearest)return null;
 const result={x:anchor.x+qx+(-a*px+b*py)/mu,y:anchor.y+qy+(-b*px-a*py)/mu};
 return finite(result)?result:null;
}

// Inspect the path actually rendered, including nonlinear pose/MLS motion.
// Each triangle is weighted by the mean of its two endpoint areas, so a tiny
// eyelid triangle cannot outweigh an entire cheek. Sampling cannot certify
// what happens between positions; callers must keep that limitation visible.
export function assessSampledMorphPath(first,second,triangles,targetAt,{steps=32}={}){
 const invalid=()=>({valid:false,flipArea:1,collapseArea:1,triangles:0,samples:0});
 if(!Array.isArray(first)||!Array.isArray(second)||!Array.isArray(triangles)||!triangles.length||
  typeof targetAt!=='function'||!Number.isInteger(steps)||steps<1||steps>4096)return invalid();
 const entries=[];let largestWeight=0;
 for(const ids of triangles){
  if(!Array.isArray(ids)||ids.length!==3||new Set(ids).size!==3||
   !ids.every(id=>Number.isInteger(id)&&id>=0&&finite(first[id])&&finite(second[id])))return invalid();
  const start=area(...ids.map(id=>first[id])),end=area(...ids.map(id=>second[id]));
  if(!Number.isFinite(start)||!Number.isFinite(end))return invalid();
  const maximum=Math.max(Math.abs(start),Math.abs(end)),weight=(Math.abs(start)/2+Math.abs(end)/2);
  // An everywhere-degenerate mesh has no meaningful area weights and fails
  // closed below. Zero-area pieces alongside usable triangles contribute zero.
  if(weight===0)continue;
  const orientation=Math.sign(Math.abs(start)>=Math.abs(end)?start:end);
  entries.push({ids,weight,maximum,orientation,minArea:Math.min(Math.abs(start),Math.abs(end)),
   flipped:start*orientation<0||end*orientation<0});
  largestWeight=Math.max(largestWeight,weight);
 }
 if(!entries.length||!Number.isFinite(largestWeight)||largestWeight<=0)return invalid();
 try{
  for(let step=0;step<=steps;step++){
   const target=targetAt(step/steps);if(!Array.isArray(target))return invalid();
   for(const entry of entries){
    const points=entry.ids.map(id=>target[id]);if(!points.every(finite))return invalid();
    const value=area(...points);if(!Number.isFinite(value))return invalid();
    entry.minArea=Math.min(entry.minArea,Math.abs(value));
    entry.flipped ||= value*entry.orientation<0;
   }
  }
 }catch{return invalid()}
 let total=0,flipped=0,collapsed=0;
 for(const entry of entries){
  const weight=entry.weight/largestWeight;total+=weight;
  if(entry.flipped)flipped+=weight;
  else if(entry.minArea/entry.maximum<.025)collapsed+=weight;
 }
 return {valid:true,flipArea:flipped/total,collapseArea:collapsed/total,triangles:entries.length,samples:steps+1};
}

export function createFullFaceMorph(first,second,skinTriangles,faceOval,{strength=.35,poseNormalization=true,irisAlignment=true}={}){
 if(!Array.isArray(first)||!Array.isArray(second)||first.length<468||second.length<468||
  !Array.isArray(faceOval)||faceOval.length<20||!Array.isArray(skinTriangles)||!skinTriangles.length||
  !Number.isFinite(strength)||strength<0||strength>1||typeof poseNormalization!=='boolean'||typeof irisAlignment!=='boolean')return null;
 const count=Math.min(first.length,second.length,478);
 if(!Array.from({length:count},(_,i)=>finite(first[i])&&finite(second[i])).every(Boolean))return null;
 const a=clone(first.slice(0,count)),b=clone(second.slice(0,count));
 if(!a.every(finite)||!b.every(finite)||!faceOval.every(id=>Number.isInteger(id)&&id>=0&&id<count))return null;
 if([a,b].some(p=>Math.hypot(p[33].x-p[263].x,p[33].y-p[263].y)<1e-4||
  Math.hypot(p[61].x-p[291].x,p[61].y-p[291].y)<1e-4))return null;
 const frameA=poseNormalization?faceFrame(a):null,frameB=poseNormalization?faceFrame(b):null;
 if(poseNormalization&&(!frameA||!frameB))return null;
 const pose=FIX_POSE_PATH_2D&&poseNormalization?rigidPosePath(first,second,count):null;
 const shapeA=pose?clone(pose.shapeA):poseNormalization?normalizeFace(a,frameA):a,shapeB=pose?clone(pose.shapeB):poseNormalization?normalizeFace(b,frameB):b;
 // Places an interpolated (x,y) shape point i at time t; the rigid path also
 // interpolates its frontal depth and returns the projected depth as z.
 const placer=t=>{
  if(pose){const f=pose.frameAt(t);return (p,i)=>pose.place({x:p.x,y:p.y,z:pose.shapeA[i].z+(pose.shapeB[i].z-pose.shapeA[i].z)*t},f)}
  const frame=poseNormalization?interpolateFrame(frameA,frameB,t):null;return p=>frame?placeFace(p,frame):p;
 };
 const middle=shapeA.map((p,i)=>lerp(p,shapeB[i],.5));
 const unregularizedAt=t=>{
  if(t===0)return clone(a);if(t===1)return clone(b);
  const place=placer(t);
  return shapeA.map((p,i)=>{const q=place(lerp(p,shapeB[i],t),i);return {x:q.x,y:q.y}});
 };
 const eyePath=irisAlignment&&count>=478?Array.from({length:33},(_,i)=>unregularizedAt(i/32)):null;
 const eyeFans=EYE_UPPER.map((upper,eye)=>{
  if(!eyePath)return null;
  const centerId=468+eye*5,lower=EYE_LOWER[eye];
  // Iris and eyelid contours will be exact controls; MLS cannot move the fan
  // away from this checked trajectory. The topology then stays fixed in time.
  if(!eyePath.every(points=>irisFan(points,upper,lower,centerId)))return null;
  return irisFan(a,upper,lower,centerId);
 });
 const irisAnchors=Object.freeze(eyeFans.flatMap((fan,eye)=>fan?[468+eye*5]:[]));
 const eyeTopology=Object.freeze(eyeFans.map(fan=>fan?'iris-fan':'strip'));
 const controls=[...new Set([...faceOval,...MOUTH_UPPER,...MOUTH_LOWER,...OUTER_LIPS,
  ...EYE_UPPER.flat(),...EYE_LOWER.flat(),...irisAnchors,...BROWS,...NOSE,...CHEEKS])].filter(id=>id<count);
 const source=controls.map(id=>middle[id]),destA=controls.map(id=>shapeA[id]),destB=controls.map(id=>shapeB[id]);
 // Precompute on the shared middle template, not per frame. Exact contours
 // remain controls; only the surrounding skin receives the smooth MLS field.
 const fixed=new Set(controls);
 const smoothA=middle.map((p,i)=>fixed.has(i)?shapeA[i]:similarityMLS(p,source,destA));
 const smoothB=middle.map((p,i)=>fixed.has(i)?shapeB[i]:similarityMLS(p,source,destB));
 if(smoothA.some(p=>!p)||smoothB.some(p=>!p))return null;
 const skin=[],seen=new Set();
 for(const ids of skinTriangles){
  if(!Array.isArray(ids)||ids.length!==3||new Set(ids).size!==3||
   !ids.every(id=>Number.isInteger(id)&&id>=0&&id<468))return null;
  const key=ids.slice().sort((x,y)=>x-y).join('-');
  if(!seen.has(key)){seen.add(key);skin.push(ids.slice())}
 }
 const openings=[...EYE_UPPER.map((upper,i)=>eyeFans[i]||contourStrip(upper,EYE_LOWER[i])),contourStrip(MOUTH_UPPER,MOUTH_LOWER)];
 const triangles=Object.freeze(skin.concat(...openings).map(ids=>Object.freeze(ids)));
 const targetAt=(t,amount)=>{
  if(t===0)return clone(a);if(t===1)return clone(b);
  if(amount===0)return unregularizedAt(t);
  const place=placer(t);
  return shapeA.map((p,i)=>{
   const raw=lerp(p,shapeB[i],t);
   const shape=fixed.has(i)||amount===0?raw:lerp(raw,lerp(smoothA[i],smoothB[i],t),4*t*(1-t)*amount);
   const q=place(shape,i);return {x:q.x,y:q.y};
  });
 };
 // A sampled guard compares against the unregularized path. It bounds added
 // inversions/collapses, but is not a mathematical proof between sample times.
 const references=Array.from({length:33},(_,i)=>{
  const target=targetAt(i/32,0);return skin.map(ids=>area(...ids.map(id=>target[id])));
 });
 let regularization=strength;
 const safe=amount=>references.every((areas,step)=>{
  const target=targetAt(step/32,amount);
  return skin.every((ids,index)=>{
   const baseline=areas[index],next=area(...ids.map(id=>target[id]));
   return Number.isFinite(next)&&(Math.abs(baseline)<1e-8||next/baseline>=.2);
  });
 });
 while(regularization>1e-4&&!safe(regularization))regularization/=2;
 if(regularization<=1e-4)regularization=0;
 const quality=Object.freeze(assessSampledMorphPath(a,b,skin,t=>targetAt(t,regularization)));
 // Depth follows the same path as x/y: projected by the rigid pose path, or else
 // z/eye spacing interpolated and rescaled. Endpoints keep the observed z exactly.
 const zA=first.slice(0,count).map(p=>p.z),zB=second.slice(0,count).map(p=>p.z);
 const hasDepth=FIX_DEPTH_2D&&zA.concat(zB).every(Number.isFinite);
 const depthAt=t=>{
  if(t===0)return Float64Array.from(zA);if(t===1)return Float64Array.from(zB);
  if(pose){const place=placer(t);return Float64Array.from(shapeA,(p,i)=>place(lerp(p,shapeB[i],t),i).z)}
  const scaleA=frameA?.scale||1,scaleB=frameB?.scale||1,scale=poseNormalization?interpolateFrame(frameA,frameB,t).scale:1;
  return Float64Array.from(zA,(z,i)=>((1-t)*z/scaleA+t*zB[i]/scaleB)*scale);
 };
 // Once per pair: how well each photo observed each landmark (skin mesh only).
 const withDepth=(points,z)=>points.map((p,i)=>({x:p.x,y:p.y,z:z[i]}));
 const observedA=hasDepth&&FIX_SOURCE_VISIBILITY_2D?sourceConfidence(withDepth(a,zA),skin):null,observedB=observedA&&sourceConfidence(withDepth(b,zB),skin);
 const twins=observedA&&observedB?(FIX_MIRROR_COMPLETION_2D?mirrorTwins(count,count):new Int32Array(count).fill(-1)):null;
 const flatten=points=>Float64Array.from(points.flatMap(p=>[p.x,p.y])),flatA=flatten(a),flatB=flatten(b);
 const visibilityAt=(t,target,depth)=>{
  if(!twins)return null;
  // Pixels between where a landmark is drawn and where each photo saw it, and
  // how much each photo's texels (or its mirrored twin's) are magnified there.
  const flat=flatten(target),distanceA=Float32Array.from(target,(p,i)=>Math.hypot(p.x-a[i].x,p.y-a[i].y)),distanceB=Float32Array.from(target,(p,i)=>Math.hypot(p.x-b[i].x,p.y-b[i].y));
  const stretch={a:vertexStretch(flat,flatA,skin),b:vertexStretch(flat,flatB,skin),mirrorA:vertexStretch(flat,flatA,skin,{map:twins}),mirrorB:vertexStretch(flat,flatB,skin,{map:twins})};
  const facing=vertexFacing(Float64Array.from(target.flatMap((p,i)=>[p.x,p.y,depth[i]])),skin);
  const blend=sourceBlend(t,observedA,observedB,twins,distanceA,distanceB,stretch,facing).blend;
  return {sourceBlend:blend,mirrorTwins:twins.slice(),synthesizedShare:synthesizedShare(t,blend,flat,triangles.flat(),2)};
 };
 return {regularization,controls:controls.slice(),triangles,quality,irisAnchors,eyeTopology,hasDepth,hasSourceVisibility:!!twins,
  poseInterpolation:pose?'canonical-procrustes-quaternion':poseNormalization?'2d-similarity':'none',
  // Hair/head boundary points need the same pose path as the face. The outer
  // image boundary remains the renderer's fixed frame and must not use this.
  interpolateContext(firstContext,secondContext,progress){
   if(!Number.isFinite(progress)||!Array.isArray(firstContext)||!Array.isArray(secondContext)||
    firstContext.length!==secondContext.length||!firstContext.every(finite)||!secondContext.every(finite))return null;
   const t=Math.max(0,Math.min(1,progress));
   if(t===0)return clone(firstContext);if(t===1)return clone(secondContext);
   if(!poseNormalization)return firstContext.map((p,i)=>lerp(p,secondContext[i],t));
   // Head-ring points follow the rigid pose at the depth of their face-oval landmark.
   if(pose&&firstContext.length===faceOval.length){
    const f=pose.frameAt(t),zOf=(points,k)=>points[faceOval[k]].z;
    return firstContext.map((p,k)=>{const u=pose.frontal({x:p.x,y:p.y,z:zOf(first,k)},pose.A),v=pose.frontal({x:secondContext[k].x,y:secondContext[k].y,z:zOf(second,k)},pose.B);
     const q=pose.place({x:u.x+(v.x-u.x)*t,y:u.y+(v.y-u.y)*t,z:u.z+(v.z-u.z)*t},f);return {x:q.x,y:q.y}});
   }
   const contextA=normalizeFace(firstContext,frameA),contextB=normalizeFace(secondContext,frameB),frame=interpolateFrame(frameA,frameB,t);
   return contextA.map((p,i)=>placeFace(lerp(p,contextB[i],t),frame));
  },
  sample(progress){
   if(!Number.isFinite(progress))return null;
   const t=Math.max(0,Math.min(1,progress)),target=targetAt(t,regularization),depth=hasDepth?depthAt(t):null;
   return {raw1:clone(a),raw2:clone(b),target,
    triangles,t,textureMix:t,faceCount:count,regularization,irisAnchors,eyeTopology,
    ...(depth?{depth}:{}),...(visibilityAt(t,target,depth)||{})};
  }};
}

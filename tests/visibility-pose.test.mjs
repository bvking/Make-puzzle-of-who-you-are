import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {rigidHeadPose,weakPerspectiveHeadPose,poseAngles,rotationFromQuaternion,slerpQuaternion} from '../Taquin deux visages interpolés/head-pose.mjs';
import {CANONICAL_VERTICES,MIRROR} from '../Taquin deux visages interpolés/canonical-face.mjs';
import {sourceConfidence,sourceBlend,visibilityMix,vertexStretch,vertexFacing,mirrorTwins} from '../Taquin deux visages interpolés/source-visibility.mjs';
import {createFullFaceMorph,FIX_DEPTH_2D,FIX_POSE_PATH_2D,FIX_SOURCE_VISIBILITY_2D} from '../Taquin deux visages interpolés/full-face-morph.mjs';
import {createFaceSurface3D} from '../Taquin deux visages interpolés/face-surface3d.mjs';
import {derivePose} from '../Taquin deux visages interpolés/multiview-core.mjs';

// C5/C10 regressions on public data only: the five Wikimedia portraits of
// qa/internet-five (landmarks already detected) and MediaPipe's canonical face.
const FIVE=new URL('../Taquin deux visages interpolés/qa/internet-five/',import.meta.url);
const fixture=JSON.parse(readFileSync(new URL('detected-landmarks.json',FIVE),'utf8'));
const topology=JSON.parse(readFileSync(new URL('mediapipe-topology.json',FIVE),'utf8'));
const by=Object.fromEntries(fixture.portraits.map(p=>[p.id,p.landmarks]));
const SIZE=768,pixels=points=>points.map(p=>({x:p.x*SIZE,y:p.y*SIZE,z:p.z*SIZE}));
const degrees=r=>r*180/Math.PI;
// Canonical face in image axes (x right, y down, z away), 1 cm = 0.01.
const canonical=Array.from({length:468},(_,i)=>({x:.5+CANONICAL_VERTICES[i*3]*.01,y:.5-CANONICAL_VERTICES[i*3+1]*.01,z:-CANONICAL_VERTICES[i*3+2]*.01}));
function rotateYawPitch(points,yaw,pitch){
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
 return points.map(p=>{const x=p.x-.5,y=p.y-.5,z=p.z,u=cy*x+sy*z,w=-sy*x+cy*z;return {x:.5+u,y:.5+cp*y-sp*w,z:sp*y+cp*w}});
}

test('canonical Procrustes pose is exact on the canonical face and recovers a known rotation without pitch bias',()=>{
 const frontal=poseAngles(rigidHeadPose(canonical).rotation);
 for(const angle of Object.values(frontal))assert.ok(Math.abs(angle)<1e-9);
 const turned=rigidHeadPose(rotateYawPitch(canonical,.4,-.2));
 assert.ok(turned.usable&&turned.residual<1e-9);
 const angles=poseAngles(turned.rotation);
 assert.ok(Math.abs(angles.yaw-.4)<1e-9&&Math.abs(angles.pitch+.2)<1e-9&&Math.abs(angles.roll)<1e-9,JSON.stringify(angles));
 // The weak-perspective variant ignores depth and is exact on an orthographic view.
 const weak=poseAngles(weakPerspectiveHeadPose(rotateYawPitch(canonical,.4,-.2)).rotation);
 assert.ok(Math.abs(weak.yaw-.4)<1e-6&&Math.abs(weak.pitch+.2)<1e-6);
});

test('public portraits get a usable rigid pose and derivePose no longer saturates',()=>{
 for(const [id,points] of Object.entries(by)){
  const pose=rigidHeadPose(points);assert.ok(pose?.usable,id);
  const display=derivePose(points,topology.faceOval).yaw*45;
  if(id==='closed-eyes')assert.ok(Math.abs(display)>15&&Math.abs(display)<35,`${id}: ${display}`);
  else assert.ok(Math.abs(display)<8,`${id}: ${display}`);
  assert.ok(Math.abs(degrees(poseAngles(pose.rotation).yaw))<(id==='closed-eyes'?30:5),id);
 }
});

test('quaternion slerp is exact at both ends and keeps unit length',()=>{
 const a=[0,0,0,1],b=[Math.sin(.3),0,0,Math.cos(.3)];
 assert.deepEqual(slerpQuaternion(a,b,0).map(v=>+v.toFixed(15)),a.map(v=>+v.toFixed(15)));
 for(const t of [.1,.5,.9])assert.ok(Math.abs(Math.hypot(...slerpQuaternion(a,b,t))-1)<1e-12);
 const middle=rotationFromQuaternion(slerpQuaternion(a,b,.5));assert.ok(Math.abs(middle[4]-Math.cos(.3))<1e-12);
});

test('per-source visibility finds the hidden far cheek of the turned public portrait only',()=>{
 const hiddenBySide=points=>{
  const c=sourceConfidence(points,topology.triangles),ex=points[263].x-points[33].x,ey=points[263].y-points[33].y,count=[0,0];
  for(let i=0;i<468;i++)if(c[i]<.5)count[((points[i].x-points[1].x)*ex+(points[i].y-points[1].y)*ey)>0?1:0]++;
  return count;
 };
 const turned=hiddenBySide(by['closed-eyes']);
 assert.ok(turned[0]>=20&&turned[1]===0,JSON.stringify(turned));
 for(const id of ['closed-mouth','teeth-smile','open-laugh','brow-frown']){const [a,b]=hiddenBySide(by[id]);assert.ok(a+b<=15,`${id}: ${a}/${b}`)}
 // Mirror map is an involution on all 478 landmarks.
 assert.ok(MIRROR.every((j,i)=>MIRROR[j]===i));
});

test('visibility blend keeps exact endpoints, equal confidences and the plain t fallback',()=>{
 for(const [cA,cB] of [[1,0],[0,1],[.3,.9],[0,0],[1,1]]){
  assert.equal(visibilityMix(0,cA,cB),0);assert.equal(visibilityMix(1,cA,cB),1);
 }
 assert.equal(visibilityMix(.37,.6,.6),.37);assert.equal(visibilityMix(.37,0,0),.37);
 assert.ok(Math.abs(visibilityMix(.5,1,.25)-.2)<1e-12);
 // Drawn where photographed (distance 0): fully trusted, nothing synthesized.
 const n=478,zero=new Float32Array(n),hidden=new Float32Array(n),far=new Float32Array(n).fill(50);
 const {blend}=sourceBlend(0,hidden,hidden,mirrorTwins(n),zero,far);
 for(let i=0;i<n;i++){assert.equal(blend[i*4],1);assert.equal(blend[i*4+2],0);assert.equal(blend[i*4+3],0)}
 // Hidden in both, twin visible and facing the target: completed from the twin, flagged.
 const seenTwin=new Float32Array(n).fill(1);seenTwin[33]=0;
 const completed=sourceBlend(.5,seenTwin,seenTwin,mirrorTwins(n),far,far).blend;
 assert.ok(completed[33*4+2]>.99&&completed[33*4+3]>.99);
 // Same texel on the drawn silhouette (facing ~0): plain blend, nothing synthesized.
 const edge=sourceBlend(.5,seenTwin,seenTwin,mirrorTwins(n),far,far,null,new Float32Array(n)).blend;
 assert.deepEqual(Array.from(edge.subarray(33*4,33*4+4)),[1,1,0,0]);
});

test('stretch and facing helpers measure magnification and orientation',()=>{
 const square=[0,0,1,0,0,1,1,1],twice=square.map(v=>v*2),tri=[[0,1,2],[1,3,2]];
 assert.deepEqual(Array.from(vertexStretch(twice,square,tri)),[2,2,2,2]);
 const facing=vertexFacing(Float64Array.from(canonical.flatMap(p=>[p.x,p.y,p.z])),topology.triangles);
 assert.ok(facing[1]>.9,'nose tip faces the camera');
});

test('2D engine with depth keeps exact endpoints, follows the 3D pose path and reports visibility',()=>{
 assert.equal(FIX_DEPTH_2D&&FIX_POSE_PATH_2D&&FIX_SOURCE_VISIBILITY_2D,true);
 const a=pixels(by['closed-mouth']),b=pixels(by['closed-eyes']);
 const model=createFullFaceMorph(a,b,topology.triangles,topology.faceOval);
 assert.equal(model.poseInterpolation,'canonical-procrustes-quaternion');assert.ok(model.hasDepth&&model.hasSourceVisibility);
 for(const [t,source] of [[0,a],[1,b]]){
  const s=model.sample(t);
  s.target.forEach((p,i)=>{assert.equal(p.x,source[i].x);assert.equal(p.y,source[i].y);assert.equal(s.depth[i],source[i].z)});
 }
 // Same trajectory as the 3D surface at mid-path (the MLS correction vanishes at t=0.5).
 const surface=createFaceSurface3D(by['closed-mouth'],by['closed-eyes'],model.sample(.5).triangles,{faceOval:topology.faceOval});
 const flat=model.sample(.5).target,projected=surface.sample(.5).points;
 assert.ok(Math.max(...flat.slice(0,468).map((p,i)=>Math.hypot(p.x-projected[i].x*SIZE,p.y-projected[i].y*SIZE)))<1e-6);
 const middle=model.sample(.5);assert.equal(middle.sourceBlend.length,478*4);assert.ok(middle.sourceBlend.every(v=>v>=0&&v<=1));
 assert.ok(middle.synthesizedShare>=0&&middle.synthesizedShare<.05);
 // Without z the former 2D similarity path is unchanged and no depth is invented.
 const flatOnly=createFullFaceMorph(a.map(({x,y})=>({x,y})),b.map(({x,y})=>({x,y})),topology.triangles,topology.faceOval);
 assert.equal(flatOnly.poseInterpolation,'2d-similarity');assert.equal(flatOnly.sample(.5).depth,undefined);assert.equal(flatOnly.sample(.5).sourceBlend,undefined);
});

test('depth order hides every fold of the turned cheek that index order draws',()=>{
 const a=pixels(by['closed-mouth']),b=pixels(by['closed-eyes']),model=createFullFaceMorph(a,b,topology.triangles,topology.faceOval);
 const s=model.sample(.5),S=192,q=S/SIZE,front=[],back=[];
 // Outward winding from the canonical model: a triangle drawn with the other sign is folded.
 const C=CANONICAL_VERTICES,ref=(ids)=>{const [i,j,k]=ids,ux=C[j*3]-C[i*3],uy=C[j*3+1]-C[i*3+1],vx=C[k*3]-C[i*3],vy=C[k*3+1]-C[i*3+1];return Math.sign(ux*vy-uy*vx)};
 const area=([i,j,k])=>{const P=s.target;return Math.sign((P[j].x-P[i].x)*(P[k].y-P[i].y)-(P[j].y-P[i].y)*(P[k].x-P[i].x))};
 const skin=s.triangles.filter(ids=>ids.every(id=>id<468));
 // Image y points down, canonical y up: a front-facing triangle flips its 2D sign.
 for(const ids of skin)(area(ids)===-ref(ids)?front:back).push(ids);
 assert.ok(back.length>5,'the turned cheek folds at mid-path');
 const last=new Int32Array(S*S).fill(-1),nearest=new Int32Array(S*S).fill(-1),zbuf=new Float64Array(S*S).fill(Infinity),covered=new Uint8Array(S*S);
 skin.forEach((ids,k)=>{
  const P=ids.map(id=>({x:s.target[id].x*q,y:s.target[id].y*q,z:s.depth[id]})),den=(P[1].y-P[2].y)*(P[0].x-P[2].x)+(P[2].x-P[1].x)*(P[0].y-P[2].y);if(Math.abs(den)<1e-12)return;
  for(let y=Math.max(0,Math.floor(Math.min(...P.map(p=>p.y))));y<=Math.min(S-1,Math.ceil(Math.max(...P.map(p=>p.y))));y++)
   for(let x=Math.max(0,Math.floor(Math.min(...P.map(p=>p.x))));x<=Math.min(S-1,Math.ceil(Math.max(...P.map(p=>p.x))));x++){
    const px=x+.5,py=y+.5,l1=((P[1].y-P[2].y)*(px-P[2].x)+(P[2].x-P[1].x)*(py-P[2].y))/den,l2=((P[2].y-P[0].y)*(px-P[2].x)+(P[0].x-P[2].x)*(py-P[2].y))/den,l3=1-l1-l2;
    if(l1<0||l2<0||l3<0)continue;const p=y*S+x,z=l1*P[0].z+l2*P[1].z+l3*P[2].z;
    last[p]=k;if(z<zbuf[p]){zbuf[p]=z;nearest[p]=k}if(area(ids)===-ref(ids))covered[p]=1;
   }
 });
 const isBack=k=>k>=0&&area(skin[k])!==-ref(skin[k]);
 let indexFolds=0,depthFolds=0;for(let p=0;p<S*S;p++)if(covered[p]){if(isBack(last[p]))indexFolds++;if(isBack(nearest[p]))depthFolds++}
 assert.ok(indexFolds>20,`index order draws folds (${indexFolds})`);
 assert.equal(depthFolds,0);
});

test('renderers request a depth buffer, test depth only with per-vertex z and sort the Canvas fallback',()=>{
 const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
 assert.match(page,/attributes=\{alpha:true,depth:true,/);
 assert.match(page,/if\(depth\)\{gl\.enable\(gl\.DEPTH_TEST\);gl\.depthFunc\(gl\.LESS\)/);
 assert.match(page,/z:p\.z\*SIZE/);
 const from=page.indexOf('function depthSortedTriangles('),to=page.indexOf('\nfunction compileShader(',from);
 const depthSortedTriangles=new Function(page.slice(from,to)+';return depthSortedTriangles')();
 assert.deepEqual(depthSortedTriangles([[0,1,2],[3,4,5]],[0,0,0,9,9,9]),[[3,4,5],[0,1,2]]);
 assert.equal(depthSortedTriangles([[0,1,2]],null)[0][2],2);
 assert.match(page,/% de texture synthétisée par symétrie \(non observée\)/);
});

test('3D surface weights photos by visibility on the hidden side and keeps exact endpoints',()=>{
 const a=by['closed-mouth'],b=by['closed-eyes'],full=createFullFaceMorph(pixels(a),pixels(b),topology.triangles,topology.faceOval);
 const surface=createFaceSurface3D(a,b,full.sample(.5).triangles,{faceOval:topology.faceOval});
 assert.equal(surface.metadata.poseInterpolation,'canonical-procrustes-quaternion');
 for(const t of [0,1]){
  const s=surface.sample(t);
  for(let i=0;i<468;i++){assert.equal(s.sourceBlend[i*4+2],0);assert.equal(s.sourceBlend[i*4+3],0)}
  assert.equal(s.synthesizedShare,0);
 }
 // Turned toward the side photo B never saw: B's weight drops there, A carries it.
 const s=surface.sample(.5,{yaw:-25*Math.PI/180}),hiddenB=sourceConfidence(b,topology.triangles);
 let shifted=0,hiddenCount=0;
 for(let i=0;i<468;i++)if(hiddenB[i]<.1){hiddenCount++;if(visibilityMix(.5,s.sourceBlend[i*4],s.sourceBlend[i*4+1])<.25)shifted++}
 assert.ok(hiddenCount>=20&&shifted/hiddenCount>.6,`${shifted}/${hiddenCount}`);
});

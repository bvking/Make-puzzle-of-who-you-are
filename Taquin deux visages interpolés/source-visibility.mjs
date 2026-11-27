// Per-source texture confidence shared by the 2D and 3D morph renderers (C5).
// MediaPipe also places landmarks that are hidden in a photo. Sampling such a
// landmark textures the surface with whatever covers it there (hair, ear, the
// other cheek, white background). A landmark of photo X is observed when its
// surface faces X's camera and is not behind another part of the face in X
// (computed once per pair). A visible but grazing texel is judged per frame by
// its stretch: how much larger it is drawn than it was photographed.
// Pure and deterministic; no image or landmark is retained.
import {CANONICAL_VERTICES,CANONICAL_TRIANGLES,MIRROR} from './canonical-face.mjs';

// cos(angle between surface normal and the view ray): back-facing is hidden,
// anything facing the camera by more than ~6 degrees counts as visible.
export const FACING_COSINE=Object.freeze([0,.1]);
// Depth by which an occluding triangle must lie in front, in eye-spacing units.
export const OCCLUSION_DEPTH=Object.freeze([.015,.05]);
// Linear texel magnification (drawn / photographed) at which a photo stops
// being trusted; ordinary expression changes stay below the first value.
export const STRETCH_LIMIT=Object.freeze([2,3.5]);
// A texel drawn where it was photographed is exact even if hidden (endpoints).
export const IDENTITY_TRUST_PX=Object.freeze([.5,3]);
// Confidence of BOTH photos below which the mirrored twin completes a texel.
export const COMPLETION_SUPPORT=Object.freeze([.08,.3]);
// Confidences are only compared when one source sees the region reasonably well;
// two poorly observed sources (e.g. under the nose) keep the plain t blend.
export const COMPARABLE_SUPPORT=Object.freeze([.1,.5]);
// Facing cosine of the DRAWN surface below which a vertex sits on the target's
// silhouette (or behind it): there every photo shows the same edge, so the
// plain t blend is kept and nothing is completed.
export const TARGET_FACING=Object.freeze([.05,.25]);
const IRIS_EYES=[[468,[33,133,159,145]],[473,[362,263,386,374]]];

const smoothstep=(e0,e1,x)=>{const t=Math.max(0,Math.min(1,(x-e0)/(e1-e0)));return t*t*(3-2*t)};
let canonicalNormals=null;
function vertexNormalsCanonical(){
 if(canonicalNormals)return canonicalNormals;
 const V=CANONICAL_VERTICES,N=new Float64Array(V.length);
 for(let k=0;k<CANONICAL_TRIANGLES.length;k+=3){
  const [a,b,c]=[CANONICAL_TRIANGLES[k],CANONICAL_TRIANGLES[k+1],CANONICAL_TRIANGLES[k+2]];
  const ux=V[b*3]-V[a*3],uy=V[b*3+1]-V[a*3+1],uz=V[b*3+2]-V[a*3+2],vx=V[c*3]-V[a*3],vy=V[c*3+1]-V[a*3+1],vz=V[c*3+2]-V[a*3+2];
  const n=[uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx];
  for(const id of [a,b,c])for(let i=0;i<3;i++)N[id*3+i]+=n[i];
 }
 return canonicalNormals=N;
}
// The canonical mesh is consistently wound outward; any triangle of the same
// surface is oriented like the canonical normals of its three corners.
export function outwardTriangles(triangles){
 const V=CANONICAL_VERTICES,N=vertexNormalsCanonical(),out=[];
 for(const ids of triangles||[]){
  if(!Array.isArray(ids)||ids.length!==3||!ids.every(id=>Number.isInteger(id)&&id>=0&&id<468))continue;
  const [a,b,c]=ids,ux=V[b*3]-V[a*3],uy=V[b*3+1]-V[a*3+1],uz=V[b*3+2]-V[a*3+2],vx=V[c*3]-V[a*3],vy=V[c*3+1]-V[a*3+1],vz=V[c*3+2]-V[a*3+2];
  let dot=0;const n=[uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx];
  for(let i=0;i<3;i++)dot+=n[i]*(N[a*3+i]+N[b*3+i]+N[c*3+i]);
  out.push(dot>=0?[a,b,c]:[a,c,b]);
 }
 return out;
}

// points: one photo's landmarks {x,y,z} (MediaPipe image axes, z in x units).
// Returns how visible each landmark is in that photo, in [0,1] (Float32Array of
// length min(points,478)): facing the camera and not behind the face mesh.
export function sourceConfidence(points,triangles){
 const count=Math.min(points?.length||0,478);
 if(count<468||!points.slice(0,count).every(p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&Number.isFinite(p.z)))return null;
 const mesh=outwardTriangles(triangles);if(!mesh.length)return null;
 const P=points,used=new Uint8Array(count),normal=new Float64Array(count*3);
 for(const [a,b,c] of mesh){
  const ux=P[b].x-P[a].x,uy=P[b].y-P[a].y,uz=P[b].z-P[a].z,vx=P[c].x-P[a].x,vy=P[c].y-P[a].y,vz=P[c].z-P[a].z;
  const n=[uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx];
  for(const id of [a,b,c]){used[id]=1;for(let i=0;i<3;i++)normal[id*3+i]+=n[i]}
 }
 const eye=ids=>ids.reduce((s,id)=>({x:s.x+P[id].x/ids.length,y:s.y+P[id].y/ids.length,z:s.z+P[id].z/ids.length}),{x:0,y:0,z:0});
 const left=eye([33,133]),right=eye([362,263]),spacing=Math.max(1e-6,Math.hypot(right.x-left.x,right.y-left.y,right.z-left.z));
 const [near,far]=OCCLUSION_DEPTH.map(v=>v*spacing),boxes=mesh.map(ids=>{const xs=ids.map(id=>P[id].x),ys=ids.map(id=>P[id].y);return [Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)]});
 const confidence=new Float32Array(count).fill(1);
 for(let v=0;v<Math.min(count,468);v++){
  if(!used[v])continue;
  const n=normal.subarray(v*3,v*3+3),length=Math.hypot(n[0],n[1],n[2]);
  // Image axes: the camera looks along +z, so a surface facing it has n.z < 0.
  const facing=length>0?smoothstep(FACING_COSINE[0],FACING_COSINE[1],-n[2]/length):0;
  if(facing<=0){confidence[v]=0;continue}
  // Exact depth test at the landmark against every other triangle of the photo.
  let occlusion=0;const p=P[v];
  for(let k=0;k<mesh.length&&occlusion<1;k++){
   const [a,b,c]=mesh[k],box=boxes[k];if(a===v||b===v||c===v||p.x<box[0]||p.x>box[1]||p.y<box[2]||p.y>box[3])continue;
   const d=(P[b].y-P[c].y)*(P[a].x-P[c].x)+(P[c].x-P[b].x)*(P[a].y-P[c].y);if(Math.abs(d)<1e-14)continue;
   const l1=((P[b].y-P[c].y)*(p.x-P[c].x)+(P[c].x-P[b].x)*(p.y-P[c].y))/d,l2=((P[c].y-P[a].y)*(p.x-P[c].x)+(P[a].x-P[c].x)*(p.y-P[c].y))/d,l3=1-l1-l2;
   if(l1<0||l2<0||l3<0)continue;
   occlusion=Math.max(occlusion,smoothstep(near,far,p.z-(l1*P[a].z+l2*P[b].z+l3*P[c].z)));
  }
  confidence[v]=facing*(1-occlusion);
 }
 // An iris is as visible as the eye opening around it.
 for(const [first,ring] of IRIS_EYES)if(count>first){const c=ring.reduce((s,id)=>s+confidence[id],0)/ring.length;for(let i=first;i<Math.min(count,first+5);i++)confidence[i]=c}
 return confidence;
}

// Facing cosine of each vertex of a drawn surface. flat: x right, y down, z away
// from the viewer (image axes), same unit on the three axes. Without triangles: 1.
export function vertexFacing(flat,triangles,stride=3){
 const n=Math.floor(flat.length/stride),normal=new Float64Array(n*3),P=(i,a)=>flat[i*stride+a];
 for(const [a,b,c] of outwardTriangles(triangles)){
  if(a>=n||b>=n||c>=n)continue;
  const ux=P(b,0)-P(a,0),uy=P(b,1)-P(a,1),uz=P(b,2)-P(a,2),vx=P(c,0)-P(a,0),vy=P(c,1)-P(a,1),vz=P(c,2)-P(a,2);
  const m=[uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx];for(const id of [a,b,c])for(let i=0;i<3;i++)normal[id*3+i]+=m[i];
 }
 return Float32Array.from({length:n},(_,i)=>{const l=Math.hypot(normal[i*3],normal[i*3+1],normal[i*3+2]);return l>0?-normal[i*3+2]/l:1});
}

// Left/right twin of each vertex; -1 when it has none (added cavity vertices).
export function mirrorTwins(vertexCount,landmarkCount=Math.min(vertexCount,478)){
 return Int32Array.from({length:vertexCount},(_,i)=>i<landmarkCount&&i<MIRROR.length?MIRROR[i]:-1);
}

// Linear texel magnification per vertex: sqrt(drawn / photographed area of the
// triangles around it). target/source are flat coordinate arrays (any common
// 2D unit, strides given); map optionally reads the source at another vertex
// (the mirrored twin). A vertex without triangles keeps 1.
export function vertexStretch(target,source,triangles,{targetStride=2,sourceStride=2,map=null}={}){
 const n=Math.floor(target.length/targetStride),drawn=new Float64Array(n),seen=new Float64Array(n);
 const area=(P,s,i,j,k)=>Math.abs((P[j*s]-P[i*s])*(P[k*s+1]-P[i*s+1])-(P[j*s+1]-P[i*s+1])*(P[k*s]-P[i*s]));
 for(const [i,j,k] of triangles){
  const si=map?map[i]:i,sj=map?map[j]:j,sk=map?map[k]:k;if(!(si>=0&&sj>=0&&sk>=0))continue;
  const a=area(target,targetStride,i,j,k),b=area(source,sourceStride,si,sj,sk);
  for(const v of [i,j,k]){drawn[v]+=a;seen[v]+=b}
 }
 return Float32Array.from(drawn,(a,i)=>seen[i]>0?Math.sqrt(a/seen[i]):a>0?Infinity:1);
}

// Per-vertex blend for progress t: [cA,cB,kA,kB] where k is the share of each
// source's colour taken from its mirrored twin (synthesized, never observed).
// visibleA/B: sourceConfidence; distanceA/B: pixels (768 scale) between where a
// vertex is drawn and where it was photographed; stretch: optional
// {a,b,mirrorA,mirrorB} from vertexStretch; targetFacing: optional vertexFacing
// of the drawn surface. Endpoints reproduce the photos: there d=0 so c=1, k=0.
export function sourceBlend(t,visibleA,visibleB,twins,distanceA,distanceB,stretch=null,targetFacing=null){
 const n=visibleA.length,out=new Float32Array(n*4),fit=s=>1-smoothstep(STRETCH_LIMIT[0],STRETCH_LIMIT[1],s);let synthesized=0;
 for(let i=0;i<n;i++){
  const qA=visibleA[i]*(stretch?fit(stretch.a[i]):1),qB=visibleB[i]*(stretch?fit(stretch.b[i]):1);
  const cA=Math.max(qA,1-smoothstep(IDENTITY_TRUST_PX[0],IDENTITY_TRUST_PX[1],distanceA[i]));
  const cB=Math.max(qB,1-smoothstep(IDENTITY_TRUST_PX[0],IDENTITY_TRUST_PX[1],distanceB[i]));
  const j=twins[i],mA=j>=0?visibleA[j]*(stretch?fit(stretch.mirrorA[i]):1):0,mB=j>=0?visibleB[j]*(stretch?fit(stretch.mirrorB[i]):1):0;
  // Completion only where neither photo observed the texel, from the better twin.
  const need=1-smoothstep(COMPLETION_SUPPORT[0],COMPLETION_SUPPORT[1],Math.max(cA,cB));
  const kA=need*smoothstep(0,.25,mA-cA),kB=need*smoothstep(0,.25,mB-cB);
  const completedA=cA+kA*(mA-cA),completedB=cB+kB*(mB-cB);
  const comparable=smoothstep(COMPARABLE_SUPPORT[0],COMPARABLE_SUPPORT[1],Math.max(completedA,completedB));
  const drawn=targetFacing?smoothstep(TARGET_FACING[0],TARGET_FACING[1],targetFacing[i]):1,weight=comparable*drawn;
  out[i*4]=1-weight*(1-completedA);out[i*4+1]=1-weight*(1-completedB);out[i*4+2]=kA*drawn;out[i*4+3]=kB*drawn;
  synthesized=Math.max(synthesized,kA*drawn,kB*drawn);
 }
 return {blend:out,maxSynthesized:synthesized};
}
// Same rule as the shaders, per vertex: texture weight of B for a base amount.
export function visibilityMix(amount,cA,cB){
 if(amount<=0)return 0;if(amount>=1)return 1;if(cA===cB)return amount;
 const den=(1-amount)*cA+amount*cB;return den>1e-4?amount*cB/den:amount;
}
// Estimated share of the drawn surface whose colour comes from mirrored twins
// (projected triangle areas; occlusion is ignored). Exact pixels: debug overlay.
export function synthesizedShare(t,blend,positions,indices,stride=2){
 let total=0,synthetic=0;
 for(let n=0;n<indices.length;n+=3){
  const i=indices[n],j=indices[n+1],k=indices[n+2];
  const area=Math.abs((positions[j*stride]-positions[i*stride])*(positions[k*stride+1]-positions[i*stride+1])-(positions[j*stride+1]-positions[i*stride+1])*(positions[k*stride]-positions[i*stride]));
  if(!(area>0))continue;
  let share=0;for(const v of [i,j,k]){const w=visibilityMix(t,blend[v*4],blend[v*4+1]);share+=(1-w)*blend[v*4+2]+w*blend[v*4+3]}
  total+=area;synthetic+=area*share/3;
 }
 return total>0?synthetic/total:0;
}

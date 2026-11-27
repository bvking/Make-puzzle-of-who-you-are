// Rigid head pose against MediaPipe's canonical face, using the 33 weighted rigid
// landmarks of MediaPipe's own geometry pipeline (C10). A frame built from the
// eye corners and the forehead point 10 tilts with each person's forehead
// (13 to 26 degrees of spurious pitch on frontal faces), and the 2D nose/cheek
// heuristic of derivePose saturates; both are replaced by this pose.
// Conventions: image axes (x right, y down, z away from the camera); a rotation
// is row-major and maps canonical coordinates to camera coordinates.
import {CANONICAL_VERTICES,PROCRUSTES_IDS,PROCRUSTES_WEIGHTS} from './canonical-face.mjs';

const RIGID=PROCRUSTES_IDS.map(id=>[CANONICAL_VERTICES[id*3],-CANONICAL_VERTICES[id*3+1],-CANONICAL_VERTICES[id*3+2]]);
const finite=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
const finite3=p=>finite(p)&&Number.isFinite(p.z);
// A rigid landmark farther than this from the fitted canonical face (in canonical
// cm, about half the eye spacing) means the points are not a usable face.
export const MAX_POSE_RESIDUAL_CM=3;

function weightedRigid(points,depth){
 let total=0;const model=[0,0,0],image=[0,0,0];
 for(let k=0;k<RIGID.length;k++){
  const p=points[PROCRUSTES_IDS[k]];if(!(depth?finite3(p):finite(p)))return null;
  const w=PROCRUSTES_WEIGHTS[k];total+=w;
  for(let a=0;a<3;a++)model[a]+=w*RIGID[k][a];
  image[0]+=w*p.x;image[1]+=w*p.y;image[2]+=w*(depth?p.z:0);
 }
 for(let a=0;a<3;a++){model[a]/=total;image[a]/=total}
 return {total,model,image,pairs:RIGID.map((c,k)=>{const p=points[PROCRUSTES_IDS[k]];
  return {w:PROCRUSTES_WEIGHTS[k],c:[c[0]-model[0],c[1]-model[1],c[2]-model[2]],p:[p.x-image[0],p.y-image[1],depth?p.z-image[2]:0]}})};
}
// Cyclic Jacobi rotations: eigenvector of the largest eigenvalue of a symmetric 4x4.
function largestEigenvector(m){
 const a=m.map(row=>row.slice()),v=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
 for(let sweep=0;sweep<40;sweep++){
  let off=0;for(let p=0;p<4;p++)for(let q=p+1;q<4;q++)off+=a[p][q]*a[p][q];
  if(off<1e-30)break;
  for(let p=0;p<4;p++)for(let q=p+1;q<4;q++){
   if(Math.abs(a[p][q])<1e-300)continue;
   const theta=(a[q][q]-a[p][p])/(2*a[p][q]),t=Math.sign(theta||1)/(Math.abs(theta)+Math.sqrt(theta*theta+1)),c=1/Math.sqrt(t*t+1),s=t*c;
   for(let k=0;k<4;k++){const akp=a[k][p],akq=a[k][q];a[k][p]=c*akp-s*akq;a[k][q]=s*akp+c*akq}
   for(let k=0;k<4;k++){const apk=a[p][k],aqk=a[q][k];a[p][k]=c*apk-s*aqk;a[q][k]=s*apk+c*aqk}
   for(let k=0;k<4;k++){const vkp=v[k][p],vkq=v[k][q];v[k][p]=c*vkp-s*vkq;v[k][q]=s*vkp+c*vkq}
  }
 }
 let best=0;for(let k=1;k<4;k++)if(a[k][k]>a[best][best])best=k;
 return [v[0][best],v[1][best],v[2][best],v[3][best]];
}
export function rotationFromQuaternion([x,y,z,w]){
 return [1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)];
}
// Shortest-arc spherical interpolation of unit quaternions [x,y,z,w].
export function slerpQuaternion(a,b,t){
 let cosine=a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3],end=b;
 if(cosine<0){end=b.map(v=>-v);cosine=-cosine}
 if(cosine>.9995){const q=a.map((v,i)=>v+(end[i]-v)*t),n=Math.hypot(...q);return q.map(v=>v/n)}
 const angle=Math.acos(Math.min(1,cosine)),sine=Math.sin(angle);
 return a.map((v,i)=>(v*Math.sin((1-t)*angle)+end[i]*Math.sin(t*angle))/sine);
}
const apply=(r,v)=>[r[0]*v[0]+r[1]*v[1]+r[2]*v[2],r[3]*v[0]+r[4]*v[1]+r[5]*v[2],r[6]*v[0]+r[7]*v[1]+r[8]*v[2]];
function residualOf(fit,rotation,scale,depth){
 let max=0;
 for(const {c,p} of fit.pairs){const q=apply(rotation,c);max=Math.max(max,Math.hypot(scale*q[0]-p[0],scale*q[1]-p[1],depth?scale*q[2]-p[2]:0)/scale)}
 return max;
}

// Weighted 3D similarity Procrustes (Horn's quaternion solution) using the
// landmarks' relative depth: equivariant to any rigid motion of the input.
export function rigidHeadPose(points){
 if(!Array.isArray(points)||points.length<468)return null;
 const fit=weightedRigid(points,true);if(!fit)return null;
 const S=[[0,0,0],[0,0,0],[0,0,0]];let spread=0;
 for(const {w,c,p} of fit.pairs){for(let i=0;i<3;i++)for(let j=0;j<3;j++)S[i][j]+=w*c[i]*p[j];spread+=w*(c[0]*c[0]+c[1]*c[1]+c[2]*c[2])}
 const [[xx,xy,xz],[yx,yy,yz],[zx,zy,zz]]=S;
 const N=[[xx+yy+zz,yz-zy,zx-xz,xy-yx],[yz-zy,xx-yy-zz,xy+yx,zx+xz],[zx-xz,xy+yx,-xx+yy-zz,yz+zy],[xy-yx,zx+xz,yz+zy,-xx-yy+zz]];
 const e=largestEigenvector(N),norm=Math.hypot(...e)*(e[0]<0?-1:1);
 if(!Number.isFinite(norm)||Math.abs(norm)<1e-12)return null;
 const q=[e[1]/norm,e[2]/norm,e[3]/norm,e[0]/norm],rotation=rotationFromQuaternion(q);
 let projection=0;for(const {w,c,p} of fit.pairs){const r=apply(rotation,c);projection+=w*(r[0]*p[0]+r[1]*p[1]+r[2]*p[2])}
 const scale=projection/spread;if(!Number.isFinite(scale)||scale<=1e-9)return null;
 const residual=residualOf(fit,rotation,scale,true);
 return {q,rotation,scale,residual,usable:residual<=MAX_POSE_RESIDUAL_CM};
}

// Weak-perspective pose from image x/y only: an affine fit of the canonical rigid
// points, orthonormalised (polar factor). Exactly invariant to translation, scale
// and in-plane rotation of the photo, and independent of the depth estimate.
export function weakPerspectiveHeadPose(points){
 if(!Array.isArray(points)||points.length<468)return null;
 const fit=weightedRigid(points,false);if(!fit)return null;
 const A=[[0,0,0],[0,0,0],[0,0,0]],B=[[0,0,0],[0,0,0]];
 for(const {w,c,p} of fit.pairs)for(let j=0;j<3;j++){for(let i=0;i<3;i++)A[i][j]+=w*c[i]*c[j];B[0][j]+=w*p[0]*c[j];B[1][j]+=w*p[1]*c[j]}
 const det=A[0][0]*(A[1][1]*A[2][2]-A[1][2]*A[2][1])-A[0][1]*(A[1][0]*A[2][2]-A[1][2]*A[2][0])+A[0][2]*(A[1][0]*A[2][1]-A[1][1]*A[2][0]);
 if(!(Math.abs(det)>1e-12))return null;
 const inv=[[A[1][1]*A[2][2]-A[1][2]*A[2][1],A[0][2]*A[2][1]-A[0][1]*A[2][2],A[0][1]*A[1][2]-A[0][2]*A[1][1]],
  [A[1][2]*A[2][0]-A[1][0]*A[2][2],A[0][0]*A[2][2]-A[0][2]*A[2][0],A[0][2]*A[1][0]-A[0][0]*A[1][2]],
  [A[1][0]*A[2][1]-A[1][1]*A[2][0],A[0][1]*A[2][0]-A[0][0]*A[2][1],A[0][0]*A[1][1]-A[0][1]*A[1][0]]].map(row=>row.map(v=>v/det));
 const M=B.map(row=>[0,1,2].map(j=>row[0]*inv[0][j]+row[1]*inv[1][j]+row[2]*inv[2][j]));
 // (M M^T)^(-1/2) M has orthonormal rows; sqrt of a 2x2 SPD matrix in closed form.
 const a=M[0][0]**2+M[0][1]**2+M[0][2]**2,b=M[0][0]*M[1][0]+M[0][1]*M[1][1]+M[0][2]*M[1][2],d=M[1][0]**2+M[1][1]**2+M[1][2]**2;
 const root=Math.sqrt(Math.max(0,a*d-b*b)),tr=Math.sqrt(a+d+2*root);if(!(root>1e-20&&tr>0))return null;
 const s00=(a+root)/tr,s01=b/tr,s11=(d+root)/tr,sdet=s00*s11-s01*s01;
 const i00=s11/sdet,i01=-s01/sdet,i11=s00/sdet;
 const r1=[0,1,2].map(j=>i00*M[0][j]+i01*M[1][j]),r2=[0,1,2].map(j=>i01*M[0][j]+i11*M[1][j]);
 const r3=[r1[1]*r2[2]-r1[2]*r2[1],r1[2]*r2[0]-r1[0]*r2[2],r1[0]*r2[1]-r1[1]*r2[0]];
 const rotation=[...r1,...r2,...r3],scale=(s00+s11)/2;
 if(!rotation.every(Number.isFinite)||!(scale>1e-9))return null;
 const residual=residualOf(fit,rotation,scale,false);
 return {rotation,scale,residual,usable:residual<=MAX_POSE_RESIDUAL_CM};
}

// rotation = Rz(roll) Rx(pitch) Ry(yaw), radians. yaw > 0 turns the face toward
// the image left, pitch > 0 lowers the chin; yaw and pitch are unchanged by an
// in-plane rotation of the photo, which only changes roll.
export function poseAngles(rotation){
 if(!Array.isArray(rotation)||rotation.length!==9||!rotation.every(Number.isFinite))return null;
 return {yaw:Math.atan2(-rotation[6],rotation[8]),pitch:Math.asin(Math.max(-1,Math.min(1,rotation[7]))),roll:Math.atan2(-rotation[1],rotation[4])};
}

// Observed cavity layers for the full morph: mouth interior and eyeballs.
// The current lips and eyelids reveal or cover layers taken unscaled (up to
// the face's own isotropic scale) from the photographs, instead of stretching
// each cavity texture between moving contours. Only the dark mouth background
// is synthesized. Pixels and landmarks stay in memory; nothing is stored.
import {MOUTH_UPPER,MOUTH_LOWER,EYE_UPPER,EYE_LOWER} from './full-face-morph.mjs';
import {openingMaskAlpha} from './opening-visibility.mjs';

// One switch per behaviour, so each can be merged or disabled on its own.
export const FIX_MOUTH_APERTURE=true; // (a) gate by absolute aperture + dark cavity, no .025 floor
export const FIX_RIGID_TEETH=true;    // (b) upper/lower rows attached to their lip, never squeezed
export const FIX_INCISOR_SWITCH=true; // (b) two open mouths: aligned incisal edges, short switch
export const FIX_EYE_LIDS=true;       // (c) eyeBlink openness, round iris covered by the lid

// Lengths are canonical pixels for a 200 px eye-centre distance (public
// portraits: 164–206 px at 768). These are image heuristics, not anatomy.
export const REFERENCE_EYE_DISTANCE=200;
export const MOUTH_DARK_PX=6,MOUTH_OPEN_PX=14;
export const DENTITION_SWITCH=[.4,.6];
// Blendshape names follow the subject: landmarks 33–133 are the subject's
// right eye (eyeBlinkRight), 362–263 the left eye (eyeBlinkLeft).
export const EYE_BLINK=['eyeBlinkRight','eyeBlinkLeft'];
export const EYE_CLOSED_APERTURE=.03,EYE_OPEN_APERTURE=.10,BLINK_OPEN=.25,BLINK_CLOSED=.5;
const IRIS=[468,473],DEFAULT_DARK=[60,26,26],LIP_MARGIN=1.5;

const finite=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
const clamp01=v=>Math.max(0,Math.min(1,v));
const smoothstep=(a,b,v)=>{if(!(b>a))return v>=b?1:0;const t=clamp01((v-a)/(b-a));return t*t*(3-2*t)};
const mid=(a,b)=>({x:(a.x+b.x)/2,y:(a.y+b.y)/2});
const eyeDistance=p=>{const l=mid(p[33],p[133]),r=mid(p[362],p[263]);return Math.hypot(r.x-l.x,r.y-l.y)};
const contourIds=(upper,lower)=>[...upper,...lower.slice(1,-1).reverse()];

function measure(points,upper,lower){
 const ids=contourIds(upper,lower);if(!ids.every(id=>finite(points[id])))return null;
 const contour=ids.map(id=>({x:points[id].x,y:points[id].y})),first=contour[0],last=points[upper.at(-1)];
 const width=Math.hypot(last.x-first.x,last.y-first.y);if(!(width>1e-8))return null;
 let twice=0,minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
 for(let i=0;i<contour.length;i++){
  const p=contour[i],q=contour[(i+1)%contour.length];
  twice+=(p.x-first.x)*(q.y-first.y)-(p.y-first.y)*(q.x-first.x);
  minX=Math.min(minX,p.x);minY=Math.min(minY,p.y);maxX=Math.max(maxX,p.x);maxY=Math.max(maxY,p.y);
 }
 const area=Math.abs(twice)/2;
 return {contour,width,area,height:area/width,aperture:area/(width*width),bounds:{minX,minY,maxX,maxY}};
}
// Same interior feather as opening-visibility, so masks coincide exactly.
const featherOf=m=>Math.min(m.width*.018,Math.max(m.width*.002,m.height*.32));

// Opening frame: origin at the first corner, u in [0,1] along the corners,
// v in pixels toward the lower contour. Contours become heights v(u).
function openingFrame(points,upper,lower){
 const o=points[upper[0]],end=points[upper.at(-1)],width=Math.hypot(end.x-o.x,end.y-o.y);if(!(width>1e-8))return null;
 const x={x:(end.x-o.x)/width,y:(end.y-o.y)/width};let y={x:-x.y,y:x.x};
 const local=id=>{const dx=points[id].x-o.x,dy=points[id].y-o.y;return {u:(dx*x.x+dy*x.y)/width,v:dx*y.x+dy*y.y}};
 let up=upper.map(local),low=lower.map(local);
 if(low.reduce((s,p)=>s+p.v,0)<up.reduce((s,p)=>s+p.v,0)){y={x:-y.x,y:-y.y};up=up.map(p=>({u:p.u,v:-p.v}));low=low.map(p=>({u:p.u,v:-p.v}))}
 // Column knots at the paired upper/lower landmarks: columns correspond
 // through the landmarks, so a turned or asymmetric opening maps half to half.
 const knots=up.map((p,i)=>(p.u+low[i].u)/2);
 return {o:{x:o.x,y:o.y},x,y,width,upper:up,lower:low,knots};
}
// Source column for a target column, piecewise-linear between landmark knots.
function columnIn(source,target,u){
 const a=target.knots,b=source.knots,n=a.length;
 if(u<=a[0])return b[0];if(u>=a[n-1])return b[n-1];
 for(let i=1;i<n;i++)if(u<=a[i]){const d=a[i]-a[i-1];return d>1e-9?b[i-1]+(b[i]-b[i-1])*(u-a[i-1])/d:b[i]}
 return b[n-1];
}
// Piecewise-linear contour height at u (MediaPipe lip and lid chains are monotone in u).
function contourAt(contour,u){
 if(u<=contour[0].u)return contour[0].v;
 for(let i=1;i<contour.length;i++){
  const a=contour[i-1],b=contour[i];
  if(u<=b.u){const d=b.u-a.u;return d>1e-9?a.v+(b.v-a.v)*(u-a.u)/d:b.v}
 }
 return contour.at(-1).v;
}
const framePoint=(f,u,v)=>({x:f.o.x+u*f.width*f.x.x+v*f.y.x,y:f.o.y+u*f.width*f.x.y+v*f.y.y});

export function eyeOpenness(aperture,blink=null){
 if(!Number.isFinite(aperture)||aperture<0)return null;
 const contour=smoothstep(EYE_CLOSED_APERTURE,EYE_OPEN_APERTURE,aperture);
 return Number.isFinite(blink)?contour*(1-smoothstep(BLINK_OPEN,BLINK_CLOSED,clamp01(blink))):contour;
}
// A source's interior appears once the current lips are apart enough. A
// source is never darkened inside its own aperture, so endpoints stay observed.
export function mouthInteriorGate(current,source){
 if(!Number.isFinite(current)||!Number.isFinite(source))return 0;
 const high=Math.min(MOUTH_OPEN_PX,Math.max(source,1e-6)),low=Math.min(MOUTH_DARK_PX,high*.5);
 return smoothstep(low,high,current);
}
// Weight of B's interior. Two open mouths switch over a short window; one
// closed mouth cannot contribute an interior it never showed (no floor).
export function dentitionWeight(t,reliabilityA,reliabilityB){
 if(!(t>0))return 0;if(t>=1)return 1;
 const s=FIX_INCISOR_SWITCH?smoothstep(DENTITION_SWITCH[0],DENTITION_SWITCH[1],t):t,eta=1e-3;
 const a=reliabilityA*((1-s)+eta*(1-t)),b=reliabilityB*(s+eta*t);
 return a+b>0?b/(a+b):t;
}
const blendshapeScore=(list,name)=>{
 if(!list)return null;
 const entry=Array.isArray(list)?list.find(item=>item?.name===name):{score:list[name]};
 return Number.isFinite(entry?.score)?entry.score:null;
};

export function createCavityLayers(first,second,{blendshapes=null}={}){
 if(!(FIX_MOUTH_APERTURE||FIX_RIGID_TEETH||FIX_EYE_LIDS)||!Array.isArray(first)||!Array.isArray(second)||
  first.length<478||second.length<478)return null;
 const sources=[first,second].map(points=>points.slice(0,478).map(p=>finite(p)?{x:p.x,y:p.y}:null));
 if(sources.some(points=>!points.every(Boolean)))return null;
 const distances=sources.map(eyeDistance);if(!distances.every(d=>d>1e-6))return null;
 const mouth=sources.map((points,i)=>{
  const m=measure(points,MOUTH_UPPER,MOUTH_LOWER),frame=m&&openingFrame(points,MOUTH_UPPER,MOUTH_LOWER);if(!frame)return null;
  const height=m.height*REFERENCE_EYE_DISTANCE/distances[i];
  return {height,reliability:smoothstep(1,MOUTH_DARK_PX,height),frame,polygon:{points:m.contour}};
 });
 const eyes=[0,1].map(eye=>sources.map((points,i)=>{
  const m=measure(points,EYE_UPPER[eye],EYE_LOWER[eye]),frame=m&&openingFrame(points,EYE_UPPER[eye],EYE_LOWER[eye]);if(!frame)return null;
  const blink=blendshapeScore(blendshapes?.[i],EYE_BLINK[eye]),openness=eyeOpenness(m.aperture,blink);
  return {height:m.height/distances[i],aperture:m.aperture,blink,openness,frame,polygon:{points:m.contour},iris:points[IRIS[eye]]};
 }));
 const mouthLayer=(t,target)=>{
  // Two closed mouths have no interior to reveal: the ordinary blend stays.
  if(!(FIX_MOUTH_APERTURE||FIX_RIGID_TEETH)||!mouth[0]||!mouth[1]||mouth.every(x=>x.reliability<=0))return null;
  const m=measure(target,MOUTH_UPPER,MOUTH_LOWER),frame=m&&openingFrame(target,MOUTH_UPPER,MOUTH_LOWER);if(!frame||m.area<=0)return null;
  const height=m.height*REFERENCE_EYE_DISTANCE/eyeDistance(target);
  const reliability=mouth.map(x=>FIX_MOUTH_APERTURE?x.reliability:1),weightB=dentitionWeight(t,...reliability);
  const layers=mouth.map((x,i)=>({weight:i?weightB:1-weightB,gate:FIX_MOUTH_APERTURE?mouthInteriorGate(height,x.height):1,
   reliability:reliability[i],frame:x.frame,scale:frame.width/x.frame.width}));
  // Near a closed source's endpoint the layer fades out over the first 2 px of
  // parting, so that source's own lip line is reached continuously.
  const opacity=Math.min(1,...mouth.filter(x=>x.reliability<=0).map(x=>smoothstep(x.height,x.height+2,height)));
  return {id:'mouth',kind:'mouth',contour:m.contour,bounds:m.bounds,feather:featherOf(m),height,t,frame,
   // The GPU blend under the layer: plain t when attached rows replace the
   // interior, otherwise the aperture-based weight of the stretched textures.
   mix:FIX_RIGID_TEETH?t:weightB,opacity,layers};
 };
 const eyeLayer=(t,target,eye)=>{
  if(!FIX_EYE_LIDS)return null;const [a,b]=eyes[eye];if(!a||!b)return null;
  const opacity=smoothstep(.15,.45,Math.abs(a.openness-b.openness));if(opacity<=0)return null;
  const m=measure(target,EYE_UPPER[eye],EYE_LOWER[eye]),frame=m&&openingFrame(target,EYE_UPPER[eye],EYE_LOWER[eye]);if(!frame||m.area<=0)return null;
  // Openness (eyeBlink + contour) is interpolated like an expression: the lid
  // covers 1-O(t) of the current lid contour, exactly each source's own state
  // at its endpoint, half of an open eye at 50 % towards a closed one.
  const openFraction=clamp01((1-t)*a.openness+t*b.openness);
  // Both lid surfaces are observed (an open lid lies just above its contour),
  // so they blend like the surrounding skin; only an open eye shows an eyeball.
  const share=(wa,wb)=>wa+wb>0?wb/(wa+wb):t;
  const lidB=t,ballB=share((1-t)*a.openness,t*b.openness);
  // A closed eye's iris landmarks are a detector guess under the lid: the
  // iris keeps the position observed in the open eye, relative to its corners.
  const relative=x=>{const dx=x.iris.x-x.frame.o.x,dy=x.iris.y-x.frame.o.y;
   return {u:(dx*x.frame.x.x+dy*x.frame.x.y)/x.frame.width,v:(dx*x.frame.y.x+dy*x.frame.y.y)/x.frame.width}};
  const ra=relative(a),rb=relative(b),iris=framePoint(frame,ra.u+(rb.u-ra.u)*ballB,(ra.v+(rb.v-ra.v)*ballB)*frame.width);
  const layers=[a,b].map((x,i)=>{
   // Rigid eyeball: the observed iris centre follows that anchor, scale and
   // roll follow the eye corners, so the iris stays round under the lid.
   const scale=frame.width/x.frame.width,angle=Math.atan2(frame.x.y,frame.x.x)-Math.atan2(x.frame.x.y,x.frame.x.x);
   const c=Math.cos(angle)/scale,s=Math.sin(angle)/scale;
   const inverse=[c,s,x.iris.x-c*iris.x-s*iris.y,-s,c,x.iris.y+s*iris.x-c*iris.y];
   return {lid:i?lidB:1-lidB,ball:i?ballB:1-ballB,openness:x.openness,frame:x.frame,polygon:x.polygon,inverse,scale};
  });
  // A nearly closed slit (mean visible height under 5 px) lies in the lid's
  // shadow: synthesized attenuation, never applied to an open endpoint eye.
  const shade=.3+.7*smoothstep(1,5,openFraction*m.height*REFERENCE_EYE_DISTANCE/eyeDistance(target));
  return {id:eye?'eye-right':'eye-left',kind:'eye',contour:m.contour,bounds:m.bounds,feather:featherOf(m),t,
   mix:opacity>=.999?t:null,opacity,frame,openFraction,layers,shade};
 };
 // Static per-source data shared by every frame (and keying the pixel cache).
 const statics=Object.freeze({sources,mouth:mouth.map(x=>x&&{reliability:x.reliability,frame:x.frame,polygon:x.polygon})});
 return {
  analysis:{mouth:mouth.map(x=>x&&{height:x.height,reliability:x.reliability}),
   eyes:eyes.map(pair=>pair.map(x=>x&&{aperture:x.aperture,blink:x.blink,openness:x.openness}))},
  sample(progress,target){
   if(!Number.isFinite(progress)||!Array.isArray(target)||target.length<478||!target.slice(0,478).every(finite))return null;
   const t=clamp01(progress),regions=[mouthLayer(t,target),eyeLayer(t,target,0),eyeLayer(t,target,1)].filter(Boolean);
   return {t,regions,statics};
  }
 };
}

// Visibility regions replaced by a layer keep the plain identity blend under
// it; the old reliability floor no longer selects a stretched source there.
export function cavityHandledVisibility(visibility,layer){
 if(!visibility||!layer?.regions?.length)return visibility;
 const mixes=new Map(layer.regions.filter(r=>Number.isFinite(r.mix)).map(r=>[r.id,r.mix]));
 return {...visibility,regions:visibility.regions.map(r=>mixes.has(r.id)?{...r,textureMix:mixes.get(r.id)}:r)};
}

// ---- pixels -------------------------------------------------------------
const LINEAR=Float32Array.from({length:256},(_,i)=>{const c=i/255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4});
const SRGB=Uint8ClampedArray.from({length:4097},(_,i)=>{const c=i/4096;return 255*(c<=.0031308?c*12.92:1.055*c**(1/2.4)-.055)});
const toLinear=v=>LINEAR[Math.max(0,Math.min(255,Math.round(v)))];
const toByte=v=>SRGB[Math.max(0,Math.min(4096,Math.round(v*4096)))];
function sampler(image,canonical){
 const {width,height,data}=image,sx=width/canonical,sy=height/canonical,out=new Float32Array(3);
 // Bilinear sRGB sample at a canonical position (pixel centres at +.5).
 return (x,y)=>{
  const fx=Math.max(0,Math.min(width-1,x*sx-.5)),fy=Math.max(0,Math.min(height-1,y*sy-.5));
  const x0=Math.floor(fx),y0=Math.floor(fy),x1=Math.min(width-1,x0+1),y1=Math.min(height-1,y0+1),ax=fx-x0,ay=fy-y0;
  const i00=(y0*width+x0)*4,i10=(y0*width+x1)*4,i01=(y1*width+x0)*4,i11=(y1*width+x1)*4;
  for(let c=0;c<3;c++)out[c]=(data[i00+c]*(1-ax)+data[i10+c]*ax)*(1-ay)+(data[i01+c]*(1-ax)+data[i11+c]*ax)*ay;
  return out;
 };
}
// Bright, weakly saturated pixels are teeth; lips, gums and tongue are not.
export function teethLikeness(r,g,b){
 const max=Math.max(r,g,b),min=Math.min(r,g,b),luma=.299*r+.587*g+.114*b,saturation=max>0?(max-min)/max:0;
 return smoothstep(110,160,luma)*(1-smoothstep(.28,.42,saturation));
}
// Even-odd inside test with a one-pixel soft border.
function coverage(polygon,x,y,feather=1){
 const p=polygon.points,n=p.length;let inside=false,distance=Infinity;
 for(let i=0,j=n-1;i<n;j=i++){
  const a=p[j],b=p[i];
  if((a.y>y)!==(b.y>y)&&x<(b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x)inside=!inside;
  const dx=b.x-a.x,dy=b.y-a.y,l=dx*dx+dy*dy,h=l?clamp01(((x-a.x)*dx+(y-a.y)*dy)/l):0;
  distance=Math.min(distance,Math.hypot(x-a.x-h*dx,y-a.y-h*dy));
 }
 return inside?clamp01(.5+distance/feather):0;
}
const apply=(m,x,y)=>[m[0]*x+m[1]*y+m[2],m[3]*x+m[4]*y+m[5]];

// Pixel statistics of an observed open mouth, in its own opening frame:
// dark background colour, incisal edges in the centre, and which part of the
// upper half is empty space below the upper teeth (see-through).
function analyzeMouth(m,sample){
 const f=m.frame,columns=Math.max(8,Math.round(f.width)),depth=[],dark=[];
 let rows=0;
 for(let k=0;k<=columns;k++){const u=k/columns,top=contourAt(f.upper,u),bottom=contourAt(f.lower,u);depth.push([top,bottom]);rows=Math.max(rows,Math.ceil(bottom-top)+1)}
 const behind=new Float32Array((columns+1)*rows),teeth=new Float32Array((columns+1)*rows);
 for(let k=0;k<=columns;k++){
  const [top,bottom]=depth[k],middle=(top+bottom)/2;let seen=0;
  for(let d=0;d<rows&&top+d<=bottom;d++){
   const p=framePoint(f,k/columns,top+d+.5),c=sample(p.x,p.y),tau=teethLikeness(c[0],c[1],c[2]);
   teeth[d*(columns+1)+k]=tau;dark.push([.299*c[0]+.587*c[1]+.114*c[2],toLinear(c[0]),toLinear(c[1]),toLinear(c[2])]);
   // Only the space below the upper teeth is empty: lip shadow, gums and
   // interdental gaps above the edge stay opaque.
   if(top+d<=middle){behind[d*(columns+1)+k]=seen*(1-tau);seen=Math.max(seen,tau)}
  }
 }
 // Incisal edges: centre columns (±18 % of the width), scanned from each lip.
 const centre=[],from=Math.round(columns*.32),to=Math.round(columns*.68);
 for(let d=0;d<rows;d++){let s=0,n=0;for(let k=from;k<=to;k++){const [top,bottom]=depth[k];if(top+d<=bottom){s+=teeth[d*(columns+1)+k];n++}}centre.push(n?s/n:-1)}
 const scan=order=>{let started=-1,last=-1;for(const d of order){const v=centre[d];if(v<0)break;if(started<0){if(v>.5)started=d}else if(v<.35)break;if(started>=0)last=d}return started>=0?last+.5:null};
 const span=depth.slice(from,to+1).reduce((s,[a,b])=>Math.max(s,b-a),0),limit=Math.max(1,Math.ceil(span*.5));
 const upperEdge=scan([...Array(Math.min(rows,limit)).keys()]);
 // Lower edge: heights above the lower lip, using the centre column span.
 const heights=[];for(let h=0;h<limit;h++){let s=0,n=0;for(let k=from;k<=to;k++){const [top,bottom]=depth[k],d=Math.floor(bottom-top-h);if(d>=0&&d<rows){s+=teeth[d*(columns+1)+k];n++}}heights.push(n?s/n:-1)}
 let started=-1,lowerEdge=null;for(let h=0;h<heights.length;h++){const v=heights[h];if(v<0)break;if(started<0){if(v>.5)started=h}else if(v<.35)break;if(started>=0)lowerEdge=h+.5}
 dark.sort((p,q)=>p[0]-q[0]);const darkest=dark.slice(0,Math.max(1,Math.round(dark.length*.08)));
 const colour=darkest.length>=4?[1,2,3].map(c=>darkest.reduce((s,p)=>s+p[c],0)/darkest.length):null;
 const seeThrough=(u,d)=>{const k=Math.round(u*columns),r=Math.floor(d);return k>=0&&k<=columns&&r>=0&&r<rows?behind[r*(columns+1)+k]:0};
 return {dark:colour,upperEdge,lowerEdge,seeThrough};
}

// Renders target-space patches (straight-alpha RGBA) for every layer region.
// Images are {width,height,data} RGBA copies of the two prepared portraits.
export function renderCavityLayer(layer,images,size,{canonical=768,cache=null}={}){
 if(!layer?.regions?.length||!Array.isArray(images)||images.length!==2||!images.every(i=>i?.data&&i.width>0&&i.height>0)||
  !(size>0))return [];
 const samplers=images.map(image=>sampler(image,canonical)),q=size/canonical,patches=[];
 for(const region of layer.regions){
  const patch=region.kind==='mouth'?mouthPatch(region,layer,samplers,q,cache):region.kind==='eye'?eyePatch(region,samplers,q):null;
  if(patch)patches.push(patch);
 }
 return patches;
}
function patchBox(region,q){
 const b=region.bounds,x0=Math.max(0,Math.floor(b.minX*q)),y0=Math.max(0,Math.floor(b.minY*q));
 const x1=Math.ceil(b.maxX*q),y1=Math.ceil(b.maxY*q);
 return x1>x0&&y1>y0?{x:x0,y:y0,width:x1-x0+1,height:y1-y0+1}:null;
}
// Per-source statistics do not depend on t: computed once per image pair.
export function mouthStatistics(layer,samplers,cache=null){
 const statics=layer.statics,known=cache?.get?.(statics);if(known)return known;
 const stats=statics.mouth.map((m,i)=>m&&m.reliability>0?analyzeMouth(m,samplers[i]):null);
 cache?.set?.(statics,stats);return stats;
}
function mouthPatch(region,layer,samplers,q,cache){
 const box=patchBox(region,q);if(!box)return null;
 const stats=mouthStatistics(layer,samplers,cache),t=region.t,f=region.frame;
 // Dark background: observed darkest interior of the open source(s).
 const darks=stats.map((s,i)=>s?.dark?{c:s.dark,w:region.layers[i].weight+1e-6}:null).filter(Boolean);
 const dark=darks.length?[0,1,2].map(c=>darks.reduce((s,d)=>s+d.c[c]*d.w,0)/darks.reduce((s,d)=>s+d.w,0)):DEFAULT_DARK.map(toLinear);
 // Two open mouths: incisal edges travel together, so the switch is aligned.
 const shift=[[0,0],[0,0]];
 if(FIX_INCISOR_SWITCH&&stats.every(Boolean)){
  const s=region.layers.map(l=>l.scale),limit=.12*f.width;
  ['upperEdge','lowerEdge'].forEach((edge,k)=>{
   if(stats.some(x=>x[edge]===null))return;
   const delta=Math.max(-limit,Math.min(limit,s[1]*stats[1][edge]-s[0]*stats[0][edge]));
   shift[0][k]=t*delta;shift[1][k]=-(1-t)*delta;
  });
 }
 const data=new Uint8ClampedArray(box.width*box.height*4),colour=new Float32Array(3),back=new Float32Array(3);
 const upper=new Float32Array(3),lower=new Float32Array(3),own=[new Float32Array(4),new Float32Array(4)];
 const active=region.layers.map((l,i)=>({...l,i,amount:l.weight*l.gate})).filter(l=>l.gate>0&&l.reliability>0&&stats[l.i]);
 const interior=active.reduce((s,l)=>s+l.amount,0),hidden=clamp01(1-region.layers.reduce((s,l)=>s+l.weight*l.gate,0));
 let any=false;
 for(let y=0;y<box.height;y++)for(let x=0;x<box.width;x++){
  const px=(box.x+x+.5)/q,py=(box.y+y+.5)/q,alpha=openingMaskAlpha(region,{x:px,y:py});if(alpha<=0)continue;
  const o=(y*box.width+x)*4;any=true;
  if(!FIX_RIGID_TEETH){
   // (a) alone: dark fill over the stretched textures until the lips part.
   data[o]=toByte(dark[0]);data[o+1]=toByte(dark[1]);data[o+2]=toByte(dark[2]);data[o+3]=Math.round(255*alpha*hidden);continue;
  }
  const dx=px-f.o.x,dy=py-f.o.y,u=(dx*f.x.x+dy*f.x.y)/f.width,v=dx*f.y.x+dy*f.y.y;
  const below=v-contourAt(f.upper,u),above=contourAt(f.lower,u)-v;
  // Each source: its upper row hangs from the current upper lip and its lower
  // row rests on the current lower lip, both at the mouth's isotropic scale.
  for(const l of active){
   const g=l.frame,s=samplers[l.i],p=own[l.i],stat=stats[l.i];p[0]=p[1]=p[2]=p[3]=0;
   if(u<=0||u>=1)continue;
   const us=columnIn(g,f,u),top=contourAt(g.upper,us),bottom=contourAt(g.lower,us),middle=(top+bottom)/2;
   // A row moved away from its lip by the incisal alignment keeps its own lip
   // edge above it (wider margin) rather than uncovering a dark sliver.
   const su=shift[l.i][0]/l.scale,sl=shift[l.i][1]/l.scale,du=below/l.scale-su,dl=above/l.scale-sl;
   const cu=top+du<=middle?clamp01(.5+du+LIP_MARGIN+Math.max(0,su)):0,cl=bottom-dl>=middle?clamp01(.5+dl+LIP_MARGIN+Math.max(0,sl)):0;
   let front=0;
   if(cu>0){const q=framePoint(g,us,top+du),c=s(q.x,q.y);front=cu*(1-stat.seeThrough(us,du));for(let k=0;k<3;k++){upper[k]=toLinear(c[k]);p[k]=cu*upper[k]}p[3]=cu}
   if(cl>0){const q=framePoint(g,us,bottom-dl),c=s(q.x,q.y);for(let k=0;k<3;k++){lower[k]=toLinear(c[k]);p[k]=cl*lower[k]+(1-cl)*p[k]}p[3]=cl+(1-cl)*p[3]}
   if(front>0)for(let k=0;k<3;k++)p[k]=front*upper[k]+(1-front)*p[k];
  }
  // Where a source shows nothing (its rows are apart), the other observed
  // interior is the background, without its teeth: a second dentition never
  // shows through. Only what neither covers is the synthesized dark.
  for(let k=0;k<3;k++)colour[k]=dark[k]*(1-interior);
  for(const l of active){
   if(l.amount<=0)continue;const p=own[l.i],other=active.find(m=>m.i!==l.i);
   if(other){
    const r=own[other.i],c0=r[0]+(1-r[3])*dark[0],c1=r[1]+(1-r[3])*dark[1],c2=r[2]+(1-r[3])*dark[2];
    const keep=other.gate*(1-teethLikeness(toByte(c0),toByte(c1),toByte(c2)));
    back[0]=keep*c0+(1-keep)*dark[0];back[1]=keep*c1+(1-keep)*dark[1];back[2]=keep*c2+(1-keep)*dark[2];
   }else{back[0]=dark[0];back[1]=dark[1];back[2]=dark[2]}
   for(let k=0;k<3;k++)colour[k]+=l.amount*(p[k]+(1-p[3])*back[k]);
  }
  // The lip corners hold no rows (zero height): the ordinary blend stays there,
  // including projected pixels just outside the corner axis in a turned view.
  const corner=smoothstep(0,.06,u)*smoothstep(0,.06,1-u);
  data[o]=toByte(colour[0]);data[o+1]=toByte(colour[1]);data[o+2]=toByte(colour[2]);data[o+3]=Math.round(255*alpha*region.opacity*corner);
 }
 return any?{id:region.id,...box,data}:null;
}
function eyePatch(region,samplers,q){
 const box=patchBox(region,q);if(!box)return null;
 const f=region.frame,open=region.openFraction,data=new Uint8ClampedArray(box.width*box.height*4),colour=new Float32Array(3),band=new Float32Array(3);
 let any=false;
 for(let y=0;y<box.height;y++)for(let x=0;x<box.width;x++){
  const px=(box.x+x+.5)/q,py=(box.y+y+.5)/q,alpha=openingMaskAlpha(region,{x:px,y:py});if(alpha<=0)continue;
  const dx=px-f.o.x,dy=py-f.o.y,u=(dx*f.x.x+dy*f.x.y)/f.width,v=dx*f.y.x+dy*f.y.y;
  const top=contourAt(f.upper,u),bottom=contourAt(f.lower,u),span=bottom-top;if(!(span>1e-6))continue;
  // The upper lid descends: lid skin above the line, eyeball below it.
  const line=bottom-open*span,lid=clamp01(.5+(line-v)*q/.7),shade=region.shade;
  const ballV=clamp01((v-line)/Math.max(1e-6,bottom-line));
  colour[0]=colour[1]=colour[2]=0;
  for(let i=0;i<2;i++){
   const l=region.layers[i],s=samplers[i],g=l.frame,us=columnIn(g,f,u);
   const gTop=contourAt(g.upper,us),gBottom=contourAt(g.lower,us),gLine=gBottom-l.openness*(gBottom-gTop);
   if(lid>0&&l.lid>0){
    // Lid surface: the source's lid edge (lashes) sits on the current lid
    // line and its lid skin above it, at the eye's isotropic scale.
    const p=framePoint(g,us,gLine-(line-v)/l.scale),c=s(p.x,p.y);
    for(let k=0;k<3;k++)colour[k]+=lid*l.lid*toLinear(c[k]);
   }
   if(lid<1&&l.ball>0){
    const p=framePoint(g,us,gLine+ballV*(gBottom-gLine)),cb=s(p.x,p.y);for(let k=0;k<3;k++)band[k]=toLinear(cb[k]);
    const [rx,ry]=apply(l.inverse,px,py),rdx=rx-g.o.x,rdy=ry-g.o.y,ru=(rdx*g.x.x+rdy*g.x.y)/g.width,rv=rdx*g.y.x+rdy*g.y.y;
    const rTop=contourAt(g.upper,ru),rBottom=contourAt(g.lower,ru),rLine=rBottom-l.openness*(rBottom-rTop);
    // Rigid sample only where the source shows its own eyeball there.
    const rigid=ru>0&&ru<1?coverage(l.polygon,rx,ry)*clamp01(.5+rv-rLine):0;
    if(rigid>0){const c=s(rx,ry);for(let k=0;k<3;k++)band[k]=rigid*toLinear(c[k])+(1-rigid)*band[k]}
    for(let k=0;k<3;k++)colour[k]+=(1-lid)*l.ball*shade*band[k];
   }
  }
  const o=(y*box.width+x)*4;any=true;
  data[o]=toByte(colour[0]);data[o+1]=toByte(colour[1]);data[o+2]=toByte(colour[2]);data[o+3]=Math.round(255*alpha*region.opacity);
 }
 return any?{id:region.id,...box,data}:null;
}

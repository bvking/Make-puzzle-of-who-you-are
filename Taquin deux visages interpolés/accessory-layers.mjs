// Separate layers for what is not skin: accessories (MediaPipe Selfie
// Multiclass class 5: glasses, piercings, earrings) and hair inside the face
// oval (class 1: fringe). Canvas-independent; all geometry in output pixels.
//
// Each prepared portrait gets two RGBA textures:
//  aux  = clean colour (pixels under a layer filled by push-pull) + accessory alpha
//  mask = hair-layer alpha, synthesized weight, observed-first weight, 255
// A layer is opaque (alpha 1) wherever a pixel was synthesized, so the
// composite "clean base + layers at their owner's end" returns the prepared
// portrait exactly (ownerEndComposite). Synthesized pixels are only seen while
// a layer is fading or has moved off them; the shader can flag them.

// Glasses/piercings: rigid similarity, own short opacity window.
export const FIX_ACCESSORY_LAYER=true;
// Hair inside the oval: own opacity window, forehead skin completed below.
export const FIX_FRINGE_LAYER=true;
// Base colour weight of a synthesized texel is (1 − OBSERVED_FIRST) times
// that of an observed one: the other person's real skin shows under a
// fading layer rather than the fill. Output alpha is unchanged.
export const OBSERVED_FIRST=.9;
// That weight reaches full strength this far (px at 768) inside a hole.
export const OBSERVED_DEPTH=12;
export const ACCESSORY_WINDOW=Object.freeze({start:.35,end:.65});
export const FRINGE_WINDOW=Object.freeze({start:.3,end:.7});
export const MAX_LAYER_GROUPS=4;
// The task contract: glasses follow the eye corners, not the deformable mesh.
export const EYE_CORNERS=Object.freeze([33,133,362,263]);
const NOSE_ANCHORS=[1,2,4,5,6,19,94,97,98,168,195,197,326,327];
// Class-5 confidence: core of an accessory, and the faint halo where a dark or
// bright thin structure may still join it. Eyebrows and hair stay near 0.02.
export const ACCESSORY_CORE_CONFIDENCE=.35;
export const ACCESSORY_HALO_CONFIDENCE=.05;
// Class-1 confidence where hair (fringe strands included) starts.
export const HAIR_SEED_CONFIDENCE=.15;
// Hair support (px at 768): synthesized to 3.5, layer opaque to 4, zero at 5.5.
// Wider than for accessories so faint strand tips leave no outline in the base.
const HAIR_SUPPORT=3.5,HAIR_OPAQUE=4,HAIR_FEATHER=5.5;

const clamp=(value,low,high)=>Math.max(low,Math.min(high,value));
const smoothstep=(e0,e1,x)=>{const t=clamp((x-e0)/(e1-e0),0,1);return t*t*(3-2*t)};

/** Opacity of a layer owned by 'A' or 'B': exactly 1 at its owner's end, exactly 0 at the other. */
export function layerOpacity(t,owner,window){
 if(owner!=='A'&&owner!=='B')throw new TypeError('Layer owner must be A or B.');
 if(!(window&&window.start>=0&&window.end<=1&&window.start<window.end))throw new RangeError('Invalid opacity window.');
 const w=t<=0?0:t>=1?1:smoothstep(window.start,window.end,t);
 return owner==='A'?1-w:w;
}

/** Least-squares similarity dst ≈ S(src): x'=a·x−b·y+tx, y'=b·x+a·y+ty. Exact identity for src = dst. */
export function fitSimilarity(src,dst){
 if(!Array.isArray(src)||!Array.isArray(dst)||src.length!==dst.length||src.length<2)return null;
 if(src.some(p=>!p||!Number.isFinite(p.x)||!Number.isFinite(p.y))||dst.some(p=>!p||!Number.isFinite(p.x)||!Number.isFinite(p.y)))return null;
 const n=src.length;let sx=0,sy=0,dx=0,dy=0;
 for(let i=0;i<n;i++){sx+=src[i].x/n;sy+=src[i].y/n;dx+=dst[i].x/n;dy+=dst[i].y/n}
 let num1=0,num2=0,den=0;
 for(let i=0;i<n;i++){
  const px=src[i].x-sx,py=src[i].y-sy,qx=dst[i].x-dx,qy=dst[i].y-dy;
  num1+=px*qx+py*qy;num2+=px*qy-py*qx;den+=px*px+py*py;
 }
 if(!(den>1e-12)||![num1,num2].every(Number.isFinite))return null;
 const a=num1/den,b=num2/den;
 return {a,b,tx:dx-(a*sx-b*sy),ty:dy-(b*sx+a*sy)};
}
export function applySimilarity(m,p){return {x:m.a*p.x-m.b*p.y+m.tx,y:m.b*p.x+m.a*p.y+m.ty}}
export function invertSimilarity(m){
 const s=m.a*m.a+m.b*m.b;if(!(s>1e-12))return null;
 const a=m.a/s,b=-m.b/s;
 return {a,b,tx:-(a*m.tx-b*m.ty),ty:-(b*m.tx+a*m.ty)};
}

function planeSampler(plane,planeWidth,planeHeight,width,height){
 if(!plane||plane.length!==planeWidth*planeHeight)return null;
 if(planeWidth===width&&planeHeight===height)return i=>clamp(Number.isFinite(plane[i])?plane[i]:0,0,1);
 return i=>{
  const x=i%width,y=(i-x)/width;
  const mx=clamp((x+.5)*planeWidth/width-.5,0,planeWidth-1),my=clamp((y+.5)*planeHeight/height-.5,0,planeHeight-1);
  const x0=Math.floor(mx),y0=Math.floor(my),x1=Math.min(planeWidth-1,x0+1),y1=Math.min(planeHeight-1,y0+1),fx=mx-x0,fy=my-y0;
  const v=(1-fy)*((1-fx)*plane[y0*planeWidth+x0]+fx*plane[y0*planeWidth+x1])+fy*((1-fx)*plane[y1*planeWidth+x0]+fx*plane[y1*planeWidth+x1]);
  return clamp(Number.isFinite(v)?v:0,0,1);
 };
}

// Two-pass chamfer distance (1, √2) to the nearest pixel where seed is set.
export function distanceTo(seed,width,height){
 const far=1e9,d=new Float32Array(seed.length),diagonal=Math.SQRT2;
 for(let i=0;i<seed.length;i++)d[i]=seed[i]?0:far;
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const i=y*width+x;let v=d[i];if(!v)continue;
  if(x)v=Math.min(v,d[i-1]+1);
  if(y){v=Math.min(v,d[i-width]+1);if(x)v=Math.min(v,d[i-width-1]+diagonal);if(x+1<width)v=Math.min(v,d[i-width+1]+diagonal)}
  d[i]=v;
 }
 for(let y=height-1;y>=0;y--)for(let x=width-1;x>=0;x--){
  const i=y*width+x;let v=d[i];if(!v)continue;
  if(x+1<width)v=Math.min(v,d[i+1]+1);
  if(y+1<height){v=Math.min(v,d[i+width]+1);if(x+1<width)v=Math.min(v,d[i+width+1]+diagonal);if(x)v=Math.min(v,d[i+width-1]+diagonal)}
  d[i]=v;
 }
 return d;
}

function polygonMask(points,width,height){
 const result=new Uint8Array(width*height);
 const startY=clamp(Math.floor(Math.min(...points.map(p=>p.y))),0,height),endY=clamp(Math.ceil(Math.max(...points.map(p=>p.y))),0,height);
 for(let y=startY;y<endY;y++){
  const sampleY=y+.5,crossings=[];
  for(let i=0;i<points.length;i++){const p=points[i],q=points[(i+1)%points.length];if((p.y>sampleY)!==(q.y>sampleY))crossings.push(p.x+(sampleY-p.y)*(q.x-p.x)/(q.y-p.y))}
  crossings.sort((a,b)=>a-b);
  for(let i=0;i+1<crossings.length;i+=2)result.fill(1,y*width+clamp(Math.ceil(crossings[i]-.5),0,width),y*width+clamp(Math.ceil(crossings[i+1]-.5),0,width));
 }
 return result;
}

function components(binary,width,height,minimum){
 const label=new Int32Array(binary.length).fill(-1),queue=new Int32Array(binary.length),found=[];
 for(let start=0;start<binary.length;start++){
  if(!binary[start]||label[start]>=0)continue;
  const id=found.length;let read=0,write=0,sx=0,sy=0,x0=width,y0=height,x1=-1,y1=-1;
  label[start]=id;queue[write++]=start;
  while(read<write){
   const at=queue[read++],x=at%width,y=(at-x)/width;
   sx+=x;sy+=y;x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);
   for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
    if((!dx&&!dy)||x+dx<0||x+dx>=width||y+dy<0||y+dy>=height)continue;
    const next=at+dy*width+dx;if(binary[next]&&label[next]<0){label[next]=id;queue[write++]=next}
   }
  }
  found.push({id,pixels:write,centroid:{x:sx/write,y:sy/write},box:[x0,y0,x1+1,y1+1],kept:write>=minimum});
 }
 return {label,found};
}

/**
 * Push-pull fill (Gortler et al. 1996): RGB colours where weight=1 are known,
 * everything else is filled from a weighted image pyramid. Returns Float32 RGB.
 */
export function pushPullFill(rgba,width,height,known){
 const levels=[];let w=width,h=height;
 let color=new Float32Array(w*h*3),weight=new Float32Array(w*h);
 for(let i=0;i<w*h;i++){const k=clamp(known[i],0,1);weight[i]=k;for(let c=0;c<3;c++)color[i*3+c]=rgba[i*4+c]*k}
 levels.push({w,h,color,weight});
 while(w>1||h>1){
  const nw=Math.max(1,Math.ceil(w/2)),nh=Math.max(1,Math.ceil(h/2)),nc=new Float32Array(nw*nh*3),nwt=new Float32Array(nw*nh);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
   const i=y*w+x,j=(y>>1)*nw+(x>>1);nwt[j]+=weight[i];for(let c=0;c<3;c++)nc[j*3+c]+=color[i*3+c];
  }
  // Keep premultiplied sums but saturate the weight at 1 (fully known).
  for(let j=0;j<nw*nh;j++){const s=nwt[j];if(s>1){for(let c=0;c<3;c++)nc[j*3+c]/=s;nwt[j]=1}}
  w=nw;h=nh;color=nc;weight=nwt;levels.push({w,h,color,weight});
 }
 for(let k=levels.length-2;k>=0;k--){
  const fine=levels[k],coarse=levels[k+1];
  for(let y=0;y<fine.h;y++)for(let x=0;x<fine.w;x++){
   const i=y*fine.w+x,missing=1-fine.weight[i];if(missing<=0)continue;
   // Bilinear upsampling of the coarse premultiplied level.
   const cx=clamp((x+.5)/2-.5,0,coarse.w-1),cy=clamp((y+.5)/2-.5,0,coarse.h-1),x0=Math.floor(cx),y0=Math.floor(cy),
    x1=Math.min(coarse.w-1,x0+1),y1=Math.min(coarse.h-1,y0+1),fx=cx-x0,fy=cy-y0,
    w00=(1-fx)*(1-fy),w10=fx*(1-fy),w01=(1-fx)*fy,w11=fx*fy,
    a=y0*coarse.w+x0,b=y0*coarse.w+x1,c=y1*coarse.w+x0,d=y1*coarse.w+x1;
   const cw=coarse.weight[a]*w00+coarse.weight[b]*w10+coarse.weight[c]*w01+coarse.weight[d]*w11;
   fine.weight[i]+=missing*cw;
   for(let ch=0;ch<3;ch++)fine.color[i*3+ch]+=missing*(coarse.color[a*3+ch]*w00+coarse.color[b*3+ch]*w10+coarse.color[c*3+ch]*w01+coarse.color[d*3+ch]*w11);
  }
 }
 const out=new Float32Array(width*height*3),base=levels[0];
 for(let i=0;i<width*height;i++){const s=base.weight[i]>1e-6?base.weight[i]:1;for(let c=0;c<3;c++)out[i*3+c]=base.color[i*3+c]/s}
 return out;
}

function eyeBand(points){
 const centre=(i,j)=>({x:(points[i].x+points[j].x)/2,y:(points[i].y+points[j].y)/2});
 const left=centre(33,133),right=centre(362,263),iod=Math.hypot(right.x-left.x,right.y-left.y);
 const xs=EYE_CORNERS.map(id=>points[id].x),ys=EYE_CORNERS.map(id=>points[id].y);
 return {iod,box:[Math.min(...xs)-.45*iod,Math.min(...ys)-.4*iod,Math.max(...xs)+.45*iod,Math.max(...ys)+.45*iod]};
}
const boxesOverlap=(a,b)=>a[0]<b[2]&&b[0]<a[2]&&a[1]<b[3]&&b[1]<a[3];
// Median luma of 7×7 patches on both cheeks (MediaPipe 50, 101, 280, 330).
const CHEEK_LANDMARKS=[50,101,280,330];
function cheekLuma(rgba,width,height,points){
 const values=[];
 for(const id of CHEEK_LANDMARKS){
  const p=points[id];if(!p)continue;
  for(let y=Math.round(p.y)-3;y<=Math.round(p.y)+3;y++)for(let x=Math.round(p.x)-3;x<=Math.round(p.x)+3;x++){
   if(x<0||y<0||x>=width||y>=height)continue;const i=y*width+x;values.push(.299*rgba[i*4]+.587*rgba[i*4+1]+.114*rgba[i*4+2]);
  }
 }
 if(!values.length)return 0;values.sort((a,b)=>a-b);return values[values.length>>1];
}

/**
 * Per prepared portrait: accessory groups (rigid layers), in-oval hair layer
 * and the clean base under them. Inputs: prepared opaque RGBA, landmark
 * pixels (478), face-oval ids, matte alpha (Uint8, 0–255) and the kept
 * segmentation planes {width,height,hair,accessories} or {category}.
 */
export function prepareAccessoryLayers({rgba,width,height,points,faceOval,matteAlpha,segmentation,
 accessory=FIX_ACCESSORY_LAYER,fringe=FIX_FRINGE_LAYER}){
 if(!rgba||rgba.length!==width*height*4||!Array.isArray(points)||points.length<468||!Array.isArray(faceOval)||faceOval.length<3)return null;
 if(!segmentation||!matteAlpha||matteAlpha.length!==width*height)return null;
 const count=width*height,started=Date.now();
 let hairAt=null,accessoryAt=null;
 if(segmentation.category){
  const category=segmentation.category,sample=planeSampler(Float32Array.from(category,v=>v),segmentation.width,segmentation.height,width,height);
  if(!sample)return null;
  hairAt=i=>Math.abs(sample(i)-1)<.5?1:0;accessoryAt=i=>Math.abs(sample(i)-5)<.5?1:0;
 }else{
  hairAt=planeSampler(segmentation.hair,segmentation.width,segmentation.height,width,height);
  accessoryAt=planeSampler(segmentation.accessories,segmentation.width,segmentation.height,width,height);
 }
 if(!hairAt||!accessoryAt)return null;
 const {iod,box:band}=eyeBand(points);
 if(!(iod>4))return null;

 // ---- accessories: class 5 core, connected components, rigid groups ----
 const core=new Uint8Array(count),confidence=new Float32Array(count);
 if(accessory)for(let i=0;i<count;i++){confidence[i]=matteAlpha[i]>0?accessoryAt(i):0;core[i]=confidence[i]>=ACCESSORY_CORE_CONFIDENCE?1:0}
 const minimum=Math.max(12,Math.round(count*2e-5));
 const {label,found}=components(core,width,height,minimum);
 const kept=found.filter(c=>c.kept);
 // A frame is a large structure across the eye band; earrings near it are not.
 const inBand=p=>p.x>=band[0]&&p.x<=band[2]&&p.y>=band[1]&&p.y<=band[3];
 const glasses=kept.filter(c=>boxesOverlap(c.box,band)&&(c.pixels>=.02*iod*iod||inBand(c.centroid)&&c.pixels>=.004*iod*iod));
 const others=kept.filter(c=>!glasses.includes(c)).sort((a,b)=>b.pixels-a.pixels);
 const candidates=[...new Set([...faceOval,...NOSE_ANCHORS,...EYE_CORNERS])].filter(id=>points[id]);
 let groups=[];
 if(glasses.length)groups.push({kind:'glasses',parts:glasses,anchors:EYE_CORNERS.slice()});
 for(const part of others){
  const nose=Math.hypot(points[2].x-part.centroid.x,points[2].y-part.centroid.y)<.45*iod;
  if(nose){const piercing=groups.find(g=>g.kind==='piercing');if(piercing){piercing.parts.push(part);continue}}
  const nearest=candidates.map(id=>({id,d:Math.hypot(points[id].x-part.centroid.x,points[id].y-part.centroid.y)})).sort((a,b)=>a.d-b.d).slice(0,6);
  groups.push({kind:nose?'piercing':'accessory',parts:[part],anchors:nose?NOSE_ANCHORS.slice():nearest.map(n=>n.id)});
 }
 // px at 768: refine 4 px, fill to 2–2.5 px around the refined core, layer opaque to 2.5 px, zero at 4 px.
 const REFINE=4,SUPPORT=2,OPAQUE=2.5,FEATHER=4;
 const MARGIN=REFINE+FEATHER+1,groupBox=(g,margin=MARGIN)=>{const b=[width,height,0,0];for(const p of g.parts){b[0]=Math.min(b[0],p.box[0]);b[1]=Math.min(b[1],p.box[1]);b[2]=Math.max(b[2],p.box[2]);b[3]=Math.max(b[3],p.box[3])}
  return [Math.max(0,b[0]-margin),Math.max(0,b[1]-margin),Math.min(width,b[2]+margin),Math.min(height,b[3]+margin)]};
 // Groups are separated by their source boxes in the shader: merge overlaps.
 for(let merged=true;merged;){
  merged=false;
  for(let i=0;i<groups.length&&!merged;i++)for(let j=i+1;j<groups.length&&!merged;j++)if(boxesOverlap(groupBox(groups[i]),groupBox(groups[j]))){
   groups[i]={...groups[i],parts:groups[i].parts.concat(groups[j].parts)};groups.splice(j,1);merged=true;
  }
 }
 const droppedGroups=Math.max(0,groups.length-MAX_LAYER_GROUPS);
 groups=groups.slice(0,MAX_LAYER_GROUPS);
 const groupOf=new Int8Array(found.length).fill(-1);groups.forEach((g,index)=>g.parts.forEach(p=>{groupOf[p.id]=index}));
 const seed=new Uint8Array(count);
 for(let i=0;i<count;i++)if(label[i]>=0&&groupOf[label[i]]>=0)seed[i]=1;
 // Class 5 is soft at 256-px model resolution. Thin structure next to the
 // core whose luma is closer to the core's than to the surrounding skin's
 // (dark frame edges, bright metal) joins it, so no frame edge stays in the
 // base, but only where the model still gives it some accessory confidence:
 // eyebrows and hair touching a frame are not absorbed.
 let refinedPixels=0;
 if(groups.length){
  const near=distanceTo(seed,width,height),luma=i=>.299*rgba[i*4]+.587*rgba[i*4+1]+.114*rgba[i*4+2];
  groups.forEach((g,index)=>{
   const box=groupBox(g,REFINE+7),coreLuma=[],ring=[];
   for(let y=box[1];y<box[3];y++)for(let x=box[0];x<box[2];x++){
    const i=y*width+x;if(matteAlpha[i]<255)continue;
    if(seed[i]&&groupOf[label[i]]===index)coreLuma.push(luma(i));else if(near[i]>REFINE+2&&near[i]<=REFINE+6)ring.push(luma(i));
   }
   if(coreLuma.length<8||ring.length<8)return;
   const median=v=>{v.sort((a,b)=>a-b);return v[v.length>>1]},lc=median(coreLuma),lr=median(ring);
   if(Math.abs(lr-lc)<12)return;
   for(let y=box[1];y<box[3];y++)for(let x=box[0];x<box[2];x++){
    const i=y*width+x;
    if(!seed[i]&&near[i]<=REFINE&&matteAlpha[i]>0&&confidence[i]>=ACCESSORY_HALO_CONFIDENCE&&Math.abs(luma(i)-lc)<Math.abs(luma(i)-lr)){seed[i]=2;refinedPixels++}
   }
  });
 }
 const accessoryDistance=groups.length?distanceTo(seed,width,height):null;
 const accessoryAlpha=new Float32Array(count),accessorySynth=new Float32Array(count);
 if(accessoryDistance)for(let i=0;i<count;i++){
  const d=accessoryDistance[i];if(d>=FEATHER)continue;
  accessoryAlpha[i]=d<=OPAQUE?1:1-smoothstep(OPAQUE,FEATHER,d);
  accessorySynth[i]=d<=SUPPORT?1:1-smoothstep(SUPPORT,OPAQUE,d);
 }

 // ---- hair: the fringe inside the oval, with ramps outside it ----
 const ovalPoints=faceOval.map(id=>points[id]);
 const inside=polygonMask(ovalPoints,width,height),away=fringe?distanceTo(inside,width,height):null;
 // Same support as accessories around class 1 ≥ HAIR_SEED_CONFIDENCE, so the
 // faint strand tips are synthesized too and leave no outline in the base.
 // A brow the segmenter labels as hair (under a fringe) stays in the layer:
 // cutting it out leaves a hole where the two schedules meet.
 const hairSeed=new Uint8Array(count);
 for(let i=0;i<count;i++)hairSeed[i]=matteAlpha[i]>0&&hairAt(i)>=HAIR_SEED_CONFIDENCE?1:0;
 const hairDistance=distanceTo(hairSeed,width,height);
 // Hair in the layer follows its own schedule, hair left in the base follows
 // t: where the two meet, a seam appears. Inside the oval all hair is
 // synthesized; outside, the synthesized share fades over rampOut while the
 // layer stays opaque, then the layer itself fades over a second rampOut.
 // The schedule change is a smooth spatial gradient, never a line.
 const hairAlpha=new Float32Array(count),hairSynth=new Float32Array(count),hairSoft=new Float32Array(count);
 const rampOut=.2*iod;
 let hairPixels=0;
 for(let i=0;i<count;i++){
  const d=hairDistance[i];hairSoft[i]=d>=HAIR_FEATHER?0:d<=HAIR_OPAQUE?1:1-smoothstep(HAIR_OPAQUE,HAIR_FEATHER,d);
  if(!fringe)continue;
  const wSynth=inside[i]?1:1-smoothstep(0,rampOut,away[i]),wOut=inside[i]?1:1-smoothstep(rampOut,2*rampOut,away[i]);
  hairSynth[i]=(d<=HAIR_SUPPORT?1:d>=HAIR_OPAQUE?0:1-smoothstep(HAIR_SUPPORT,HAIR_OPAQUE,d))*wSynth;hairAlpha[i]=hairSoft[i]*wOut;
  if(hairSynth[i]>0)hairPixels++;
 }

 // ---- clean base: push-pull from observed skin only ----
 // Dark non-skin pixels next to a hole (eyebrows, lashes, nostrils) would
 // smear into the fill: their weight follows a luma ratio to the cheek skin
 // (small patches around cheek landmarks). Shadowed skin around the eyes
 // (ratio 0.6–0.8) still counts, or the fill turns too bright there.
 const skinLuma=cheekLuma(rgba,width,height,points);
 const luma=i=>.299*rgba[i*4]+.587*rgba[i*4+1]+.114*rgba[i*4+2];
 const known=new Float32Array(count),synthesized=new Float32Array(count);
 let synthesizedPixels=0,accessoryPixels=0;
 for(let i=0;i<count;i++){
  synthesized[i]=Math.max(accessorySynth[i],hairSynth[i]);
  if(synthesized[i]>0)synthesizedPixels++;
  if(accessorySynth[i]>0)accessoryPixels++;
  const skin=skinLuma>0?smoothstep(.4,.65,luma(i)/skinLuma):1;
  known[i]=matteAlpha[i]>=255?(1-accessoryAlpha[i])*(1-hairSoft[i])*(1-synthesized[i])*skin:0;
 }
 const aux=new Uint8Array(count*4),mask=new Uint8Array(count*4);
 const fill=synthesizedPixels?pushPullFill(rgba,width,height,known):null;
 // Observed-first weight: 0 at a hole's edge, rising inward only. The fill,
 // continuous with the owner's skin, meets the outside without a colour
 // step; deeper inside, the other person's observed texels take over.
 const notHole=new Uint8Array(count);for(let i=0;i<count;i++)notHole[i]=synthesized[i]>=.5?0:1;
 const holeDepth=synthesizedPixels?distanceTo(notHole,width,height):null;
 for(let i=0;i<count;i++){
  const s=synthesized[i];
  for(let c=0;c<3;c++)aux[i*4+c]=s>0?Math.round(rgba[i*4+c]*(1-s)+fill[i*3+c]*s):rgba[i*4+c];
  aux[i*4+3]=Math.round(accessoryAlpha[i]*255);
  const observed=holeDepth?s*smoothstep(0,OBSERVED_DEPTH,holeDepth[i]):0;
  mask[i*4]=Math.round(hairAlpha[i]*255);mask[i*4+1]=Math.round(s*255);mask[i*4+2]=Math.round(observed*255);mask[i*4+3]=255;
 }
 return {width,height,aux,mask,iod,
  groups:groups.map(g=>({kind:g.kind,anchors:g.anchors,box:groupBox(g),pixels:g.parts.reduce((s,p)=>s+p.pixels,0)})),
  stats:{accessoryPixels,hairPixels,synthesizedPixels,refinedPixels,droppedGroups,droppedComponents:found.length-groups.reduce((s,g)=>s+g.parts.length,0),ms:Date.now()-started}};
}

/**
 * CPU mirror of the shader at a layer owner's end (identity placement,
 * opacity 1): clean base, then hair (premultiplied), then accessories.
 * Returns RGB bytes; equals the prepared portrait wherever the invariant holds.
 */
export function ownerEndComposite(rgba,layers){
 const {width,height,aux,mask}=layers,out=new Uint8Array(width*height*3);
 for(let i=0;i<width*height;i++){
  const hair=mask[i*4]/255,accessory=aux[i*4+3]/255;
  for(let c=0;c<3;c++){
   let v=aux[i*4+c]/255*(1-hair)+rgba[i*4+c]/255*hair;
   v=v*(1-accessory)+rgba[i*4+c]/255*accessory;
   out[i*3+c]=Math.round(v*255);
  }
 }
 return out;
}

/**
 * Per-frame layer placement. sourcePoints/targetPoints are landmark pixels of
 * the owner and of the morph target at t. Returns, per group, the inverse
 * similarity in normalized uv (target uv → source uv), its source uv box and
 * opacity. At the owner's end the similarity is the identity.
 */
export function accessoryFrame(layers,sourcePoints,targetPoints,t,owner,{size,window=ACCESSORY_WINDOW}={}){
 if(!layers?.groups?.length)return [];
 const opacity=layerOpacity(t,owner,window),scale=size||layers.width;
 return layers.groups.map(group=>{
  const forward=fitSimilarity(group.anchors.map(id=>sourcePoints[id]),group.anchors.map(id=>targetPoints[id]));
  const inverse=forward&&invertSimilarity(forward);
  if(!inverse)return null;
  return {kind:group.kind,forward,inverse:[inverse.a,inverse.b,inverse.tx/scale,inverse.ty/scale],
   box:[group.box[0]/layers.width,group.box[1]/layers.height,group.box[2]/layers.width,group.box[3]/layers.height],opacity};
 }).filter(Boolean);
}

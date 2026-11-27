// Identity texture blend shared by the 2D WebGL, Canvas and Surface 3D renderers
// (prototype « fondu », diagnostic causes C2, C7 and C9). Pure functions only:
// no DOM, no GPU, no stored image. Each behaviour has its own flag so that it can
// be merged or switched off independently; with every flag off the renderers run
// their previous linear-light code unchanged.
//
// FIX_PERCEPTUAL_PACING (C7) — the identity blend is computed in OKLab, whose
//  lightness follows CIE L* closely: dark hair or eyeliner no longer turns grey
//  in the first 5-10 %. Linear light is kept for coverage only (antialiased mesh
//  edges, transparent texels composited on white).
// FIX_TWO_BAND_BLEND (C2, C9) — each source is split into a low band F (masked
//  Gaussian inside the face oval, sigma = 9 % of its eye distance, computed once
//  per photo in source space) and a detail band D = source - F. Both warped
//  sources are re-lit towards the same low band F_w = (1-w)F_A + wF_B, and on
//  plain skin the details are mixed with variance preservation
//  D = ((1-w)D_A + wD_B)/sqrt((1-w)^2 + w^2). At w = 0 or 1 the result is exactly
//  the source: F cancels out. The gain is off on the face contour, in the inner
//  cavities and on structured details, where A and B details are aligned by the
//  landmarks (correlated) and a gain would over-sharpen them.
// FIX_STRUCTURE_SCHEDULE (C2 b) — structured details (brows, eyelid margins with
//  lashes and eyeliner, lip borders) switch over a steeper smoothstep window
//  instead of following t; the low band still follows t, so nothing jumps.
// FIX_DETAIL_KNEE (C2) — the variance-preserving gain is meant for skin grain,
//  whose A and B details are uncorrelated noise. Strong details with no partner
//  (a fringe, a glasses frame, eyeliner, deep wrinkles) would otherwise reach
//  0.71 of their contrast at 50 % instead of 0.5, i.e. a sharper ghost. The extra
//  gain fades as 1/(1+|D|²/τ²), |D| being the mixed OKLab detail: monotone, so it
//  cannot ring, and still exactly 1 at w = 0 or 1. τ = 0.06 separates skin
//  (|D| p90 0.035–0.08 on the public portraits) from fringes, frames and brows
//  (p90 0.12–0.27); measurements in the prototype notes.
export const FIX_PERCEPTUAL_PACING=true;
export const FIX_TWO_BAND_BLEND=true;
export const FIX_STRUCTURE_SCHEDULE=true;
export const FIX_DETAIL_KNEE=true;

export const BAND_SIGMA_IOD=.09;
export const DETAIL_KNEE=.06;
const KNEE=FIX_DETAIL_KNEE?1/(DETAIL_KNEE*DETAIL_KNEE):0;
export const LOW_BAND_SIZE=256;
export const STRUCTURE_WINDOW=Object.freeze([.35,.65]);
// Structured, landmark-tracked details. Iris points are excluded: inside the eye
// opening the cavity weight (opening-visibility.mjs) keeps full control.
export const STRUCTURE_LANDMARKS=Object.freeze([
 70,63,105,66,107,55,65,52,53,46,300,293,334,296,336,285,295,282,283,276,
 33,246,161,160,159,158,157,173,133,7,163,144,145,153,154,155,
 362,398,384,385,386,387,388,466,263,382,381,380,374,373,390,249,
 61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146,
 78,191,80,81,82,13,312,311,310,415,308,95,88,178,87,14,317,402,318,324
]);

const clamp01=value=>value<0?0:value>1?1:value;
export const smoothWindow=(value,[low,high]=STRUCTURE_WINDOW)=>{const x=clamp01((value-low)/(high-low));return x*x*(3-2*x)};

// sRGB (0..1) <-> OKLab. Same constants as the GLSL below (Ottosson 2020).
export const toLinear=c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4;
export const toSrgb=c=>{c=clamp01(c);return c<=.0031308?c*12.92:1.055*c**(1/2.4)-.055};
export function srgbToOklab(r,g,b,out=[0,0,0]){
 const lr=toLinear(r),lg=toLinear(g),lb=toLinear(b);
 const l=Math.cbrt(.4122214708*lr+.5363325363*lg+.0514459929*lb),m=Math.cbrt(.2119034982*lr+.6806995451*lg+.1073969566*lb),s=Math.cbrt(.0883024619*lr+.2817188376*lg+.6299787005*lb);
 out[0]=.2104542553*l+.7936177850*m-.0040720468*s;out[1]=1.9779984951*l-2.4285922050*m+.4505937099*s;out[2]=.0259040371*l+.7827717662*m-.8086757660*s;return out;
}
export function oklabToSrgb(L,a,b,out=[0,0,0]){
 const l=(L+.3963377774*a+.2158037573*b)**3,m=(L-.1055613458*a-.0638541728*b)**3,s=(L-.0894841775*a-1.2914855480*b)**3;
 out[0]=toSrgb(4.0767416621*l-3.3077115913*m+.2309699292*s);out[1]=toSrgb(-1.2684380046*l+2.6097574011*m-.3413193965*s);out[2]=toSrgb(-.0041960863*l-.7034186147*m+1.7076147010*s);return out;
}

// GLSL ES 1.00 (WebGL 1 and 2): the same equations for both GPU renderers.
// blendIdentity(a,b,lowA,lowB,w,detail,cavity) returns sRGB; detail.x is the skin
// gain mask, detail.y the structure mask, cavity the inner opening mask.
export const IDENTITY_BLEND_GLSL=`
uniform float uBands;uniform float uStructure;
vec3 toLinear(vec3 c){vec3 low=c/12.92;vec3 high=pow((c+0.055)/1.055,vec3(2.4));return mix(low,high,step(vec3(0.04045),c));}
vec3 toSrgb(vec3 c){c=clamp(c,vec3(0.0),vec3(1.0));vec3 low=c*12.92;vec3 high=1.055*pow(c,vec3(1.0/2.4))-0.055;return mix(low,high,step(vec3(0.0031308),c));}
vec3 srgbToOklab(vec3 c){vec3 l=toLinear(c);vec3 lms=pow(max(vec3(0.4122214708*l.r+0.5363325363*l.g+0.0514459929*l.b,0.2119034982*l.r+0.6806995451*l.g+0.1073969566*l.b,0.0883024619*l.r+0.2817188376*l.g+0.6299787005*l.b),vec3(0.0)),vec3(1.0/3.0));
 return vec3(0.2104542553*lms.x+0.7936177850*lms.y-0.0040720468*lms.z,1.9779984951*lms.x-2.4285922050*lms.y+0.4505937099*lms.z,0.0259040371*lms.x+0.7827717662*lms.y-0.8086757660*lms.z);}
vec3 oklabToSrgb(vec3 c){vec3 lms=vec3(c.x+0.3963377774*c.y+0.2158037573*c.z,c.x-0.1055613458*c.y-0.0638541728*c.z,c.x-0.0894841775*c.y-1.2914855480*c.z);lms=lms*lms*lms;
 return toSrgb(vec3(4.0767416621*lms.x-3.3077115913*lms.y+0.2309699292*lms.z,-1.2684380046*lms.x+2.6097574011*lms.y-0.3413193965*lms.z,-0.0041960863*lms.x-0.7034186147*lms.y+1.7076147010*lms.z));}
vec3 blendIdentity(vec3 a,vec3 b,vec3 lowA,vec3 lowB,float w,vec2 detail,float cavity){
 if(w<=0.0)return a;if(w>=1.0)return b;
 vec3 la=srgbToOklab(a),lb=srgbToOklab(b);
 if(uBands<0.5)return oklabToSrgb(la*(1.0-w)+lb*w);
 vec3 fa=srgbToOklab(lowA),fb=srgbToOklab(lowB);
 float open=1.0-clamp(cavity,0.0,1.0),structure=clamp(detail.y,0.0,1.0)*open*uStructure;
 float x=clamp((w-${STRUCTURE_WINDOW[0].toFixed(4)})/${(STRUCTURE_WINDOW[1]-STRUCTURE_WINDOW[0]).toFixed(4)},0.0,1.0),wd=mix(w,x*x*(3.0-2.0*x),structure);
 float gain=mix(1.0,inversesqrt((1.0-wd)*(1.0-wd)+wd*wd),clamp(detail.x,0.0,1.0)*open*(1.0-structure));
 vec3 d=(la-fa)*(1.0-wd)+(lb-fb)*wd;
 gain=1.0+(gain-1.0)/(1.0+dot(d,d)*${KNEE.toFixed(4)});
 return oklabToSrgb(fa*(1.0-w)+fb*w+d*gain);
}
`;

// Per-pixel reference of blendIdentity (Canvas fallback, Node tests). Colors are
// 0..1 sRGB triples; returns an sRGB triple in out.
const labA=[0,0,0],labB=[0,0,0],labFA=[0,0,0],labFB=[0,0,0];
export function blendIdentityColor(a,b,lowA,lowB,w,{gain=0,structure=0,cavity=0,bands=FIX_TWO_BAND_BLEND,schedule=FIX_STRUCTURE_SCHEDULE,knee=KNEE}={},out=[0,0,0]){
 if(w<=0){out[0]=a[0];out[1]=a[1];out[2]=a[2];return out}
 if(w>=1){out[0]=b[0];out[1]=b[1];out[2]=b[2];return out}
 srgbToOklab(a[0],a[1],a[2],labA);srgbToOklab(b[0],b[1],b[2],labB);
 if(!bands||!lowA||!lowB)return oklabToSrgb(labA[0]*(1-w)+labB[0]*w,labA[1]*(1-w)+labB[1]*w,labA[2]*(1-w)+labB[2]*w,out);
 srgbToOklab(lowA[0],lowA[1],lowA[2],labFA);srgbToOklab(lowB[0],lowB[1],lowB[2],labFB);
 const open=1-clamp01(cavity),s=clamp01(structure)*open*(schedule?1:0),wd=w+(smoothWindow(w)-w)*s;
 const d=[0,0,0],value=[0,0,0];
 for(let c=0;c<3;c++)d[c]=(labA[c]-labFA[c])*(1-wd)+(labB[c]-labFB[c])*wd;
 const g=1+(1/Math.sqrt((1-wd)*(1-wd)+wd*wd)-1)*clamp01(gain)*open*(1-s)/(1+(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])*knee);
 for(let c=0;c<3;c++)value[c]=labFA[c]*(1-w)+labFB[c]*w+d[c]*g;
 return oklabToSrgb(value[0],value[1],value[2],out);
}

// Canvas fallback: the same equations as blendIdentityColor on RGBA8 buffers, with
// tables instead of per-pixel powers and no per-pixel allocation (about 7x faster).
const LINEAR8=Float64Array.from({length:256},(_,i)=>toLinear(i/255));
const SRGB_STEPS=16384,SRGB8=Uint8ClampedArray.from({length:SRGB_STEPS+1},(_,i)=>Math.round(255*toSrgb(i/SRGB_STEPS)));
const lab8=(data,i,out,o)=>{
 const r=LINEAR8[data[i]],g=LINEAR8[data[i+1]],b=LINEAR8[data[i+2]];
 const l=Math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b),m=Math.cbrt(.2119034982*r+.6806995451*g+.1073969566*b),s=Math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b);
 out[o]=.2104542553*l+.7936177850*m-.0040720468*s;out[o+1]=1.9779984951*l-2.4285922050*m+.4505937099*s;out[o+2]=.0259040371*l+.7827717662*m-.8086757660*s;
};
const store8=(L,A,B,output,i)=>{
 let l=L+.3963377774*A+.2158037573*B,m=L-.1055613458*A-.0638541728*B,s=L-.0894841775*A-1.2914855480*B;l=l*l*l;m=m*m*m;s=s*s*s;
 output[i]=SRGB8[Math.round(clamp01(4.0767416621*l-3.3077115913*m+.2309699292*s)*SRGB_STEPS)];
 output[i+1]=SRGB8[Math.round(clamp01(-1.2684380046*l+2.6097574011*m-.3413193965*s)*SRGB_STEPS)];
 output[i+2]=SRGB8[Math.round(clamp01(-.0041960863*l-.7034186147*m+1.7076147010*s)*SRGB_STEPS)];
};
// RGBA8 buffers, same alpha convention as the legacy blendMorphPixels: weights
// a=alphaA*(1-w), b=alphaB*w; color from the two visible sources only. bands is
// optional {lowA,lowB,detail(Float32 x2 per pixel),cavity(Float32 per pixel)}.
export function blendIdentityPixels(first,second,amount,output,weights=null,bands=null){
 const globalMix=clamp01(amount),q=new Float64Array(12),schedule=FIX_STRUCTURE_SCHEDULE?1:0;
 const lowA=bands?.lowA,lowB=bands?.lowB,detail=bands?.detail,cavity=bands?.cavity,useBands=!!(FIX_TWO_BAND_BLEND&&lowA&&lowB);
 for(let i=0,p=0;i<output.length;i+=4,p++){
  const t=weights?weights[p]:globalMix,a=first[i+3]/255*(1-t),b=second[i+3]/255*t,alpha=a+b;
  output[i+3]=Math.round(alpha*255);
  if(!(alpha>0)){output[i]=output[i+1]=output[i+2]=0;continue}
  const w=b/alpha,v=1-w;
  if(w<=0){output[i]=first[i];output[i+1]=first[i+1];output[i+2]=first[i+2];continue}
  if(w>=1){output[i]=second[i];output[i+1]=second[i+1];output[i+2]=second[i+2];continue}
  lab8(first,i,q,0);lab8(second,i,q,3);
  if(!useBands){store8(q[0]*v+q[3]*w,q[1]*v+q[4]*w,q[2]*v+q[5]*w,output,i);continue}
  lab8(lowA,i,q,6);lab8(lowB,i,q,9);
  const open=1-clamp01(cavity?cavity[p]:0),s=clamp01(detail?detail[p*2+1]:0)*open*schedule,wd=w+(smoothWindow(w)-w)*s,vd=1-wd;
  const d0=(q[0]-q[6])*vd+(q[3]-q[9])*wd,d1=(q[1]-q[7])*vd+(q[4]-q[10])*wd,d2=(q[2]-q[8])*vd+(q[5]-q[11])*wd;
  const g=1+(1/Math.sqrt(vd*vd+wd*wd)-1)*clamp01(detail?detail[p*2]:0)*open*(1-s)/(1+(d0*d0+d1*d1+d2*d2)*KNEE);
  store8(q[6]*v+q[9]*w+d0*g,q[7]*v+q[10]*w+d1*g,q[8]*v+q[11]*w+d2*g,output,i);
 }
 return output;
}

// Eye-centre distance (same eye centres as the morph frames), in point units.
export function interOcularDistance(points){
 const centre=(i,j)=>({x:(points[i].x+points[j].x)/2,y:(points[i].y+points[j].y)/2}),l=centre(33,133),r=centre(362,263);
 return Math.hypot(r.x-l.x,r.y-l.y);
}

// Hard polygon mask at pixel centres (even-odd rule), 1 inside.
export function polygonMask(polygon,width,height){
 const mask=new Float32Array(width*height),n=polygon.length;if(n<3)return mask;
 for(let y=0;y<height;y++){
  const py=y+.5,crossings=[];
  for(let i=0,j=n-1;i<n;j=i++){const a=polygon[j],b=polygon[i];if((a.y>py)!==(b.y>py))crossings.push(a.x+(py-a.y)*(b.x-a.x)/(b.y-a.y))}
  crossings.sort((p,q)=>p-q);
  for(let k=0;k+1<crossings.length;k+=2){const x0=Math.max(0,Math.ceil(crossings[k]-.5)),x1=Math.min(width-1,Math.floor(crossings[k+1]-.5));for(let x=x0;x<=x1;x++)mask[y*width+x]=1}
 }
 return mask;
}

function boxBlur(source,width,height,radius,output,scratch){
 const diameter=radius*2+1;
 for(let y=0;y<height;y++){const row=y*width;let sum=0;for(let x=-radius;x<=radius;x++)sum+=source[row+Math.min(width-1,Math.max(0,x))];
  for(let x=0;x<width;x++){scratch[row+x]=sum/diameter;sum+=source[row+Math.min(width-1,x+radius+1)]-source[row+Math.max(0,x-radius)]}}
 for(let x=0;x<width;x++){let sum=0;for(let y=-radius;y<=radius;y++)sum+=scratch[Math.min(height-1,Math.max(0,y))*width+x];
  for(let y=0;y<height;y++){output[y*width+x]=sum/diameter;sum+=scratch[Math.min(height-1,y+radius+1)*width+x]-scratch[Math.max(0,y-radius)*width+x]}}
 return output;
}
// Three box passes approximate a Gaussian: sigma^2 = radius*(radius+1).
export const gaussianBoxRadius=sigma=>Math.max(1,Math.round((Math.sqrt(4*sigma*sigma+1)-1)/2));

// Low band of one source, in its own image space: masked Gaussian of OKLab inside
// the mask (face oval), so hair and white background cannot bleed into the skin
// lighting. Outside the mask the source itself is returned (no detail there; the
// renderers never apply a gain or a schedule outside the face). RGBA8 output.
export function lowBandPixels(rgba,width,height,{mask,sigma}){
 const count=width*height,radius=gaussianBoxRadius(sigma),lab=[0,0,0],srgb=[0,0,0];
 const channels=[new Float32Array(count),new Float32Array(count),new Float32Array(count),new Float32Array(count)],own=new Float32Array(count*3);
 for(let p=0,i=0;p<count;p++,i+=4){
  srgbToOklab(rgba[i]/255,rgba[i+1]/255,rgba[i+2]/255,lab);const m=mask[p];
  own[p*3]=lab[0];own[p*3+1]=lab[1];own[p*3+2]=lab[2];
  channels[0][p]=lab[0]*m;channels[1][p]=lab[1]*m;channels[2][p]=lab[2]*m;channels[3][p]=m;
 }
 const scratch=new Float32Array(count),temp=new Float32Array(count);
 for(const channel of channels)for(let pass=0;pass<3;pass++){boxBlur(channel,width,height,radius,temp,scratch);channel.set(temp)}
 const out=new Uint8ClampedArray(count*4);
 for(let p=0,i=0;p<count;p++,i+=4){
  const weight=channels[3][p],inside=mask[p]>0&&weight>1e-3;
  if(inside)oklabToSrgb(channels[0][p]/weight,channels[1][p]/weight,channels[2][p]/weight,srgb);
  else oklabToSrgb(own[p*3],own[p*3+1],own[p*3+2],srgb);
  out[i]=Math.round(srgb[0]*255);out[i+1]=Math.round(srgb[1]*255);out[i+2]=Math.round(srgb[2]*255);out[i+3]=255;
 }
 return out;
}

// Per-vertex [skin gain, structure] masks for a mesh whose first landmarkCount
// vertices are MediaPipe landmarks. Face-oval points and every other vertex
// (head rings, frame, mouth recess) get no gain, so the gain fades to zero on
// the face contour across the outermost ring of facial triangles.
export function vertexDetailMask(vertexCount,landmarkCount,faceOval,{structure=STRUCTURE_LANDMARKS}={}){
 const mask=new Float32Array(vertexCount*2),oval=new Set(faceOval),structured=new Set(structure);
 for(let i=0;i<Math.min(vertexCount,landmarkCount);i++){mask[i*2]=oval.has(i)?0:1;mask[i*2+1]=structured.has(i)?1:0}
 return mask;
}

// Software interpolation of per-vertex values over target triangles (Canvas
// fallback): same affine barycentric weights as the GPU. Later triangles win.
export function rasterizeVertexValues(triangles,points,values,channels,width,height){
 const out=new Float32Array(width*height*channels);
 for(const [i0,i1,i2] of triangles){
  const p0=points[i0],p1=points[i1],p2=points[i2];if(!p0||!p1||!p2)continue;
  const det=(p1.x-p0.x)*(p2.y-p0.y)-(p2.x-p0.x)*(p1.y-p0.y);if(!(Math.abs(det)>1e-12))continue;
  const x0=Math.max(0,Math.floor(Math.min(p0.x,p1.x,p2.x))),x1=Math.min(width-1,Math.ceil(Math.max(p0.x,p1.x,p2.x))),y0=Math.max(0,Math.floor(Math.min(p0.y,p1.y,p2.y))),y1=Math.min(height-1,Math.ceil(Math.max(p0.y,p1.y,p2.y)));
  for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
   const px=x+.5,py=y+.5,b1=((px-p0.x)*(p2.y-p0.y)-(p2.x-p0.x)*(py-p0.y))/det,b2=((p1.x-p0.x)*(py-p0.y)-(px-p0.x)*(p1.y-p0.y))/det,b0=1-b1-b2;
   if(b0<-1e-9||b1<-1e-9||b2<-1e-9)continue;
   for(let c=0;c<channels;c++)out[(y*width+x)*channels+c]=b0*values[i0*channels+c]+b1*values[i1*channels+c]+b2*values[i2*channels+c];
  }
 }
 return out;
}

import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createSurface3DRenderer,FIX_UV_HIGHP,FIX_TEXTURE_MIPMAPS} from '../Taquin deux visages interpolés/face-surface3d-renderer.mjs';
import {createFaceSurface3D,ORIENT_FROM_CANONICAL} from '../Taquin deux visages interpolés/face-surface3d.mjs';
import {createFullFaceMorph} from '../Taquin deux visages interpolés/full-face-morph.mjs';
import {canonicalWinding} from '../Taquin deux visages interpolés/canonical-face-template.mjs';

// C14: UV precision, minification filtering and triangle orientation of the 3D
// surface. GPU calls are recorded on a mock context; geometry uses the public
// landmarks of qa/internet-five only.
function mockRenderer({webgl2=false}={}){
 const calls=[],names=['VERTEX_SHADER','FRAGMENT_SHADER','COMPILE_STATUS','LINK_STATUS','TEXTURE0','TEXTURE_2D','TEXTURE_WRAP_S','TEXTURE_WRAP_T','CLAMP_TO_EDGE',
  'TEXTURE_MIN_FILTER','TEXTURE_MAG_FILTER','LINEAR','LINEAR_MIPMAP_LINEAR','RGBA','UNSIGNED_BYTE','UNPACK_FLIP_Y_WEBGL','UNPACK_PREMULTIPLY_ALPHA_WEBGL',
  'UNPACK_COLORSPACE_CONVERSION_WEBGL','NONE','ARRAY_BUFFER','ELEMENT_ARRAY_BUFFER','STATIC_DRAW','DYNAMIC_DRAW','FLOAT','DEPTH_TEST','LESS','CULL_FACE','BLEND','TRIANGLES','UNSIGNED_SHORT'];
 const Context=class{};let id=0;
 const gl=Object.assign(webgl2?Object.create(Context.prototype):{},Object.fromEntries(names.map((name,index)=>[name,index+10])),{NO_ERROR:0,COLOR_BUFFER_BIT:1,DEPTH_BUFFER_BIT:2,
  isContextLost:()=>false,getError:()=>0,getShaderParameter:()=>true,getProgramParameter:()=>true,getShaderInfoLog:()=>'',getProgramInfoLog:()=>'',getUniformLocation:(_p,name)=>name,
  getAttribLocation:(_p,name)=>['aPosition','aNormal','aUvA','aUvB','aMixUv','aCavity'].indexOf(name)});
 for(const method of ['createShader','createProgram','createBuffer','createTexture'])gl[method]=()=>({id:id++});
 for(const method of ['shaderSource','compileShader','deleteShader','attachShader','linkProgram','activeTexture','bindTexture','texParameteri','texImage2D','generateMipmap','pixelStorei',
  'deleteBuffer','deleteTexture','deleteProgram','bindBuffer','bufferData','enableVertexAttribArray','vertexAttribPointer','useProgram','viewport','uniform1i','uniform1f','enable','disable',
  'depthFunc','depthMask','clearColor','clearDepth','clear','drawElements','flush'])gl[method]=(...args)=>calls.push({method,args});
 const drawn=[],canvases=[];
 const factory=()=>{const canvas={width:0,height:0,addEventListener(){},removeEventListener(){},getContext(type){calls.push({method:'getContext',args:[type]});
  if(type==='2d')return{set imageSmoothingQuality(value){canvas.quality=value},clearRect(){},drawImage:(...args)=>drawn.push({canvas,args})};return type==='webgl2'&&!webgl2?null:gl}};canvases.push(canvas);return canvas};
 const geometry={positions:new Float32Array([-.5,-.5,.1,.5,-.5,.1,0,.5,-.2]),normals:new Float32Array([0,0,-1,0,0,-1,0,0,-1]),uvA:new Float32Array([0,1,1,1,.5,0]),
  uvB:new Float32Array([0,1,1,1,.5,0]),indices:new Uint16Array([0,1,2]),textureMix:.5};
 return{calls,drawn,canvases,gl,geometry,Context,renderer:createSurface3DRenderer({canvasFactory:factory})};
}
const photo=(name,size=768)=>({width:size,height:size,name});

test('C14: texture coordinates are highp in both shader stages when the fragment stage supports it',()=>{
 assert.equal(FIX_UV_HIGHP,true);
 const d=mockRenderer();d.renderer.render({geometry:d.geometry,sources:[photo('A',2),photo('B',2)],size:128});
 const sources=d.calls.filter(call=>call.method==='shaderSource').map(call=>call.args[1]);assert.equal(sources.length,2);
 for(const source of sources){
  assert.match(source,/#ifdef GL_FRAGMENT_PRECISION_HIGH\s*#define UV_PRECISION highp\s*#else\s*#define UV_PRECISION mediump\s*#endif/);
  for(const name of ['vUvA','vUvB','vMixUv'])assert.match(source,new RegExp(`varying UV_PRECISION vec2 ${name};`));
  assert.doesNotMatch(source,/mediump vec2 vUv/);
 }
});

test('C14: WebGL2 photographs are mipmapped (trilinear); the visibility map is not',()=>{
 assert.equal(FIX_TEXTURE_MIPMAPS,true);
 const d=mockRenderer({webgl2:true}),previous=globalThis.WebGL2RenderingContext;globalThis.WebGL2RenderingContext=d.Context;
 try{
  const A=photo('A'),B=photo('B');
  d.renderer.render({geometry:d.geometry,sources:[A,B],size:512,textureVersion:1,mixMap:{canvas:{width:64,height:64},key:'k'}});
  assert.equal(d.calls.find(call=>call.method==='getContext').args[0],'webgl2');
  const uploads=d.calls.map((call,index)=>({call,index})).filter(({call})=>call.method==='texImage2D'&&call.args.length===6);
  assert.deepEqual(uploads.map(({call})=>call.args[5].name??'map'),['A','B','map'],'photographs are uploaded at full resolution');
  const mipmaps=d.calls.filter(call=>call.method==='generateMipmap');assert.equal(mipmaps.length,2);
  const trilinear=d.calls.filter(call=>call.method==='texParameteri'&&call.args[1]===d.gl.TEXTURE_MIN_FILTER&&call.args[2]===d.gl.LINEAR_MIPMAP_LINEAR);assert.equal(trilinear.length,2);
  const mapIndex=uploads[2].index;assert.ok(!d.calls.slice(mapIndex).some(call=>call.method==='generateMipmap'),'no mipmap for the encoded visibility map');
  assert.equal(d.drawn.length,0,'no 2D reduction in WebGL2');
  // Cached: a new output size does not upload the photographs again.
  const count=d.calls.filter(call=>call.method==='texImage2D').length;d.renderer.render({geometry:d.geometry,sources:[A,B],size:384,textureVersion:1});
  assert.equal(d.calls.filter(call=>call.method==='texImage2D').length,count);
 }finally{globalThis.WebGL2RenderingContext=previous}
});

test('C14: WebGL1 reduces a minified photograph to the output size, never at 768 px or for small sources',()=>{
 const d=mockRenderer(),A=photo('A'),B=photo('B');
 d.renderer.render({geometry:d.geometry,sources:[A,B],size:512,textureVersion:3});
 assert.deepEqual(d.calls.filter(call=>call.method==='getContext').map(call=>call.args[0]).slice(0,2),['webgl2','webgl'],'WebGL1 remains the fallback');
 assert.equal(d.calls.filter(call=>call.method==='generateMipmap').length,0);
 assert.equal(d.drawn.length,2);for(const {canvas,args} of d.drawn){assert.deepEqual(args.slice(1),[0,0,512,512]);assert.equal(canvas.width,512);assert.equal(canvas.quality,'high')}
 const uploaded=d.calls.filter(call=>call.method==='texImage2D'&&call.args.length===6).map(call=>call.args[5]);assert.deepEqual(uploaded,d.drawn.map(entry=>entry.canvas));
 // Same version and size: cached. At 768 px the observed pixels are uploaded unchanged (exact endpoints).
 d.renderer.render({geometry:d.geometry,sources:[A,B],size:512,textureVersion:3});assert.equal(d.drawn.length,2);
 d.renderer.render({geometry:d.geometry,sources:[A,B],size:768,textureVersion:3});assert.equal(d.drawn.length,2);
 assert.deepEqual(d.calls.filter(call=>call.method==='texImage2D'&&call.args.length===6).slice(-2).map(call=>call.args[5]),[A,B]);
});

const base=new URL('../Taquin deux visages interpolés/qa/internet-five/',import.meta.url);
const readJson=name=>JSON.parse(readFileSync(new URL(name,base),'utf8'));
const fixture=readJson('detected-landmarks.json'),topology=readJson('mediapipe-topology.json');
const SIZE=768,pixels=points=>points.map(({x,y})=>({x:x*SIZE,y:y*SIZE}));

test('C14: landmark triangles follow the canonical outward winding, so faces seen from behind keep back-facing normals',()=>{
 assert.equal(ORIENT_FROM_CANONICAL,true);
 const P=fixture.portraits;let hiddenSeen=0;
 for(let ia=0;ia<5;ia++)for(let ib=ia+1;ib<5;ib++){
  const a=P[ia].landmarks,b=P[ib].landmarks,full=createFullFaceMorph(pixels(a),pixels(b),topology.triangles,topology.faceOval);
  const model=createFaceSurface3D(a,b,full.sample(.5).triangles,{faceOval:topology.faceOval,size:SIZE});
  for(const t of [0,.5,1]){
   const sample=model.sample(t),X=i=>sample.positions[i*3],Y=i=>sample.positions[i*3+1];
   for(let n=0;n<sample.indices.length;n+=3){
    const ids=[sample.indices[n],sample.indices[n+1],sample.indices[n+2]];if(ids.some(id=>id>=468))continue;
    const winding=canonicalWinding(ids);if(!winding)continue;
    // Outward winding in image conventions is the reverse of the stored order.
    assert.equal(canonicalWinding([ids[0],ids[2],ids[1]]),1);
    // NDC is y-up: a positive NDC area means the stored triangle faces the camera.
    const area=(X(ids[1])-X(ids[0]))*(Y(ids[2])-Y(ids[0]))-(Y(ids[1])-Y(ids[0]))*(X(ids[2])-X(ids[0]));
    if(t!==.5&&area<-1e-9)hiddenSeen++;
   }
  }
 }
 // Surfaces hidden in a photograph exist on this bench (jaw sides of turned faces) and stay back-facing.
 assert.ok(hiddenSeen>0);
});

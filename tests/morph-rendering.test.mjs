import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { blendIdentityPixels } from '../Taquin deux visages interpolés/texture-bands.mjs';
const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
const source=page.slice(page.indexOf('const MORPH_LINEAR='),page.indexOf('function renderCanvasMorph('));
// The Canvas blend runs the legacy linear-light code when FIX_PERCEPTUAL_PACING is
// off, and the OKLab identity blend shared with both shaders when it is on.
const build=flag=>new Function('FIX_PERCEPTUAL_PACING','blendIdentityPixels',source+';return {blendMorphPixels,morphTopologyMatches}')(flag,blendIdentityPixels);
const legacy=build(false),perceptual=build(true),{morphTopologyMatches}=legacy;
const engines=[['linear light (flag off)',legacy.blendMorphPixels],['OKLab (FIX_PERCEPTUAL_PACING)',perceptual.blendMorphPixels]];
const blendWith=fn=>(a,b,t)=>[...fn(a,b,t,new Uint8ClampedArray(a.length))];
test('legacy Canvas midpoint preserves linear-light brightness (flag off)',()=>{
 assert.deepEqual(blendWith(legacy.blendMorphPixels)([0,0,0,255],[255,255,255,255],.5),[188,188,188,255]);
});
test('perceptual Canvas midpoint follows OKLab lightness, not linear light (C7)',()=>{
 // OKLab L = 0.5 between black and white: Y = 0.125, sRGB 99 (linear light gave 188).
 assert.deepEqual(blendWith(perceptual.blendMorphPixels)([0,0,0,255],[255,255,255,255],.5),[99,99,99,255]);
 // Dark hair (L* 6.4) dissolving into white: at 5 % CIE L* stays near the straight line (11.1), not 29.
 const lstar=v=>{const c=v/255,y=c<=.04045?c/12.92:((c+.055)/1.055)**2.4;return y>.008856?116*Math.cbrt(y)-16:903.3*y};
 const hair=[18,18,18,255],at=t=>lstar(blendWith(perceptual.blendMorphPixels)(hair,[255,255,255,255],t)[0]);
 const line=t=>lstar(18)+(100-lstar(18))*t;
 for(const t of [.05,.1,.25,.5])assert.ok(Math.abs(at(t)-line(t))<1.5,`L* ${at(t).toFixed(1)} vs ${line(t).toFixed(1)} at ${t}`);
 assert.ok(lstar(blendWith(legacy.blendMorphPixels)(hair,[255,255,255,255],.05)[0])>25,'linear light greys hair at 5 %');
});
for(const [label,blendMorphPixels] of engines){
 const blend=blendWith(blendMorphPixels);
 test(`all opaque channel values survive both endpoints · ${label}`,()=>{
  for(let value=0;value<256;value++){
   const pixel=[value,255-value,value,255];
   assert.deepEqual(blend(pixel,[0,0,0,255],0),pixel);
   assert.deepEqual(blend([0,0,0,255],pixel,1),pixel);
  }
 });
 test(`transparent mesh edges do not leak hidden colors · ${label}`,()=>{
  assert.deepEqual(blend([255,0,0,0],[0,0,255,255],.5),[0,0,255,128]);
  assert.deepEqual(blend([255,0,0,0],[0,0,255,0],.5),[0,0,0,0]);
 });
 test(`partially transparent endpoints preserve visible color and alpha · ${label}`,()=>{
  assert.deepEqual(blend([37,149,231,0],[255,0,0,0],0),[0,0,0,0]);
  for(const alpha of [1,63,127,128,191,254,255]){
   const pixel=[37,149,231,alpha];
   assert.deepEqual(blend(pixel,[255,0,0,0],0),pixel);
   assert.deepEqual(blend([255,0,0,0],pixel,1),pixel);
  }
 });
 test(`in-place blend equals separate output and is symmetric · ${label}`,()=>{
  const a=new Uint8ClampedArray([70,123,211,127,255,0,60,255]),b=new Uint8ClampedArray([190,45,90,255,12,220,78,60]);
  const expected=blend(a,b,.35);
  assert.deepEqual(blend(b,a,.65),expected);
  blendMorphPixels(a,b,.35,a);
  assert.deepEqual([...a],expected);
 });
}
test('WebGL notices changed connectivity even with the same triangle count',()=>{
 const indices=new Uint16Array([0,1,2,0,2,3]);
 assert.equal(morphTopologyMatches(indices,[[0,1,2],[0,2,3]]),true);
 assert.equal(morphTopologyMatches(indices,[[0,1,3],[1,2,3]]),false);
 assert.equal(morphTopologyMatches(indices,[[0,1,2]]),false);
 assert.equal(morphTopologyMatches(null,[[0,1,2]]),false);
});
test('WebGL uses the same alpha-weighted linear-light equation as Canvas when the flag is off',()=>{
 assert.match(page,/float weightA=a\.a\*\(1\.0-amount\)/);
 assert.match(page,/float weightB=b\.a\*amount/);
 assert.match(page,/\(toLinear\(a\.rgb\)\*weightA\+toLinear\(b\.rgb\)\*weightB\)\/alpha/);
 assert.doesNotMatch(page,/mix\(toLinear\(a\.rgb\),toLinear\(b\.rgb\),uMix\)/);
});
test('WebGL perceptual branch uses the shared OKLab equation with the same relative weight as Canvas',()=>{
 assert.match(page,/'\+IDENTITY_BLEND_GLSL\+'void main\(\)/);
 assert.match(page,/if\(uPerceptual>0\.5\)\{gl_FragColor=vec4\(alpha>0\.0\?blendIdentity\(a\.rgb,b\.rgb,texture2D\(uLow1,vUv1\)\.rgb,texture2D\(uLow2,vUv2\)\.rgb,weightB\/alpha,vDetail,cavity\):vec3\(0\.0\),alpha\);return;\}/);
 assert.match(page,/gl\.uniform1f\(r\.locations\.perceptual,FIX_PERCEPTUAL_PACING\?1:0\)/);
});
test('WebGL requests high precision when the browser supports it',()=>{
 assert.match(page,/#ifdef GL_FRAGMENT_PRECISION_HIGH\\nprecision highp float/);
 assert.match(page,/#else\\nprecision mediump float/);
});

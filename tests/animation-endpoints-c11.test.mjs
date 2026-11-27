import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// C11: the complete and 3D modes show both exact portraits during the automatic
// animation, with pauses on them, and a ready pair opens on photographs. The
// application's own animation code is executed; only its dependencies are stubs.
const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
const between=(start,end)=>{const from=page.indexOf(start),to=page.indexOf(end,from);assert.ok(from>=0&&to>from,start);return page.slice(from,to)};
const smoothstep=new Function(between('function smoothstep(','\n')+';return smoothstep')();
const oscillatedBounded=new Function(between('function oscillatedBounded(','\n')+';return oscillatedBounded')();
function frames(mode,{speed=1.1,seconds=20,fps=60,base=.5}={}){
 const state={mode,animation:{baseControls:{a:base},phase:0,ramp:0}},source=between('function animationFrame(){','function automaticMotionReduced()');
 const next=new Function('state','animationSettings','smoothstep','oscillatedBounded','animationSnapshot',source+';return animationFrame')(
  state,()=>({amplitude:.45,speed}),smoothstep,oscillatedBounded,(m,values)=>({mode:m,values}));
 const out=[];
 // Same phase/ramp update as the application's tick (0.65 phase units per second at speed 1).
 for(let n=0;n<seconds*fps;n++){const elapsed=1/fps;state.animation.phase+=elapsed*.65*speed;state.animation.ramp=Math.min(1,state.animation.ramp+elapsed/1.2);out.push(next().values.a)}
 return out;
}
const runs=(values,target)=>{const lengths=[];let current=0;for(const v of values){if(v===target)current++;else if(current){lengths.push(current);current=0}}if(current)lengths.push(current);return lengths};

test('C11: complete and 3D animations reach exactly 0 and 1 with pauses, and move continuously',()=>{
 for(const mode of ['full','surface3d']){
  const values=frames(mode),settled=values.slice(90);
  assert.ok(settled.includes(0)&&settled.includes(1),mode+': both exact endpoints are shown');
  assert.ok(Math.min(...values)>=0&&Math.max(...values)<=1);
  // Pauses of about 0.57 s at speed 1.1 (0.45 phase units), on both ends.
  for(const target of [0,1]){const lengths=runs(settled,target).filter(length=>length>5);assert.ok(lengths.length>=2,mode+' pauses at '+target);
   for(const length of lengths.slice(0,-1))assert.ok(length>=30&&length<=40,`${mode} pause at ${target}: ${length} frames`)}
  // No jump: the largest step between 60 Hz frames stays below 2 %.
  const steps=values.slice(1).map((v,i)=>Math.abs(v-values[i]));assert.ok(Math.max(...steps)<.02,mode+' max step '+Math.max(...steps));
  // The start leaves the slider position (50 %) without a jump.
  assert.ok(Math.abs(values[0]-.5)<.01);
 }
});

test('C11: legacy modes keep their bounded oscillation; the 3D material defaults to photographs',()=>{
 for(const mode of ['webgl','stabilized','local']){const values=frames(mode).slice(90);assert.ok(Math.min(...values)>=.05-1e-9&&Math.max(...values)<=.95+1e-9,mode)}
 assert.match(page,/const DEFAULT_SURFACE_MATERIAL='texture';/);
 assert.match(page,/surfaceMaterial:DEFAULT_SURFACE_MATERIAL,/);
 assert.match(page,/<option value="clay">Argile · examiner le volume<\/option><option value="texture" selected>Photos projetées<\/option>/);
 // Legacy modes stay reachable from their buttons.
 for(const mode of ['surface3d','full','local','stabilized','canvas','webgl','regions'])assert.match(page,new RegExp(`data-mode="${mode}"`));
});

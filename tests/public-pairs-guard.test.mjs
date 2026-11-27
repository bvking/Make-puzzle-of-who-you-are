import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createFullFaceMorph,assessSampledMorphPath} from '../Taquin deux visages interpolés/full-face-morph.mjs';
import {createFaceSurface3D,morphGuardQuality,morphGuardAccepts,morphGuardMessages,CANONICAL_MORPH_GUARD} from '../Taquin deux visages interpolés/face-surface3d.mjs';
import {createOpeningVisibility} from '../Taquin deux visages interpolés/opening-visibility.mjs';

// C6/C12: the acceptance of the ten public pairs and the values of the morph
// guard are frozen here, so that a borderline pair cannot silently change side.
// Public landmarks only (qa/internet-five). The application's own compatibility
// policy is executed from v15-multiview.html; only the portrait frame built from
// the browser head matte (fullFrameGeometry) is replaced by a stub.
const base=new URL('../Taquin deux visages interpolés/qa/internet-five/',import.meta.url);
const readJson=name=>JSON.parse(readFileSync(new URL(name,base),'utf8'));
const fixture=readJson('detected-landmarks.json'),topology=readJson('mediapipe-topology.json');
const SIZE=768,pixels=points=>points.map(({x,y})=>({x:x*SIZE,y:y*SIZE}));
const page=readFileSync(new URL('../Taquin deux visages interpolés/v15-multiview.html',import.meta.url),'utf8');
function between(start,end){const from=page.indexOf(start),to=page.indexOf(end,from);assert.ok(from>=0&&to>from,'Application helper not found: '+start);return page.slice(from,to)}
const policySource=[between('function average(','function eyeAnchors(')+between('function eyeAnchors(','\n'),between('function weightedSimilarity(','function pairUsable('),
 between('function fullOnlyCompatibility(','function autoAlign('),between('function mapPoint(','function commonLandmarkCount('),
 between('function fullMorphGeometry(','// One target-space texture-weight map'),between('function clamp(','\n')].join('\n');

// Frozen on 2026-11-26 (fractions of the area-weighted face; ±2e-6).
// legacy: evaluateMorphCompatibility (recentred legacy modes); app: final pair status.
// flip: former 2D measure (endpoint orientation only), all of it photographic occlusion here.
// inv: canonical 3D normal inversions; hidA/hidB: surface seen from behind in A/B;
// unobs: peak texture weight drawn from unobserved surface on the visible face.
const FROZEN={
 'closed-mouth--teeth-smile':{legacy:'adapted',app:'adapted',score:97,fullOnly:false,flip:.005829,inv:.000093,col2:0,col3:0,hidA:.001541,hidB:.04343,unobs2:.000822,unobs3:.00085,warn:false},
 'closed-mouth--open-laugh':{legacy:'good',app:'good',score:99,fullOnly:false,flip:.001768,inv:.000149,col2:.000014,col3:.000014,hidA:.00162,hidB:.035934,unobs2:.000267,unobs3:.000258,warn:false},
 'closed-mouth--brow-frown':{legacy:'good',app:'good',score:100,fullOnly:false,flip:.000144,inv:0,col2:0,col3:0,hidA:.001594,hidB:.006953,unobs2:.000064,unobs3:.000057,warn:false},
 'closed-mouth--closed-eyes':{legacy:'unusable',app:'adapted',score:98,fullOnly:true,flip:.039683,inv:.000054,col2:.003622,col3:.003622,hidA:.001492,hidB:.117595,unobs2:.006914,unobs3:.006674,warn:true},
 'teeth-smile--open-laugh':{legacy:'adapted',app:'adapted',score:96,fullOnly:false,flip:.007313,inv:0,col2:.000014,col3:.000014,hidA:.041701,hidB:.035164,unobs2:.000839,unobs3:.000867,warn:false},
 'teeth-smile--brow-frown':{legacy:'adapted',app:'adapted',score:96,fullOnly:false,flip:.006445,inv:.000031,col2:.000134,col3:.000134,hidA:.043449,hidB:.006796,unobs2:.00109,unobs3:.001089,warn:false},
 'teeth-smile--closed-eyes':{legacy:'unusable',app:'adapted',score:99,fullOnly:true,flip:.017381,inv:0,col2:.002693,col3:.002693,hidA:.042132,hidB:.114141,unobs2:.003634,unobs3:.003729,warn:false},
 'open-laugh--brow-frown':{legacy:'good',app:'good',score:99,fullOnly:false,flip:.001417,inv:.000047,col2:.000046,col3:.000046,hidA:.035892,hidB:.006841,unobs2:.000202,unobs3:.000204,warn:false},
 // Formerly refused at 5.12 % "folds": 0 % real inversion; rendered and inspected at 25/50/75 %.
 'open-laugh--closed-eyes':{legacy:'unusable',app:'adapted',score:97,fullOnly:true,flip:.051234,inv:0,col2:.005695,col3:.005695,hidA:.036149,hidB:.113278,unobs2:.012496,unobs3:.012603,warn:true},
 'brow-frown--closed-eyes':{legacy:'unusable',app:'adapted',score:96,fullOnly:true,flip:.039906,inv:.000042,col2:.008321,col3:.008321,hidA:.006923,hidB:.117381,unobs2:.007219,unobs3:.007195,warn:true}
};
const close=(actual,expected,label)=>assert.ok(Math.abs(actual-expected)<=2e-6,`${label}: ${actual} != ${expected}`);

function application(first,second){
 const state={photoVersion:1,morphTopologyVersion:1,meshTriangles:topology.triangles,faceOval:topology.faceOval,marks:[first,second],headRings:[[],[]],fullMorphCache:null};
 const api=new Function('state','SIZE','canMeshMorph','createFullFaceMorph','createOpeningVisibility','fallbackHeadRing','fullFrameGeometry','morphGuardQuality','morphGuardAccepts',
  policySource+';return{evaluateMorphCompatibility,fullOnlyCompatibility}')(
  state,SIZE,()=>true,createFullFaceMorph,createOpeningVisibility,()=>[],()=>({contextTriangles:[]}),morphGuardQuality,morphGuardAccepts);
 const legacy=api.evaluateMorphCompatibility(first,second),fullOnly=api.fullOnlyCompatibility(legacy);
 return{legacy,pair:fullOnly||legacy,quality:state.fullMorphCache?.quality};
}

test('the canonical morph guard is the active guard',()=>assert.equal(CANONICAL_MORPH_GUARD,true));

const P=fixture.portraits;
for(let ia=0;ia<5;ia++)for(let ib=ia+1;ib<5;ib++){
 const first=P[ia],second=P[ib],id=first.id+'--'+second.id,expected=FROZEN[id];
 test(`frozen guard values and acceptance: ${id}`,()=>{
  const a=first.landmarks,b=second.landmarks,full=createFullFaceMorph(pixels(a),pixels(b),topology.triangles,topology.faceOval);
  const fullPath=t=>full.sample(t).target,q2=morphGuardQuality(full.quality,a,b,topology.triangles,fullPath);
  // The former measure depends on the endpoints only: one sample gives the same value.
  close(assessSampledMorphPath(pixels(a),pixels(b),topology.triangles,fullPath,{steps:1}).flipArea,q2.flipArea,'flipArea steps=1');
  close(q2.flipArea,expected.flip,'legacy flipArea');close(q2.occludedArea,expected.flip,'occludedArea');
  assert.equal(q2.foldArea,0,'no triangle oriented alike at both ends turns over in between');
  for(const [key,value] of [['inversionArea',expected.inv],['collapseArea',expected.col2],['hiddenA',expected.hidA],['hiddenB',expected.hidB],['unobservedPeak',expected.unobs2]])close(q2[key],value,'2D '+key);
  const model=createFaceSurface3D(a,b,full.sample(.5).triangles,{faceOval:topology.faceOval,size:SIZE}),projected=t=>pixels(model.sample(t).points);
  const q3=morphGuardQuality(assessSampledMorphPath(projected(0),projected(1),topology.triangles,projected),a,b,topology.triangles,projected);
  close(q3.flipArea,expected.flip,'3D legacy flipArea');assert.equal(q3.foldArea,0);
  for(const [key,value] of [['inversionArea',expected.inv],['collapseArea',expected.col3],['hiddenA',expected.hidA],['hiddenB',expected.hidB],['unobservedPeak',expected.unobs3]])close(q3[key],value,'3D '+key);
  // Both engines accept; the refusal reason is empty and the warning reports hidden surfaces.
  for(const quality of [q2,q3]){
   assert.equal(morphGuardAccepts(quality),true);const {reason,warning}=morphGuardMessages(quality);
   assert.equal(reason,'');assert.equal(!!warning,expected.warn);assert.equal(quality.notice,warning);
   if(warning)assert.match(warning,/^texture non observée jusqu’à [\d,]+ % du visage visible \(surfaces cachées dans A [\d,]+ %, dans B [\d,]+ %\)$/);
  }
  // The application's own decision: legacy recentred modes, then the full-only path.
  const app=application(a,b);
  assert.equal(app.legacy.status,expected.legacy);assert.equal(app.pair.status,expected.app);
  assert.equal(app.pair.score,expected.score);assert.equal(!!app.pair.fullOnly,expected.fullOnly);
  if(expected.legacy==='unusable'){
   // The legacy refusal names hidden surfaces, not a mesh fold.
   assert.equal(app.legacy.reasons[0],'une partie du visage est cachée dans l’une des photos : pose trop différente pour les anciens modes');
   assert.ok(!app.legacy.reasons.some(reason=>/se replie/.test(reason)));
  }
  if(expected.fullOnly)assert.equal(app.pair.reasons.includes(q2.notice),expected.warn);
 });
}

// ===== Render harness (injecte dans la portee du module de l'application) =====
// Aucune modification des fichiers moteur : ce script est ajoute a une COPIE
// generee de la page (servie en memoire par render.mjs). Il reproduit l'etat
// prepare par le banc tests/browser/five-portrait-qa.js (fpqaLoadPortrait /
// fpqaSetPair) et appelle les vrais points d'entree de rendu :
//   renderSurface3DMorph (Surface 3D, matieres 'texture' et 'clay')
//   renderFullMorph      (Morphing complet 2D)
//   rhWarpColor          (moteurs facultatifs warp-a / warp-b : une seule couche déformée, voir plus bas)
// Entrees : uniquement les cinq portraits publics de qa/internet-five/manifest.json
// (loadPortraits({ids}) permet d'en charger un sous-ensemble).
// API exposee : window.__harness (voir render.mjs), promesse window.__harnessReady.
const rhPortraits=new Map();
let rhManifest=null,rhCurrent=null;
const rhAssert=(condition,message)=>{if(!condition)throw Error(message)};
function rhInvalidate(){state.photoVersion++;state.fullMorphCache=null;state.surface3DCache=null;state.openingMixCache=null;state.headTopology={version:-1,amount:0,metrics:null};state.stabilizedCache={key:'',geometry:null,fit:null,warning:''};state.morphTrianglesVersion=-1;state.previewTrianglesVersion=-1;state.regionCache=null;state.buffers.clear();invalidateFaceLighting();if(state.webgl)state.webgl.indexVersion=''}
function rhRound(value,digits=6){return Number.isFinite(value)?Math.round(value*10**digits)/10**digits:value}
function rhQuality(quality){if(!quality)return null;const out={};for(const [key,value] of Object.entries(quality))out[key]=typeof value==='number'?rhRound(value):value;return out}
async function rhSha256(text){const bytes=new TextEncoder().encode(text),digest=await crypto.subtle.digest('SHA-256',bytes);return Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('')}
function rhEnvironment(){
 let renderer='',vendor='',webgl2=false;
 try{const canvas=document.createElement('canvas'),gl=canvas.getContext('webgl');const info=gl?.getExtension('WEBGL_debug_renderer_info');renderer=info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):(gl?gl.getParameter(gl.RENDERER):'');vendor=info?gl.getParameter(info.UNMASKED_VENDOR_WEBGL):'';webgl2=!!document.createElement('canvas').getContext('webgl2')}catch(error){renderer='erreur : '+error.message}
 return{userAgent:navigator.userAgent,webglRenderer:renderer,webglVendor:vendor,webgl2,visibilityState:document.visibilityState,devicePixelRatio:devicePixelRatio,canonicalSize:SIZE,meshTriangles:state.meshTriangles.length,faceOval:state.faceOval.length,detectorState:state.detectorState,detectorDelegate:state.detectorDelegate,segmentationState:state.segmentationState,title:document.title}
}
async function rhLoadPortrait(entry,base,{jpegRoundTrip=false}={}){
 // Copie fidele de fpqaLoadPortrait (banc public cinq portraits).
 rhAssert(entry&&/^[a-z0-9][a-z0-9._-]*\.(?:png|jpe?g|webp)$/i.test(entry.file),'Nom de fichier public non autorisé');
 rhAssert(await ensureImageLandmarker(),'Détecteur de photos indisponible pour ce portrait');
 const response=await fetch(new URL(entry.file,base),{cache:'no-store'});rhAssert(response.ok,'Image publique indisponible : '+response.status);
 const source=await blobToSourceCanvas(await response.blob()),original=cropImportedFace(source),analysis=await candidateFromCanvas(original,'import');
 rhAssert(analysis.candidate,'Photo non détectée : '+(analysis.error||analysis.warning||'repères absents'));
 const candidate=analysis.candidate;rhAssert(candidate.landmarks.length>=478&&candidate.landmarks.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)&&Number.isFinite(p.z)),'478 repères XYZ finis requis');
 const result={entry,original,candidate,accepted:!!analysis.acceptable,warning:analysis.warning||'',error:analysis.acceptable?'':analysis.error||analysis.warning||'Qualité de capture insuffisante'};
 // Option : reproduire l'aller-retour JPEG 0,91 de l'import reel (applyMatchedView decode candidate.blob).
 const matteSource=jpegRoundTrip&&analysis.acceptable?await blobToCanvas(candidate.blob||await canvasToBlob(original)):original;
 if(analysis.acceptable)result.matte=await prepareWhitePortrait(matteSource,candidate.landmarks);
 result.matteSource=jpegRoundTrip?'jpeg-0.91-roundtrip':'crop-canvas';
 return result;
}
async function rhLoadPortraits({jpegRoundTrip=false,ids=null}={}){
 await landmarkerReady;stopCamera();stopAnimation({render:false});state.animation.userFrozen=true;
 rhAssert(state.detectorState==='ready','Détecteur MediaPipe non prêt : '+state.detectorState);
 rhAssert(await ensureImageLandmarker(),'Détecteur de photos indisponible');
 const manifestUrl=new URL('./qa/internet-five/manifest.json',document.baseURI),response=await fetch(manifestUrl,{cache:'no-store'});rhAssert(response.ok,'Manifest public indisponible : '+response.status);
 rhManifest=await response.json();rhAssert(rhManifest.scope==='public-internet-five'&&rhManifest.portraits?.length===5,'Exactement cinq portraits publics sont nécessaires');
 const records=[];
 for(const entry of rhManifest.portraits){
  if(ids&&!ids.includes(entry.id))continue;
  const started=performance.now();
  try{
   const portrait=await rhLoadPortrait(entry,manifestUrl,{jpegRoundTrip});rhPortraits.set(entry.id,portrait);
   const landmarks=portrait.candidate.landmarks.map(p=>[p.x,p.y,p.z]);
   records.push({id:entry.id,file:entry.file,status:portrait.accepted?'READY':'REJECTED',warning:portrait.warning,error:portrait.error,landmarkCount:landmarks.length,landmarksSha256:await rhSha256(JSON.stringify(landmarks)),pose:portrait.candidate.pose,captureQuality:portrait.candidate.quality,matte:portrait.matte?{method:portrait.matte.method,warning:portrait.matte.warning,coverage:portrait.matte.coverage,source:portrait.matteSource}:null,ms:Math.round(performance.now()-started)});
  }catch(error){rhPortraits.set(entry.id,{entry,accepted:false,error:error.message});records.push({id:entry.id,file:entry.file,status:'ERROR',error:error.message,ms:Math.round(performance.now()-started)})}
 }
 closeSegmenter();
 return{manifest:rhManifest.portraits.map(({id,file,author,license,licenseUrl,sourceUrl,description,expectedFeature})=>({id,file,author,license,licenseUrl,sourceUrl,description,expectedFeature})),portraits:records};
}
function rhPortraitAssets(id){
 const portrait=rhPortraits.get(id);if(!portrait?.candidate)return null;
 return{id,prepared:portrait.matte?.photo?.toDataURL('image/png')||null,crop:portrait.original?.toDataURL('image/png')||null,landmarks:portrait.candidate.landmarks.map(p=>[p.x,p.y,p.z]),headRing:portrait.matte?.headRing?.map(p=>[p.x,p.y])||null,blendshapes:portrait.candidate.blendshapes||null};
}
function rhFullQualityDirect(){
 try{const model=createFullFaceMorph(landmarkPoints(0),landmarkPoints(1),state.meshTriangles,state.faceOval);return model?rhQuality(model.quality):null}catch(error){return{error:error.message}}
}
function rhSurfaceDiagnostic(){
 // Meme calcul que fpqaDirectDiagnostic : geometrie seule, ne contourne rien.
 try{const triangles=state.fullMorphCache?.model?.sample(.5)?.triangles||state.meshTriangles,model=createFaceSurface3D(state.marks[0],state.marks[1],triangles,{faceOval:state.faceOval,size:SIZE});if(!model)return{modelCreated:false};const pixels=points=>points.map(p=>({x:p.x*SIZE,y:p.y*SIZE})),quality=assessSampledMorphPath(pixels(model.sample(0).points),pixels(model.sample(1).points),state.meshTriangles,t=>pixels(model.sample(t).points));return{modelCreated:true,quality:rhQuality(quality)}}catch(error){return{modelCreated:false,error:error.message}}
}
function rhForceModels(){
 // HORS GARDE : remplit les caches du moteur avec des modeles construits par les
 // memes fonctions, SANS les seuils de qualite. Aucun fichier moteur modifie.
 const forced={pairStatusBefore:state.pair.status};
 if(!pairUsable())state.pair={...state.pair,status:'adapted',forcedOutsideGuard:true};
 const key=state.photoVersion+'|'+state.morphTopologyVersion,first=landmarkPoints(0),second=landmarkPoints(1);
 if(!state.fullMorphCache?.model||state.fullMorphCache.key!==key){
  const model=createFullFaceMorph(first,second,state.meshTriangles,state.faceOval);
  state.fullMorphCache={key,quality:model?.quality,model:model||null,visibility:model?createOpeningVisibility(first,second):null};forced.fullMorphForced=true;
 }
 forced.fullMorphQuality=rhQuality(state.fullMorphCache.quality);
 if(!state.surface3DCache?.model||state.surface3DCache.key!==key){
  const triangles=state.fullMorphCache.model?.sample(.5)?.triangles;
  const model=triangles?createFaceSurface3D(state.marks[0],state.marks[1],triangles,{faceOval:state.faceOval,size:SIZE}):null;
  let quality=null;if(model){const pixels=points=>points.map(p=>({x:p.x*SIZE,y:p.y*SIZE}));quality=assessSampledMorphPath(pixels(model.sample(0).points),pixels(model.sample(1).points),state.meshTriangles,t=>pixels(model.sample(t).points))}
  state.surface3DCache={key,model,quality,warning:model?'':'Surface 3D non constructible même hors garde.'};forced.surfaceForced=true;
 }
 forced.surfaceQuality=rhQuality(state.surface3DCache.quality);
 return forced;
}
function rhSetPair(firstId,secondId,options={}){
 try{return rhSetPairUnsafe(firstId,secondId,options)}
 catch(error){return{ok:false,stage:'exception',reason:'Exception pendant la préparation de la paire : '+(error?.message||error),stack:String(error?.stack||'').slice(0,2000)}}
}
function rhSetPairUnsafe(firstId,secondId,{force=false}={}){
 const first=rhPortraits.get(firstId),second=rhPortraits.get(secondId);
 rhCurrent={first:firstId,second:secondId,force};
 if(!first?.accepted||!second?.accepted)return{ok:false,stage:'photo',reason:'Photo refusée : '+(!first?.accepted?firstId+' '+(first?.error||'absente'):secondId+' '+(second?.error||'absente'))};
 // Copie fidele de fpqaSetPair.
 state.originalPhotos=[first.original,second.original];state.portraitMattes=[first.matte,second.matte];state.photos=[first.matte.photo,second.matte.photo];state.marks=[first.candidate.landmarks,second.candidate.landmarks];state.headRings=[first.matte.headRing,second.matte.headRing];state.morphTriangles=state.meshTriangles.slice();state.morphTopologyVersion++;state.pair={status:'checking',score:null,reasons:[],advice:[],metrics:null,hint:''};rhInvalidate();autoAlign({activate:false,render:false});stopAnimation({render:false});state.animation.userFrozen=true;syncPortraitMatteUI();
 const metrics=state.pair.metrics||{},warp=metrics.warp||{};
 const compatibility={status:state.pair.status,score:state.pair.score,fullOnly:!!state.pair.fullOnly,reasons:state.pair.reasons.slice(),advice:state.pair.advice.slice(),metrics:{scale:rhRound(metrics.scale),roll:rhRound(metrics.roll),mouthOpen:rhRound(metrics.mouthOpen),mouthCurve:rhRound(metrics.mouthCurve),eyeLeft:rhRound(metrics.eyeLeft),eyeRight:rhRound(metrics.eyeRight),combinedRisk:rhRound(metrics.combinedRisk),topology:warp.name,warpFlipArea:rhRound(warp.flipArea),warpCollapseArea:rhRound(warp.collapseArea),warpOutsideArea:rhRound(warp.outsideArea),warpP95Stretch:rhRound(warp.p95Stretch)},autoAlignment:{scale:rhRound(state.auto.scale),rotation:rhRound(state.auto.rot),tx:rhRound(state.auto.tx),ty:rhRound(state.auto.ty)}};
 const canMesh=canMeshMorph();
 const full=canMesh?!!fullMorphGeometry({a:.5}):false;
 const fullReason=!canMesh?'Paire refusée : '+state.pair.reasons.join(' · '):!full?'Morphing complet indisponible : géométrie commune ou contour non validé.':'';
 const surfaceModel=canMesh?surface3DModel():null;
 const surfaceReason=!canMesh?'Paire refusée : '+state.pair.reasons.join(' · '):!surfaceModel?'Surface 3D refusée : '+(state.surface3DCache?.warning||'modèle absent'):'';
 const result={ok:true,first:firstId,second:secondId,compatibility,guards:{full2d:{accepted:full,reason:fullReason},surface3d:{accepted:!!surfaceModel,reason:surfaceReason}},fullMorphQuality:rhQuality(state.fullMorphCache?.quality)||rhFullQualityDirect(),surfaceQuality:rhQuality(state.surface3DCache?.quality),surfaceMetadata:surfaceModel?.metadata||null};
 if(!surfaceModel)result.surfaceDiagnostic=rhSurfaceDiagnostic();
 if(force&&(!full||!surfaceModel)){
  result.forced=rhForceModels();
  result.forcedGuards={full2d:!!fullMorphGeometry({a:.5}),surface3d:!!surface3DModel()};
  result.forcedSurfaceMetadata=state.surface3DCache?.model?.metadata||null;
 }
 return result;
}
function rhRender({engine,t,yaw=0,pitch=0,size=512,format='png'}){
 rhAssert(rhCurrent,'Aucune paire active');rhAssert(Number.isFinite(t)&&t>=0&&t<=1,'Position invalide');
 const out=makeCanvas(size),values={...readControls(),a:t},started=performance.now();let info;
 if(!['full2d','surface3d-texture','surface3d-clay','warp-a','warp-b'].includes(engine))throw Error('Moteur inconnu : '+engine);
 try{
  if(engine==='full2d')info=renderFullMorph(out,values);
  else if(engine==='warp-a'||engine==='warp-b')info=rhWarpColor(out,engine.slice(5),values);
  else info=renderSurface3DMorph(out,values,null,{material:engine==='surface3d-clay'?'clay':'texture',yaw:yaw*Math.PI/180,pitch:pitch*Math.PI/180});
 }catch(error){return{ok:false,message:'Exception du moteur : '+(error?.message||error),stack:String(error?.stack||'').slice(0,2000),ms:rhRound(performance.now()-started,2)}}
 const ms=performance.now()-started;
 if(!info||info.fallback)return{ok:false,message:info?.message||'Aucun rendu',renderer:info?.renderer||null,ms:rhRound(ms,2)};
 return{ok:true,dataURL:out.toDataURL(format==='png'?'image/png':format),renderer:info.renderer,message:info.message,ms:rhRound(ms,2)};
}

// ===== Ajouts de l'étude « hybride » du Mode 1 (morph + swap), aucun fichier moteur modifié =====
// warp-a / warp-b : couleurs du portrait préparé A (resp. B) seul, déformées par la géométrie RÉELLEMENT rendue par
// renderFullMorph à la position t (fullMorphGeometry : raw1/raw2 → target, mêmes triangles). Rastériseur CPU barycentrique,
// échantillonnage bilinéaire au centre des pixels (même convention que rhWarpScalars du prototype « silhouette »).
// Pixels non couverts par un triangle : blanc. Sert aux couches séparées de la variante H2 (« double rendu »).
function rhWarpFieldsOne(size,geometry,fields,source){
 const q=size/SIZE,out=fields.map(()=>new Float32Array(size*size)),cover=new Uint8Array(size*size),ok=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
 const sample=(field,x,y)=>{const px=Math.max(0,Math.min(SIZE-1,x-.5)),py=Math.max(0,Math.min(SIZE-1,y-.5)),x0=Math.floor(px),y0=Math.floor(py),x1=Math.min(SIZE-1,x0+1),y1=Math.min(SIZE-1,y0+1),fx=px-x0,fy=py-y0;return(1-fy)*((1-fx)*field[y0*SIZE+x0]+fx*field[y0*SIZE+x1])+fy*((1-fx)*field[y1*SIZE+x0]+fx*field[y1*SIZE+x1])};
 for(const ids of geometry.triangles){
  const t=ids.map(i=>geometry.target[i]);if(!t.every(ok)||!ids.every(i=>ok(source[i])))continue;
  const x0=t[0].x*q,y0=t[0].y*q,x1=t[1].x*q,y1=t[1].y*q,x2=t[2].x*q,y2=t[2].y*q,det=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);if(Math.abs(det)<1e-9)continue;
  const minX=Math.max(0,Math.floor(Math.min(x0,x1,x2))),maxX=Math.min(size-1,Math.ceil(Math.max(x0,x1,x2))),minY=Math.max(0,Math.floor(Math.min(y0,y1,y2))),maxY=Math.min(size-1,Math.ceil(Math.max(y0,y1,y2)));
  for(let y=minY;y<=maxY;y++)for(let x=minX;x<=maxX;x++){
   const px=x+.5,py=y+.5,l1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/det,l2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/det,l0=1-l1-l2;if(l0<-1e-6||l1<-1e-6||l2<-1e-6)continue;
   const sx=l0*source[ids[0]].x+l1*source[ids[1]].x+l2*source[ids[2]].x,sy=l0*source[ids[0]].y+l1*source[ids[1]].y+l2*source[ids[2]].y,p=y*size+x;
   for(let k=0;k<fields.length;k++)out[k][p]=sample(fields[k],sx,sy);cover[p]=1;
  }
 }
 return{out,cover};
}
function rhWarpColor(canvas,which,values){
 const size=canvas.width,index=which==='a'?0:1,photo=state.photos?.[index];if(!photo)return{fallback:true,message:'portrait absent'};
 const geometry=fullMorphGeometry(values);if(!geometry)return{fallback:true,message:'géométrie indisponible'};
 const tmp=makeCanvas(SIZE),tctx=tmp.getContext('2d');tctx.fillStyle='#fff';tctx.fillRect(0,0,SIZE,SIZE);tctx.drawImage(photo,0,0,SIZE,SIZE);
 const src=tctx.getImageData(0,0,SIZE,SIZE).data,fields=[0,1,2].map(c=>{const f=new Float32Array(SIZE*SIZE);for(let p=0;p<f.length;p++)f[p]=src[p*4+c];return f});
 const {out,cover}=rhWarpFieldsOne(size,geometry,fields,index===0?geometry.raw1:geometry.raw2);
 const ctx=canvas.getContext('2d'),image=ctx.createImageData(size,size);let uncovered=0;
 for(let p=0;p<size*size;p++){const i=p*4;if(cover[p]){image.data[i]=Math.round(out[0][p]);image.data[i+1]=Math.round(out[1][p]);image.data[i+2]=Math.round(out[2][p])}else{image.data[i]=image.data[i+1]=image.data[i+2]=255;uncovered++}image.data[i+3]=255}
 ctx.putImageData(image,0,0);return{fallback:false,renderer:'warp-cpu',message:'couche '+which+' déformée à t='+values.a+' · pixels non couverts '+uncovered};
}
window.__harness={version:1,environment:rhEnvironment,loadPortraits:rhLoadPortraits,portraitAssets:rhPortraitAssets,setPair:rhSetPair,render:rhRender,current:()=>rhCurrent};
window.__harnessReady=(async()=>{await landmarkerReady;stopAnimation({render:false});state.animation.userFrozen=true;return rhEnvironment()})();

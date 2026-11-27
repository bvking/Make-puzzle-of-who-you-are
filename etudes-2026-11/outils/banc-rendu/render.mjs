#!/usr/bin/env node
// Banc de rendu haute résolution du VRAI moteur (Surface 3D + Morphing complet), sans modifier l'application.
//
// Usage (depuis n'importe quel dossier ; tous les arguments sont facultatifs) :
//   node render.mjs [--root <copie du dépôt>] [--out <dossier>] [--port 8790] [--size 512]
//                   [--engines surface3d-texture,surface3d-clay,full2d] [--pairs a--b,c--d]
//                   [--portraits closed-mouth,teeth-smile,open-laugh,brow-frown,closed-eyes] [--inputs-only]
//                   [--positions 0,10,25,40,50,60,75,90,100]
//                   [--dense-pairs closed-mouth--open-laugh,teeth-smile--brow-frown|none] [--dense-step 5]
//                   [--dense-engines surface3d-texture,full2d]
//                   [--reverse-pairs closed-mouth--teeth-smile,teeth-smile--brow-frown|none]
//                   [--reverse-positions 25,50,75] [--reverse-engines surface3d-texture,full2d]
//                   [--rotation 20,10|none] [--rotation-position 50]
//                   [--native-size 768|none] [--native-positions 25,50,75] [--native-engines ...]
//                   [--hors-garde on|off] [--sheets on|off] [--metrics on|off] [--jpeg-roundtrip]
//                   [--page v15-multiview.html] [--chrome <binaire Chrome>] [--keep-profile] [--quiet]
//
// Valeurs par défaut : --root = dépôt qui contient ce fichier (détecté en remontant jusqu'au dossier
// « Taquin deux visages interpolés ») ; --out = <root>/work/rendus (work/ est ignoré par git) ;
// --chrome = variable CHROME_PATH, sinon emplacements usuels de Chrome / Chromium ; Python des planches
// et des mesures = variable PYTHON, sinon python3. Moteurs facultatifs warp-a / warp-b (couche A ou B
// seule, déformée par la géométrie réellement rendue par full2d) : à demander avec --engines.
// --portraits restreint les portraits chargés (identifiants de qa/internet-five/manifest.json) ;
// --inputs-only s'arrête après inputs/ (portraits préparés + repères), utile pour les études génératives.
//
// Principe : un serveur HTTP local (127.0.0.1:--port, port suivant si occupé) sert --root
// en lecture seule et une page virtuelle /__harness__/render.html = v15-multiview.html de
// --root + <base> + inject.js ajouté dans le module (comme tests/browser/generate-*.mjs).
// Rien n'est écrit dans --root (hors --root/work/). Chrome headless (profil neuf et temporaire) est
// piloté par le protocole DevTools. Seuls les portraits publics de qa/internet-five sont chargés ;
// MediaPipe est téléchargé depuis cdn.jsdelivr.net / storage.googleapis.com comme dans l'application.
// Sorties : <out>/manifest.json, <moteur>/<paire>/<ab|ba>/pNNN.png, natif-768/, hors-garde/,
// inputs/ (portraits préparés + repères), sheets/ (contact_sheets.py), metrics.json (metrics.py).
// Comparer deux sorties : python3 compare.py <référence> <candidat> [--subset] [--json f].
import {spawn,spawnSync} from 'node:child_process';
import {createServer} from 'node:http';
import {createHash} from 'node:crypto';
import {existsSync,mkdirSync,mkdtempSync,readFileSync,writeFileSync,rmSync,statSync,createReadStream,appendFileSync} from 'node:fs';
import {dirname,join,resolve,normalize,sep,extname,relative,delimiter,isAbsolute} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';

const HARNESS_DIR=dirname(fileURLToPath(import.meta.url));
const APP_DIR='Taquin deux visages interpolés';
let APP_PAGE='v15-multiview.html';
const ENGINES=['surface3d-texture','surface3d-clay','full2d','warp-a','warp-b'];
const DEFAULT_ENGINES=['surface3d-texture','surface3d-clay','full2d'];
const ENGINE_INFO={
 'surface3d-texture':{label:'Surface 3D · Photos projetées',entryPoint:"renderSurface3DMorph(canvas,{...readControls(),a},null,{material:'texture',yaw,pitch})"},
 'surface3d-clay':{label:'Surface 3D · Argile',entryPoint:"renderSurface3DMorph(canvas,{...readControls(),a},null,{material:'clay',yaw,pitch})"},
 'full2d':{label:'Morphing complet (2D)',entryPoint:'renderFullMorph(canvas,{...readControls(),a})'},
 'warp-a':{label:'Couche A seule déformée (géométrie full2d)',entryPoint:'rhWarpColor a'},'warp-b':{label:'Couche B seule déformée (géométrie full2d)',entryPoint:'rhWarpColor b'}
};
const ALIASES={'warp-a':'warp-a','warp-b':'warp-b',texture:'surface3d-texture',photos:'surface3d-texture','surface3d-texture':'surface3d-texture',clay:'surface3d-clay',argile:'surface3d-clay','surface3d-clay':'surface3d-clay',full:'full2d',full2d:'full2d','morphing-complet':'full2d'};
const DEFAULTS={port:8790,size:512,positions:'0,10,25,40,50,60,75,90,100',densePairs:'closed-mouth--open-laugh,teeth-smile--brow-frown',denseStep:5,denseEngines:'surface3d-texture,full2d',reversePairs:'closed-mouth--teeth-smile,teeth-smile--brow-frown',reversePositions:'25,50,75',reverseEngines:'surface3d-texture,full2d',rotation:'20,10',rotationPosition:50,nativeSize:'768',nativePositions:'25,50,75'};

function usage(code=0){
 const lines=readFileSync(fileURLToPath(import.meta.url),'utf8').split('\n').slice(1);
 const end=lines.findIndex(line=>!line.startsWith('//'));
 const text=lines.slice(0,end<0?lines.length:end).map(line=>line.replace(/^\/\/ ?/,'')).join('\n');
 (code?console.error:console.log)(text);process.exit(code);
}
// Racine du dépôt : premier dossier parent qui contient le dossier applicatif.
function findRepoRoot(start){
 let dir=resolve(start);
 for(;;){if(existsSync(join(dir,APP_DIR)))return dir;const parent=dirname(dir);if(parent===dir)return null;dir=parent}
}
// Chrome / Chromium : --chrome, puis CHROME_PATH, puis emplacements usuels (aucun chemin propre à une machine).
function findChrome(explicit){
 if(explicit)return explicit;
 if(process.env.CHROME_PATH)return process.env.CHROME_PATH;
 const candidates={
  darwin:['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/Applications/Chromium.app/Contents/MacOS/Chromium','/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary'],
  win32:['C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe','C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe']
 }[process.platform]||[];
 for(const path of candidates)if(existsSync(path))return path;
 for(const name of ['google-chrome','google-chrome-stable','chromium','chromium-browser','chrome'])
  for(const dir of String(process.env.PATH||'').split(delimiter))if(dir&&existsSync(join(dir,name)))return join(dir,name);
 throw Error('Chrome introuvable : indiquer --chrome <binaire> ou la variable CHROME_PATH');
}
const KNOWN_OPTIONS=new Set(['root','out','port','size','engines','pairs','portraits','inputs-only','positions','dense-pairs','dense-step','dense-engines','reverse-pairs','reverse-positions','reverse-engines','rotation','rotation-position','native-size','native-positions','native-engines','hors-garde','sheets','metrics','jpeg-roundtrip','page','chrome','keep-profile','quiet','help']);
function parseArgs(argv){
 const args={};const flags=new Set(['jpeg-roundtrip','keep-profile','quiet','help','inputs-only']);
 for(let i=0;i<argv.length;i++){
  const raw=argv[i];if(!raw.startsWith('--'))throw Error('Argument inattendu : '+raw);
  let [key,value]=raw.slice(2).split(/=(.*)/s);
  if(!KNOWN_OPTIONS.has(key))throw Error('Option inconnue : --'+key+' (voir --help)');
  if(value===undefined){if(flags.has(key))value=true;else{value=argv[++i];if(value===undefined)throw Error('Valeur manquante pour --'+key)}}
  args[key]=value;
 }
 return args;
}
const list=value=>String(value).split(',').map(s=>s.trim()).filter(Boolean);
const numbers=value=>list(value).map(Number);
const engineList=value=>list(value).map(name=>{const id=ALIASES[name];if(!id)throw Error('Moteur inconnu : '+name+' (attendus : '+ENGINES.join(', ')+')');return id});
const onOff=(value,fallback)=>value===undefined?fallback:!['off','false','0','no','non'].includes(String(value).toLowerCase());
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const pad=n=>String(n).padStart(3,'0');

// ---------- serveur statique en lecture seule + page virtuelle ----------
const MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.json':'application/json; charset=utf-8','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.gif':'image/gif','.webp':'image/webp','.svg':'image/svg+xml','.css':'text/css; charset=utf-8','.txt':'text/plain; charset=utf-8','.md':'text/plain; charset=utf-8','.wasm':'application/wasm'};
function buildHarnessPage(root){
 let page=readFileSync(join(root,APP_DIR,APP_PAGE),'utf8');
 const inject=readFileSync(join(HARNESS_DIR,'inject.js'),'utf8');
 for(const contract of ['function renderSurface3DMorph(','function renderFullMorph(','function cropImportedFace(','async function candidateFromCanvas(','async function prepareWhitePortrait(','function autoAlign(','const landmarkerReady='])if(!page.includes(contract))throw Error('Contrat applicatif absent dans '+APP_PAGE+' : '+contract);
 if(!page.includes('<head>'))throw Error('<head> absent');
 page=page.replace('<head>','<head><base href="../'+encodeURIComponent(APP_DIR)+'/">');
 const end=page.lastIndexOf('</script>');if(end<0)throw Error('Module applicatif absent');
 return page.slice(0,end)+'\n'+inject+'\n'+page.slice(end);
}
function startServer(root,port,log){
 return new Promise((resolvePromise,reject)=>{
  let attempt=0;
  const tryListen=p=>{
   const server=createServer((req,res)=>{
    try{
     const url=new URL(req.url,'http://127.0.0.1');
     if(url.pathname==='/__harness__/render.html'){const body=buildHarnessPage(root);res.writeHead(200,{'content-type':MIME['.html'],'cache-control':'no-store'});res.end(body);return}
     let path;try{path=decodeURIComponent(url.pathname)}catch{res.writeHead(400);res.end();return}
     const file=normalize(join(root,path));
     if(file!==root&&!file.startsWith(root+sep)){res.writeHead(403);res.end();return}
     let target=file;if(existsSync(target)&&statSync(target).isDirectory())target=join(target,'index.html');
     if(!existsSync(target)||!statSync(target).isFile()){res.writeHead(404,{'content-type':'text/plain'});res.end('404');return}
     res.writeHead(200,{'content-type':MIME[extname(target).toLowerCase()]||'application/octet-stream','cache-control':'no-store'});
     if(req.method==='HEAD'){res.end();return}
     createReadStream(target).pipe(res);
    }catch(error){log('serveur : '+error.message);try{res.writeHead(500,{'content-type':'text/plain'});res.end(String(error.message))}catch{}}
   });
   server.once('error',error=>{if(error.code==='EADDRINUSE'&&attempt<20){attempt++;log(`port ${p} occupé, essai ${p+1}`);tryListen(p+1)}else reject(error)});
   server.listen(p,'127.0.0.1',()=>resolvePromise({server,port:p}));
  };
  tryListen(port);
 });
}

// ---------- Chrome + protocole DevTools ----------
async function launchChrome(chromePath,profile,log){
 mkdirSync(profile,{recursive:true});
 const flags=['--headless=new','--no-first-run','--no-default-browser-check',`--user-data-dir=${profile}`,'--enable-unsafe-swiftshader','--remote-debugging-port=0','--window-size=1280,1000','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows','--disable-extensions','--mute-audio','about:blank'];
 const child=spawn(chromePath,flags,{stdio:['ignore','ignore','pipe']});
 let stderr='';child.stderr.on('data',chunk=>{stderr+=chunk;if(stderr.length>200000)stderr=stderr.slice(-100000)});
 const portFile=join(profile,'DevToolsActivePort');
 for(let i=0;i<300;i++){
  if(child.exitCode!==null)throw Error('Chrome s’est arrêté au démarrage (code '+child.exitCode+') : '+stderr.slice(-2000));
  if(existsSync(portFile)){const [port]=readFileSync(portFile,'utf8').split('\n');if(port){log('Chrome DevTools sur le port '+port);return{child,port:Number(port),stderr:()=>stderr}}}
  await sleep(100);
 }
 child.kill('SIGKILL');throw Error('DevToolsActivePort introuvable après 30 s');
}
async function connectPage(port){
 let pages=[];
 for(let i=0;i<50;i++){try{pages=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();if(pages.some(p=>p.type==='page'))break}catch{}await sleep(100)}
 let page=pages.find(p=>p.type==='page');
 if(!page)page=await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`,{method:'PUT'})).json();
 const ws=new WebSocket(page.webSocketDebuggerUrl);
 await new Promise((ok,ko)=>{ws.onopen=ok;ws.onerror=()=>ko(Error('WebSocket DevTools inaccessible'))});
 let nextId=0;const pending=new Map(),listeners=new Map();
 ws.onmessage=event=>{const message=JSON.parse(typeof event.data==='string'?event.data:Buffer.from(event.data).toString('utf8'));if(message.id!==undefined){const p=pending.get(message.id);if(!p)return;pending.delete(message.id);if(message.error)p.reject(Error(message.error.message+(message.error.data?' : '+message.error.data:'')));else p.resolve(message.result)}else for(const fn of listeners.get(message.method)||[])fn(message.params)};
 ws.onclose=()=>{for(const p of pending.values())p.reject(Error('Connexion DevTools fermée'));pending.clear()};
 return{
  send(method,params={}){const id=++nextId;ws.send(JSON.stringify({id,method,params}));return new Promise((resolvePromise,reject)=>pending.set(id,{resolve:resolvePromise,reject}))},
  on(method,fn){if(!listeners.has(method))listeners.set(method,[]);listeners.get(method).push(fn)},
  close(){try{ws.close()}catch{}}
 };
}
function withTimeout(promise,ms,label){let timer;return Promise.race([promise,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Délai dépassé ('+ms+' ms) : '+label)),ms)})]).finally(()=>clearTimeout(timer))}
async function evaluate(cdp,expression,{timeout=120000,label=expression.slice(0,80)}={}){
 const result=await withTimeout(cdp.send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true}),timeout,label);
 if(result.exceptionDetails){const d=result.exceptionDetails;throw Error((d.exception?.description||d.text||'exception')+' ['+label+']')}
 return result.result.value;
}

// ---------- programme principal ----------
async function main(){
 const args=parseArgs(process.argv.slice(2));if(args.help)usage(0);
 const detectedRoot=args.root?null:findRepoRoot(HARNESS_DIR);
 if(!args.root&&!detectedRoot)throw Error('Dépôt introuvable au-dessus de '+HARNESS_DIR+' : indiquer --root <copie du dépôt>');
 const root=resolve(args.root||detectedRoot),out=resolve(args.out||join(root,'work','rendus')),quiet=!!args.quiet;
 const portraitFilter=args.portraits?list(args.portraits):null,inputsOnly=!!args['inputs-only'];
 if(args.page){if(!/^[\w.-]+\.html$/.test(String(args.page)))throw Error('--page doit être un nom de fichier HTML du dossier applicatif');APP_PAGE=String(args.page)}
 if(!existsSync(join(root,APP_DIR,APP_PAGE)))throw Error('Page applicative introuvable : '+join(root,APP_DIR,APP_PAGE));
 if(out===root||out.startsWith(root+sep)&&!out.startsWith(join(root,'work')+sep))throw Error('--out ne doit pas être dans --root (sauf --root/work/)');
 const size=Number(args.size??DEFAULTS.size);if(!Number.isInteger(size)||size<64||size>2048)throw Error('--size invalide');
 const engines=engineList(args.engines??DEFAULT_ENGINES.join(','));
 const positions=numbers(args.positions??DEFAULTS.positions);
 const pairFilter=args.pairs?list(args.pairs):null;
 const densePairs=String(args['dense-pairs']??DEFAULTS.densePairs)==='none'?[]:list(args['dense-pairs']??DEFAULTS.densePairs);
 const denseStep=Number(args['dense-step']??DEFAULTS.denseStep);if(!(denseStep>0&&denseStep<=100))throw Error('--dense-step invalide');
 const denseEngines=engineList(args['dense-engines']??DEFAULTS.denseEngines).filter(e=>engines.includes(e));
 const reversePairs=String(args['reverse-pairs']??DEFAULTS.reversePairs)==='none'?[]:list(args['reverse-pairs']??DEFAULTS.reversePairs);
 const reversePositions=numbers(args['reverse-positions']??DEFAULTS.reversePositions);
 const reverseEngines=engineList(args['reverse-engines']??DEFAULTS.reverseEngines).filter(e=>engines.includes(e));
 const rotation=String(args.rotation??DEFAULTS.rotation)==='none'?null:numbers(args.rotation??DEFAULTS.rotation);
 const rotationPosition=Number(args['rotation-position']??DEFAULTS.rotationPosition);
 const horsGarde=onOff(args['hors-garde'],true),sheets=onOff(args.sheets,true),metrics=onOff(args.metrics,true),jpegRoundTrip=!!args['jpeg-roundtrip'];
 const nativeSize=String(args['native-size']??DEFAULTS.nativeSize)==='none'?null:Number(args['native-size']??DEFAULTS.nativeSize);
 if(nativeSize!==null&&!(Number.isInteger(nativeSize)&&nativeSize>=64&&nativeSize<=2048))throw Error('--native-size invalide');
 const nativePositions=numbers(args['native-positions']??DEFAULTS.nativePositions);
 const nativeEngines=engineList(args['native-engines']??ENGINES.join(',')).filter(e=>engines.includes(e));
 for(const p of [...positions,...reversePositions,...nativePositions,rotationPosition])if(!(p>=0&&p<=100))throw Error('Position hors [0,100] : '+p);
 mkdirSync(out,{recursive:true});mkdirSync(join(out,'logs'),{recursive:true});
 const logFile=join(out,'logs','harness.log'),consoleFile=join(out,'logs','browser-console.txt');writeFileSync(logFile,'');writeFileSync(consoleFile,'');
 const log=message=>{const line=new Date().toISOString().slice(11,19)+' '+message;appendFileSync(logFile,line+'\n');if(!quiet)console.log(line)};
 const started=Date.now();
 const {server,port}=await startServer(root,Number(args.port??DEFAULTS.port),log);
 log(`Serveur local http://127.0.0.1:${port}/ → ${root} (lecture seule)`);
 // Profil Chrome neuf dans le dossier temporaire du système (jamais dans le dépôt), supprimé à la fin.
 const profile=mkdtempSync(join(tmpdir(),'banc-rendu-chrome-'));
 let chrome=null,cdp=null;
 const cleanup=()=>{try{cdp?.close()}catch{}try{chrome?.child.kill('SIGKILL')}catch{}try{server.close();server.closeAllConnections?.()}catch{}if(!args['keep-profile'])try{rmSync(profile,{recursive:true,force:true})}catch{}};
 process.on('SIGINT',()=>{cleanup();process.exit(130)});
 // Chemins consignés en relatif (dossier courant / racine du dépôt) : un manifest partagé ne révèle pas l'arborescence locale.
 const rel=path=>relative(process.cwd(),path)||'.';
 const manifest={schema:'render-harness/1',generatedAt:new Date().toISOString(),root:rel(root),harness:relative(root,HARNESS_DIR)||'.',command:[rel(process.argv[1]),...process.argv.slice(2).map(a=>isAbsolute(a)?rel(a):a.replace(/^(--[\w-]+=)(\/.*)$/,(_,k,p)=>k+rel(p)))].join(' '),size,options:{page:APP_PAGE,engines,portraitFilter,inputsOnly,positions,pairFilter,densePairs,denseStep,denseEngines,reversePairs,reversePositions,reverseEngines,rotation,rotationPosition,nativeSize,nativePositions,nativeEngines,horsGarde,jpegRoundTrip},engines:Object.fromEntries(engines.map(e=>[e,ENGINE_INFO[e]])),conventions:{files:'<moteur>/<paire A--B>/<ab|ba>/p<position sur 3 chiffres>[_yaw<y>_pitch<p>].png ; ab = A→B, ba = B→A ; natif-<taille>/… = même rendu à la résolution native ; hors-garde/… = rendus non valides.',position:'Pourcentage de progression depuis l’image de départ de la direction (A→B : 0 = A ; B→A : 0 = B).',equivalentPositionAB:'Pour B→A, position équivalente sur le trajet A→B = 100 − position.',rotation:'yaw/pitch en degrés passés à renderSurface3DMorph (Surface 3D seulement).',validity:'valid=false : rendu hors garde (paire refusée par l’application), dossier hors-garde/, à ne pas considérer comme un résultat valide.'},attribution:'Adaptations des portraits publics de qa/internet-five (Wikimedia Commons) : recadrage, détourage, interpolation. CC BY-SA 4.0 pour les adaptations ; sources, auteurs et licences : Taquin deux visages interpolés/qa/internet-five/ATTRIBUTION.md.',environment:null,portraits:[],pairs:[],refusals:[],files:[],failures:[]};
 const writeManifest=()=>writeFileSync(join(out,'manifest.json'),JSON.stringify(manifest,null,1));
 try{
  chrome=await launchChrome(findChrome(args.chrome),profile,log);
  const version=await (await fetch(`http://127.0.0.1:${chrome.port}/json/version`)).json();
  cdp=await connectPage(chrome.port);
  cdp.on('Runtime.consoleAPICalled',p=>appendFileSync(consoleFile,`[console.${p.type}] `+p.args.map(a=>a.value!==undefined?String(a.value):(a.description||a.type)).join(' ').slice(0,4000)+'\n'));
  const pageExceptions=[];
  cdp.on('Runtime.exceptionThrown',p=>{const text='[exception] '+(p.exceptionDetails.exception?.description||p.exceptionDetails.text);pageExceptions.push(text);appendFileSync(consoleFile,text.slice(0,4000)+'\n');log(text.slice(0,300))});
  cdp.on('Log.entryAdded',p=>appendFileSync(consoleFile,`[log.${p.entry.level}] ${p.entry.text} ${p.entry.url||''}\n`));
  await cdp.send('Runtime.enable');await cdp.send('Page.enable');await cdp.send('Log.enable');
  await cdp.send('Page.bringToFront').catch(()=>{});
  const pageUrl=`http://127.0.0.1:${port}/__harness__/render.html`;
  const loaded=new Promise(ok=>cdp.on('Page.loadEventFired',ok));
  await cdp.send('Page.navigate',{url:pageUrl});
  await withTimeout(loaded,60000,'chargement de la page');
  let defined=false;for(let i=0;i<300&&!defined;i++){defined=await evaluate(cdp,"typeof window.__harnessReady!=='undefined'");if(!defined){if(pageExceptions.length&&i>=30)break;await sleep(100)}}
  if(!defined)throw Error('Le module applicatif ne s’est pas exécuté'+(pageExceptions.length?' : '+pageExceptions[0].slice(12,300):'')+' (voir logs/browser-console.txt)');
  log('Page chargée, attente de MediaPipe…');
  manifest.environment={chrome:version.Browser,protocol:version['Protocol-Version'],...await evaluate(cdp,'window.__harnessReady',{timeout:240000,label:'initialisation MediaPipe'})};
  log('WebGL : '+manifest.environment.webglRenderer+' · visibilité '+manifest.environment.visibilityState+' · détecteur '+manifest.environment.detectorState);
  if(manifest.environment.detectorState!=='ready')throw Error('Détecteur MediaPipe indisponible : '+manifest.environment.detectorState);
  const loadedPortraits=await evaluate(cdp,`window.__harness.loadPortraits(${JSON.stringify({jpegRoundTrip,ids:portraitFilter})})`,{timeout:600000,label:'détection + détourage des portraits'});
  if(portraitFilter)for(const id of portraitFilter)if(!loadedPortraits.manifest.some(p=>p.id===id))throw Error('Portrait inconnu : '+id+' (attendus : '+loadedPortraits.manifest.map(p=>p.id).join(', ')+')');
  manifest.portraitSources=loadedPortraits.manifest;manifest.portraits=loadedPortraits.portraits;
  for(const p of manifest.portraits)log(`Portrait ${p.id} : ${p.status}${p.error?' · '+p.error:''}${p.matte?' · détourage '+p.matte.method:''} (${p.ms} ms)`);
  // Entrees preparees (pour l'analyse et la comparaison entre copies du moteur).
  mkdirSync(join(out,'inputs'),{recursive:true});const landmarkDump={coordinateSystem:'canonical-square-768-normalized',portraits:{}};
  for(const p of manifest.portraits){
   const assets=await evaluate(cdp,`window.__harness.portraitAssets(${JSON.stringify(p.id)})`,{label:'entrées '+p.id});if(!assets)continue;
   for(const [kind,url] of [['prepared',assets.prepared],['crop',assets.crop]])if(url){const file=`inputs/${kind}-${p.id}.png`;writeFileSync(join(out,file),Buffer.from(url.split(',')[1],'base64'));p[kind+'File']=file}
   landmarkDump.portraits[p.id]={landmarks:assets.landmarks,headRing:assets.headRing,blendshapes:assets.blendshapes};
  }
  writeFileSync(join(out,'inputs','landmarks.json'),JSON.stringify(landmarkDump));
  // Paires dans l'ordre du banc (manifest, i<j).
  const ids=manifest.portraitSources.map(p=>p.id).filter(id=>!portraitFilter||portraitFilter.includes(id)),allPairs=[];
  for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++)allPairs.push({id:ids[i]+'--'+ids[j],A:ids[i],B:ids[j]});
  // Paires denses / inverses par défaut : on écarte en silence celles dont un portrait n'est pas chargé (--portraits).
  const known=name=>allPairs.some(p=>p.id===name);
  if(args['dense-pairs']===undefined)densePairs.splice(0,densePairs.length,...densePairs.filter(known));
  if(args['reverse-pairs']===undefined)reversePairs.splice(0,reversePairs.length,...reversePairs.filter(known));
  for(const name of [...(pairFilter||[]),...densePairs,...reversePairs])if(!known(name))throw Error('Paire inconnue : '+name+' (attendues : '+allPairs.map(p=>p.id).join(', ')+')');
  const pairs=inputsOnly?[]:pairFilter?allPairs.filter(p=>pairFilter.includes(p.id)):allPairs;
  if(inputsOnly)log('--inputs-only : entrées écrites dans inputs/, aucun rendu.');
  const densePositions=[];for(let p=0;p<=100+1e-9;p+=denseStep)densePositions.push(Math.round(p*1000)/1000);
  writeManifest();
  const render=async(job,pairInfo)=>{
   const yaw=job.yaw||0,pitch=job.pitch||0,rot=yaw||pitch?`_yaw${yaw}_pitch${pitch}`:'';
   const jobSize=job.size||size;
   const file=(job.horsGarde?'hors-garde/':'')+(jobSize!==size?`natif-${jobSize}/`:'')+`${job.engine}/${pairInfo.id}/${job.direction==='B→A'?'ba':'ab'}/p${pad(job.position)}${rot}.png`;
   const result=await evaluate(cdp,`window.__harness.render(${JSON.stringify({engine:job.engine,t:job.position/100,yaw,pitch,size:jobSize})})`,{timeout:120000,label:'rendu '+file});
   const entry={file,engine:job.engine,pair:pairInfo.id,A:pairInfo.A,B:pairInfo.B,direction:job.direction,from:job.direction==='B→A'?pairInfo.B:pairInfo.A,to:job.direction==='B→A'?pairInfo.A:pairInfo.B,position:job.position,equivalentPositionAB:job.direction==='B→A'?100-job.position:job.position,rotation:{yaw,pitch},size:jobSize,sets:job.sets,valid:!job.horsGarde,horsGarde:!!job.horsGarde};
   if(!result.ok){manifest.failures.push({...entry,message:result.message,stack:result.stack});log('ÉCHEC '+file+' : '+result.message);return}
   const bytes=Buffer.from(result.dataURL.split(',')[1],'base64');mkdirSync(dirname(join(out,file)),{recursive:true});writeFileSync(join(out,file),bytes);
   manifest.files.push({...entry,renderer:result.renderer,ms:result.ms,sha256:createHash('sha256').update(bytes).digest('hex'),message:result.message});
  };
  const jobsFor=(pair,direction)=>{
   const jobs=new Map(),add=(engine,position,set,yaw=0,pitch=0,jobSize=size)=>{if(!engines.includes(engine))return;const key=`${engine}|${position}|${yaw}|${pitch}|${jobSize}`;if(!jobs.has(key))jobs.set(key,{engine,position,yaw,pitch,direction,size:jobSize,sets:[]});const job=jobs.get(key);if(!job.sets.includes(set))job.sets.push(set)};
   if(direction==='A→B'){
    for(const engine of engines)for(const p of positions)add(engine,p,'grille');
    if(densePairs.includes(pair.id))for(const engine of denseEngines)for(const p of densePositions)add(engine,p,'dense');
    if(rotation)add('surface3d-texture',rotationPosition,'rotation',rotation[0],rotation[1]);
    if(nativeSize&&nativeSize!==size)for(const engine of nativeEngines)for(const p of nativePositions)add(engine,p,'natif',0,0,nativeSize);
   }else if(reversePairs.includes(pair.id))for(const engine of reverseEngines)for(const p of reversePositions)add(engine,p,'inverse');
   return [...jobs.values()].sort((a,b)=>a.size-b.size||ENGINES.indexOf(a.engine)-ENGINES.indexOf(b.engine)||a.position-b.position||a.yaw-b.yaw);
  };
  const guardOf=(state,engine)=>(engine==='full2d'||engine.startsWith('warp-'))?state.guards.full2d:state.guards.surface3d;
  const percent=value=>Number.isFinite(value)?(value*100).toFixed(3).replace('.',',')+' %':'?';
  const explain=(state,engine)=>{
   const c=state.compatibility,q=state.fullMorphQuality,s=state.surfaceQuality||state.surfaceDiagnostic?.quality,m=c.metrics||{},parts=[];
   if(c.status==='unusable'){
    parts.push(`evaluateMorphCompatibility → « unusable » ${c.score}/100, raison principale « ${c.reasons[0]||'?'} » (maillage ${m.topology||'?'} : surface repliée ${percent(m.warpFlipArea)} pour un seuil de 4 %, effondrée ${percent(m.warpCollapseArea)}, étirement p95 ${m.warpP95Stretch}, risque combiné ${m.combinedRisk} pour un seuil de 3, roulis ${m.roll}°, échelle ${m.scale})`);
    if(!c.fullOnly&&q)parts.push(`repli fullOnlyCompatibility (Morphing complet dans les cadres d’origine) refusé : trajectoire ${q.valid?'valide':'invalide'} mais surface retournée ${percent(q.flipArea)} > seuil 4 % (effondrée ${percent(q.collapseArea)}, seuil 8 %)`);
    parts.push('canMeshMorph() = false : Morphing complet et Surface 3D bloqués par la même garde');
   }else if(engine!=='full2d'&&s)parts.push(`garde surface 3D (surface3DModel) : surface retournée ${percent(s.flipArea)} (seuil 4 %), effondrée ${percent(s.collapseArea)} (seuil 8 %)`);
   else if(engine==='full2d'&&q)parts.push(`garde Morphing complet (fullMorphGeometry) : surface retournée ${percent(q.flipArea)} (seuil 4 %), effondrée ${percent(q.collapseArea)} (seuil 8 %)`);
   if(state.surfaceDiagnostic?.modelCreated&&state.surfaceDiagnostic.quality)parts.push(`diagnostic indépendant de la projection 3D : surface retournée ${percent(state.surfaceDiagnostic.quality.flipArea)}`);
   return parts.join(' ; ');
  };
  for(const pair of pairs){
   const pairRecord={id:pair.id,A:pair.A,B:pair.B,forward:null,reverse:null,horsGarde:null};manifest.pairs.push(pairRecord);
   for(const direction of ['A→B','B→A']){
    const jobs=jobsFor(pair,direction);if(!jobs.length)continue;
    const [from,to]=direction==='A→B'?[pair.A,pair.B]:[pair.B,pair.A];
    const state=await evaluate(cdp,`window.__harness.setPair(${JSON.stringify(from)},${JSON.stringify(to)})`,{timeout:120000,label:'paire '+from+' → '+to});
    pairRecord[direction==='A→B'?'forward':'reverse']=state;
    if(!state.ok){manifest.refusals.push({pair:pair.id,direction,engines:[...new Set(jobs.map(j=>j.engine))],stage:state.stage,reason:state.reason});log(`REFUS ${pair.id} ${direction} : ${state.reason}`);continue}
    log(`Paire ${from} → ${to} : ${state.compatibility.status} ${state.compatibility.score}/100${state.compatibility.fullOnly?' (fullOnly : anciens modes désactivés, Morphing complet et Surface 3D permis)':''} · 2D ${state.guards.full2d.accepted?'OK':'refusé'} · 3D ${state.guards.surface3d.accepted?'OK':'refusé'}`);
    const refusedEngines=new Set();
    for(const engine of new Set(jobs.map(j=>j.engine))){const guard=guardOf(state,engine);if(!guard.accepted){refusedEngines.add(engine);manifest.refusals.push({pair:pair.id,direction,engine,stage:state.compatibility.status==='unusable'?'garde de compatibilité de paire (canMeshMorph)':engine==='full2d'?'garde morphing complet':'garde surface 3D',reason:guard.reason,explication:explain(state,engine),compatibility:state.compatibility,fullMorphQuality:state.fullMorphQuality,surfaceQuality:state.surfaceQuality,surfaceDiagnostic:state.surfaceDiagnostic||null});log(`REFUS ${pair.id} ${direction} ${engine} : ${guard.reason}`)}}
    for(const job of jobs){if(refusedEngines.has(job.engine))continue;await render(job,pair)}
    if(horsGarde&&direction==='A→B'&&refusedEngines.size){
     const forced=await evaluate(cdp,`window.__harness.setPair(${JSON.stringify(from)},${JSON.stringify(to)},{force:true})`,{timeout:120000,label:'hors garde '+pair.id});
     pairRecord.horsGarde={note:'RENDU HORS GARDE — NON VALIDE : la paire est refusée par l’application ; les modèles ont été construits sans les seuils de qualité pour inspection uniquement.',...forced};
     log(`HORS GARDE ${pair.id} : 2D ${forced.forcedGuards?.full2d} · 3D ${forced.forcedGuards?.surface3d}`);
     const hgJobs=[];for(const engine of engines)if(refusedEngines.has(engine)){for(const p of positions)hgJobs.push({engine,position:p,direction,sets:['hors-garde'],horsGarde:true});if(rotation&&engine==='surface3d-texture')hgJobs.push({engine,position:rotationPosition,yaw:rotation[0],pitch:rotation[1],direction,sets:['hors-garde','rotation'],horsGarde:true})}
     for(const job of hgJobs)await render(job,pair);
    }
    writeManifest();
   }
  }
  if(horsGarde&&manifest.files.some(f=>f.horsGarde)){mkdirSync(join(out,'hors-garde'),{recursive:true});writeFileSync(join(out,'hors-garde','LISEZMOI.txt'),'RENDUS HORS GARDE — NON VALIDES.\nCes images proviennent de paires REFUSÉES par les gardes de l’application (compatibilité / replis du maillage).\nLe harnais a construit les modèles avec les fonctions du moteur sans appliquer les seuils de qualité, uniquement pour inspection.\nElles ne doivent jamais être présentées comme des résultats du moteur. Raisons des refus : manifest.json → refusals.\n')}
 }catch(error){manifest.failures.push({fatal:true,message:error.message});log('ERREUR FATALE : '+error.message);process.exitCode=1}
 finally{
  manifest.durationSeconds=Math.round((Date.now()-started)/100)/10;
  manifest.counts={files:manifest.files.length,valid:manifest.files.filter(f=>f.valid).length,horsGarde:manifest.files.filter(f=>f.horsGarde).length,failures:manifest.failures.length,refusals:manifest.refusals.length};
  writeManifest();cleanup();
 }
 log(`Rendus : ${manifest.counts.files} (${manifest.counts.horsGarde} hors garde) · échecs ${manifest.counts.failures} · refus ${manifest.counts.refusals} · ${manifest.durationSeconds} s`);
 if(sheets&&manifest.files.length){
  const result=spawnSync(process.env.PYTHON||'python3',[join(HARNESS_DIR,'contact_sheets.py'),'--out',out],{stdio:quiet?'pipe':'inherit'});
  if(result.status!==0){log('Planches contact : échec (code '+result.status+')');process.exitCode=process.exitCode||1}
 }
 if(metrics&&manifest.files.length){
  const result=spawnSync(process.env.PYTHON||'python3',[join(HARNESS_DIR,'metrics.py'),'--out',out],{stdio:quiet?'pipe':'inherit'});
  if(result.status!==0){log('Mesures image : échec (code '+result.status+')');process.exitCode=process.exitCode||1}
 }
}
main().catch(error=>{console.error(error);process.exit(1)});

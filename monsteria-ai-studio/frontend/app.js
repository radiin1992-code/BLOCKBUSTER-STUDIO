import { exportMonsteriaRbxm } from './roblox-export.js';
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.161.0/build/three.module.js';import{OrbitControls}from'https://cdn.jsdelivr.net/npm/three@0.161.0/examples/jsm/controls/OrbitControls.js';import{GLTFLoader}from'https://cdn.jsdelivr.net/npm/three@0.161.0/examples/jsm/loaders/GLTFLoader.js';import{FBXLoader}from'https://cdn.jsdelivr.net/npm/three@0.161.0/examples/jsm/loaders/FBXLoader.js';import{TransformControls}from'https://cdn.jsdelivr.net/npm/three@0.161.0/examples/jsm/controls/TransformControls.js';import{GLTFExporter}from'https://cdn.jsdelivr.net/npm/three@0.161.0/examples/jsm/exporters/GLTFExporter.js';import{mergeVertices}from'https://cdn.jsdelivr.net/npm/three@0.161.0/examples/jsm/utils/BufferGeometryUtils.js';
const animationClock=new THREE.Clock();let API_BASE=localStorage.getItem('monsteria_api')||'https://monsteria-ai-engine.onrender.com';const OWNER_ID=localStorage.getItem('monsteria_owner')||crypto.randomUUID();localStorage.setItem('monsteria_owner',OWNER_ID);const el=id=>document.getElementById(id),root=el('view'),scene=new THREE.Scene();scene.background=new THREE.Color(0x142019);const camera=new THREE.PerspectiveCamera(42,1,.1,100);camera.position.set(4.5,3.2,5.5);const mobileDevice=matchMedia('(max-width: 800px)').matches;const renderer=new THREE.WebGLRenderer({antialias:!mobileDevice,powerPreference:'high-performance',failIfMajorPerformanceCaveat:false,stencil:false,depth:true,preserveDrawingBuffer:false});renderer.setPixelRatio(Math.min(devicePixelRatio,mobileDevice?1:1.5));renderer.shadowMap.enabled=!mobileDevice;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
function applyGraphicsQuality(level){const mobile=matchMedia('(max-width: 800px)').matches;const settings={low:{ratio:mobile?0.7:1,shadows:false},medium:{ratio:mobile?0.95:1.35,shadows:!mobile},high:{ratio:mobile?1.2:1.75,shadows:!mobile}};const q=settings[level]||settings.medium;renderer.setPixelRatio(Math.min(devicePixelRatio,q.ratio, mobile?1.2:2));renderer.shadowMap.enabled=q.shadows;light.castShadow=q.shadows;renderer.domElement.dataset.quality=level;localStorage.setItem('monsteria_graphics_quality',level);const control=el('graphicsQuality');if(control&&control.value!==level)control.value=level;}root.appendChild(renderer.domElement);renderer.setClearColor(0x142019,1);renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();window.dispatchEvent(new CustomEvent('monsteria-boot-error',{detail:'WebGL context was lost. Lower graphics quality and reload.'}));});const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.target.set(0,1,0);const ambientLight=new THREE.HemisphereLight(0xd5edda,0x29352b,2);scene.add(ambientLight);const light=new THREE.DirectionalLight(0xffedcf,3);light.position.set(4,7,5);light.castShadow=true;scene.add(light);const grid=new THREE.GridHelper(12,24,0x607851,0x2d3d30);scene.add(grid);const floor=new THREE.Mesh(new THREE.CircleGeometry(5,64),new THREE.MeshStandardMaterial({color:0x1a281e}));floor.rotation.x=-Math.PI/2;floor.position.y=-.02;scene.add(floor);
const bug=new THREE.Group();scene.add(bug);const gizmo=new TransformControls(camera,renderer.domElement);scene.add(gizmo.getHelper());gizmo.attach(bug);gizmo.setMode('translate');
let transformSnapEnabled=false;
function setTransformSnap(enabled){transformSnapEnabled=!!enabled;gizmo.setTranslationSnap(enabled?0.25:null);gizmo.setRotationSnap(enabled?THREE.MathUtils.degToRad(15):null);gizmo.setScaleSnap(enabled?0.1:null);const button=el('snapToggle');if(button){button.textContent=enabled?'SNAP ON':'SNAP OFF';button.setAttribute('aria-pressed',String(enabled))}}
el('snapToggle')?.addEventListener('click',()=>setTransformSnap(!transformSnapEnabled));
let transformSpace='world';
el('spaceToggle')?.addEventListener('click',()=>{transformSpace=transformSpace==='world'?'local':'world';gizmo.setSpace(transformSpace);const b=el('spaceToggle');b.textContent=transformSpace.toUpperCase();b.setAttribute('aria-pressed',String(transformSpace==='local'))});
let gridVisible=true;
el('gridToggle')?.addEventListener('click',()=>{gridVisible=!gridVisible;grid.visible=gridVisible;const b=el('gridToggle');b.textContent=gridVisible?'GRID ON':'GRID OFF';b.setAttribute('aria-pressed',String(gridVisible))});
let wireframeEnabled=false;
function setWireframe(enabled){
 wireframeEnabled=!!enabled;
 const rootObject=editableParent();
 rootObject?.traverse?.(object=>{
  if(!object.isMesh)return;
  const materials=Array.isArray(object.material)?object.material:[object.material];
  materials.forEach(material=>{if(material)material.wireframe=wireframeEnabled});
 });
 const button=el('wireframeToggle');
 if(button){button.textContent=wireframeEnabled?'WIREFRAME ON':'WIREFRAME OFF';button.setAttribute('aria-pressed',String(wireframeEnabled))}
}
el('wireframeToggle')?.addEventListener('click',()=>setWireframe(!wireframeEnabled));
function frameObject(object){
 if(!object)return;
 const box=new THREE.Box3().setFromObject(object);
 if(box.isEmpty())return;
 const size=box.getSize(new THREE.Vector3());
 const center=box.getCenter(new THREE.Vector3());
 const maxDim=Math.max(size.x,size.y,size.z,0.1);
 const fov=THREE.MathUtils.degToRad(camera.fov);
 let distance=(maxDim/2)/Math.tan(fov/2)*1.55;
 distance=Math.max(distance,1.5);
 const direction=camera.position.clone().sub(controls.target);
 if(direction.lengthSq()<1e-6)direction.set(1,0.8,1);
 direction.normalize();
 controls.target.copy(center);
 camera.position.copy(center).addScaledVector(direction,distance);
 camera.near=Math.max(0.01,distance/100);
 camera.far=Math.max(100,distance*100);
 camera.updateProjectionMatrix();
 controls.update();
}
el('frameSelection')?.addEventListener('click',()=>{
 const targets=selectedMeshList();
 if(targets.length===1)frameObject(targets[0]);
 else if(targets.length>1){const group=new THREE.Group();targets.forEach(mesh=>group.attach(mesh));frameObject(group);targets.forEach(mesh=>editableParent().attach(mesh));}
 else frameObject(editableParent());
});
gizmo.enabled=false;gizmo.getHelper().visible=false;const green=new THREE.MeshStandardMaterial({color:0x709b50,roughness:.32}),dark=new THREE.MeshStandardMaterial({color:0x31472b}),black=new THREE.MeshStandardMaterial({color:0x090f0b,roughness:.1}),gold=new THREE.MeshStandardMaterial({color:0xc28b3f,metalness:.2});function ball(name,pos,scale,mat){const m=new THREE.Mesh(new THREE.SphereGeometry(1,40,28),mat);m.name=name;m.position.set(...pos);m.scale.set(...scale);m.castShadow=true;bug.add(m);return m}function rod(name,a,b,r,mat){const d=new THREE.Vector3(...b).sub(new THREE.Vector3(...a)),m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,d.length(),16),mat);m.name=name;m.position.copy(new THREE.Vector3(...a).add(new THREE.Vector3(...b)).multiplyScalar(.5));m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());m.castShadow=true;bug.add(m)}ball('Thorax',[0,1.2,0],[.85,.7,1],green);ball('Abdomen',[0,1.1,-.85],[.72,.64,.7],green);ball('Head',[0,1.5,.95],[.5,.47,.48],green);for(const s of [-1,1]){ball('Eye',[s*.25,1.58,1.36],[.12,.13,.1],black);rod('Antenna',[s*.16,1.88,1.15],[s*.32,2.32,1.42],.035,dark);ball('Antenna tip',[s*.32,2.32,1.42],[.07,.07,.07],gold);for(let i=0;i<3;i++){let z=.55-i*.55,k=[s*(1.02+i%2*.06),.72,z-.1],hip=[s*.58,1.15,z];rod('Femur',hip,k,.085,dark);ball('Joint',k,[.1,.1,.1],gold);rod('Tibia',k,[s*(1.2+i%2*.06),.12,z-.35],.05,dark)}}for(let i=0;i<5;i++)ball('Shell ridge',[ (i-2)*.22,1.82,-.1],[.045,.42,.045],gold);
applyGraphicsQuality(localStorage.getItem('monsteria_graphics_quality')|| (matchMedia('(max-width: 800px)').matches?'medium':'high'));el('graphicsQuality')?.addEventListener('change',e=>applyGraphicsQuality(e.target.value));
function resize(){const w=Math.max(1,root.clientWidth),h=Math.max(1,root.clientHeight);camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false)}new ResizeObserver(resize).observe(root);resize();let fpsFrames=0,fpsStarted=performance.now(),measuredFps=0;const fpsLabel=document.getElementById('renderStats');let firstFrameRendered=false;(function loop(now){requestAnimationFrame(loop);try{controls.update();const delta=animationClock.getDelta();if(animationMixer)animationMixer.update(delta);renderer.render(scene,camera);if(!firstFrameRendered){firstFrameRendered=true;window.dispatchEvent(new Event('monsteria-ready'));}fpsFrames++;if(now-fpsStarted>=1000){measuredFps=Math.round(fpsFrames*1000/(now-fpsStarted));if(fpsLabel)fpsLabel.textContent='FPS '+measuredFps+' · '+(measuredFps>=85?'90HZ READY':measuredFps>=55?'SMOOTH':'REDUCED QUALITY');fpsFrames=0;fpsStarted=now;}}catch(error){window.dispatchEvent(new CustomEvent('monsteria-boot-error',{detail:error?.stack||error?.message||String(error)}));}})(performance.now());
// Camera presets and distraction-free mobile viewport mode.
function setCameraPreset(kind){const target=controls.target.clone(),distance=Math.max(4,camera.position.distanceTo(target));if(kind==='front')camera.position.set(target.x,target.y,target.z+distance);else if(kind==='side')camera.position.set(target.x+distance,target.y,target.z);else if(kind==='top')camera.position.set(target.x,target.y+distance,target.z+.001);camera.up.set(0,1,0);camera.lookAt(target);controls.update()}
el('viewFront')?.addEventListener('click',()=>setCameraPreset('front'));
el('viewSide')?.addEventListener('click',()=>setCameraPreset('side'));
el('viewTop')?.addEventListener('click',()=>setCameraPreset('top'));
el('toggleStudioFocus')?.addEventListener('click',()=>{document.body.classList.toggle('studio-focus');const active=document.body.classList.contains('studio-focus');el('toggleStudioFocus').textContent=active?'EXIT':'FOCUS';el('toggleStudioFocus').setAttribute('aria-pressed',String(active));requestAnimationFrame(()=>{const w=root.clientWidth,h=root.clientHeight;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h)})});
el('reset').onclick=()=>{camera.position.set(4.5,3.2,5.5);controls.target.set(0,1,0);controls.update()};document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>{if(sculptEnabled)setSculptEnabled(false);const mode=b.dataset.tool;document.querySelectorAll('[data-tool]').forEach(x=>x.classList.toggle('selected',x===b));gizmo.enabled=mode!=='select';gizmo.getHelper().visible=mode!=='select';if(mode!=='select')gizmo.setMode(mode)});renderer.domElement.addEventListener('pointerdown',ev=>{if(gizmo.dragging)return;const rect=renderer.domElement.getBoundingClientRect();pointer.x=((ev.clientX-rect.left)/rect.width)*2-1;pointer.y=-((ev.clientY-rect.top)/rect.height)*2+1;raycaster.setFromCamera(pointer,camera);const roots=[];if(bug.parent===scene)roots.push(bug);if(generatedObject)roots.push(generatedObject);const hits=raycaster.intersectObjects(roots,true);if(hits.length){const hit=hits[0].object;selectMesh(hit,ev.shiftKey||multiSelectMode);el('status').textContent='Selected '+selectedMeshes.size+' mesh(es) · Active: '+(hit.name||'Mesh')}});document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{document.querySelectorAll('nav button').forEach(x=>x.classList.remove('selected'));b.classList.add('selected');document.querySelectorAll('.pane').forEach(x=>x.classList.add('hidden'));el(b.dataset.tab).classList.remove('hidden')});let asset=null;let currentJobId=null;let generatedObject=null;let activeObject=bug;const selectedMeshes=new Set();let multiSelectMode=false;let groupPivot=null;const groupParents=new Map();let animationMixer=null;let animationClips=[];const raycaster=new THREE.Raycaster();const pointer=new THREE.Vector2();async function downloadAsset(id,format='fbx'){try{const r=await fetch(API_BASE+'/api/assets/'+id+'/download',{headers:{'X-Monsteria-Owner':OWNER_ID}});if(!r.ok)throw Error('Download unavailable');const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=id+'.'+format;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)}catch(e){el('status').textContent='Download error: '+e.message}}async function downloadSource(id){try{const r=await fetch(API_BASE+'/api/assets/'+id+'/source',{headers:{'X-Monsteria-Owner':OWNER_ID}});if(!r.ok)throw Error('Native Blender source unavailable');const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=id+'.source.blend';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)}catch(e){el('status').textContent='Blender source download error: '+e.message}}async function downloadPackage(id){try{const r=await fetch(API_BASE+'/api/assets/'+id+'/package',{headers:{'X-Monsteria-Owner':OWNER_ID}});if(!r.ok)throw Error('Roblox package unavailable');const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=id+'.roblox.zip';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)}catch(e){el('status').textContent='Package download error: '+e.message}}async function health(){try{const r=await fetch(API_BASE+'/health');if(!r.ok)throw 0;const h=await r.json();el('connection').textContent=(h.ai_planner_configured?'AI + BLENDER':'BLENDER')+(h.persistent_storage_configured?' · STORAGE':' · TEMP STORAGE')+(h.ai_planner_configured?' ONLINE':' · AI KEY NOT SET');el('connection').title=(h.ai_planner_configured?'AI scene planner ready. ':'Using local prompt interpreter until server API key is configured. ')+(h.persistent_storage_configured?'Durable object storage connected.':'Generated files may be lost when the server restarts; configure S3-compatible storage.')}catch{el('connection').textContent='BACKEND OFFLINE'}}document.querySelectorAll('[data-preset]').forEach(button=>button.addEventListener('click',()=>{el('prompt').value=button.dataset.preset;el('prompt').focus()}));el('apiUrl').value=API_BASE;el('saveApi').onclick=()=>{API_BASE=el('apiUrl').value.trim();while(API_BASE.endsWith('/'))API_BASE=API_BASE.slice(0,-1);localStorage.setItem('monsteria_api',API_BASE);health()};health();el('build').onclick=async()=>{const prompt=el('prompt').value.trim();if(prompt.length<8){el('status').textContent='Please describe your model in more detail.';return}el('build').disabled=true;el('status').textContent='Sending build request…';try{let j;if(window.monsteriaQueuedAgentJob){j={job_id:window.monsteriaQueuedAgentJob};window.monsteriaQueuedAgentJob=null;}else{const r=await fetch(API_BASE+'/api/jobs',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({prompt,detail:el('detail').value,format:el('format').value,...(window.monsteriaPlanOverride?.prompt===prompt?{plan_override:window.monsteriaPlanOverride.plan}:{})})});j=await r.json();if(!r.ok)throw Error(j.detail||'Request failed');}currentJobId=j.job_id;if(customAnimationButton)customAnimationButton.disabled=true;el('status').textContent='Queued: '+j.job_id;for(let i=0;i<130;i++){await new Promise(x=>setTimeout(x,2500));const q=await(await fetch(API_BASE+'/api/jobs/'+j.job_id,{headers:{'X-Monsteria-Owner':OWNER_ID}})).json();el('status').textContent=q.status.toUpperCase()+' · '+(q.message||'');if(q.status==='completed'){asset=q.asset;syncRobloxExportButtons();if(customAnimationButton)customAnimationButton.disabled=false;refreshHistory();el('status').textContent='COMPLETED · '+(q.planner==='openai'?'AI DESIGNED':q.planner==='previewed_plan'?'PREVIEWED PLAN':'PROCEDURAL MODE')+' · '+(q.design_summary||'');el('exportStatus').innerHTML='Ready: '+asset.filename+'<br><button id="assetDownload" type="button">DOWNLOAD '+asset.format.toUpperCase()+'</button>';el('assetDownload').onclick=()=>downloadAsset(asset.asset_id,asset.format);if(q.package){const packageButton=document.createElement('button');packageButton.type='button';packageButton.textContent='DOWNLOAD ROBLOX PACKAGE ZIP';packageButton.onclick=()=>downloadPackage(asset.asset_id);el('exportStatus').appendChild(packageButton);const sourceButton=document.createElement('button');sourceButton.type='button';sourceButton.textContent='DOWNLOAD BLENDER SOURCE';sourceButton.onclick=()=>downloadSource(asset.asset_id);el('exportStatus').appendChild(sourceButton)}if(generatedObject){restoreGroupTransform();selectedMeshes.clear();gizmo.detach();scene.remove(generatedObject)}const onLoaded=(obj,clips=[])=>{animationClips=clips||[];if(animationMixer){animationMixer.stopAllAction();animationMixer=null}generatedObject=obj;generatedObject.name='Generated Creature';scene.add(generatedObject);scene.remove(bug);activeObject=generatedObject;const meshObjects=[];generatedObject.traverse(o=>{if(o.isMesh)meshObjects.push(o)});const treeEl=el('sceneTree');if(treeEl){treeEl.innerHTML='';const heading=document.createElement('div');heading.textContent='Generated Creature · '+meshObjects.length+' editable mesh parts';treeEl.appendChild(heading);meshObjects.slice(0,60).forEach(mesh=>{const part=document.createElement('button');part.type='button';part.textContent=mesh.name||'Mesh';part.onclick=()=>{activeObject=mesh;gizmo.attach(mesh);el('status').textContent='Selected part: '+(mesh.name||'Mesh')};treeEl.appendChild(part)})}gizmo.attach(generatedObject);const box=new THREE.Box3().setFromObject(generatedObject);const size=box.getSize(new THREE.Vector3());const center=box.getCenter(new THREE.Vector3());controls.target.copy(center);const span=Math.max(size.x,size.y,size.z,1);camera.position.copy(center).add(new THREE.Vector3(span*1.8,span*1.25,span*2.2));camera.near=Math.max(.01,span/100);camera.far=span*100;camera.updateProjectionMatrix();controls.update();const animSelect=el('animationSelect');if(animSelect){animSelect.innerHTML='';clips.forEach((clip,index)=>{const option=document.createElement('option');option.value=String(index);option.textContent=clip.name||('Animation '+(index+1));animSelect.appendChild(option)});animSelect.disabled=!clips.length;el('playAnimation').disabled=!clips.length}if(clips&&clips.length){animationMixer=new THREE.AnimationMixer(generatedObject);animationMixer.clipAction(clips[0]).play();el('status').textContent='RIGGED MODEL · '+clips.length+' ANIMATION CLIPS · '+clips[0].name+' PLAYING'}else el('status').textContent='MODEL LOADED · NO EMBEDDED ANIMATION'};if(asset.format==='glb'||asset.format==='fbx'){try{const response=await fetch(API_BASE+asset.download_url,{headers:{'X-Monsteria-Owner':OWNER_ID}});if(!response.ok)throw Error('Preview download rejected');const previewUrl=URL.createObjectURL(await response.blob());const release=()=>URL.revokeObjectURL(previewUrl);if(asset.format==='glb')new GLTFLoader().load(previewUrl,g=>{onLoaded(g.scene,g.animations);release()},undefined,e=>{release();el('status').textContent='Asset generated; preview load failed.'});else new FBXLoader().load(previewUrl,obj=>{onLoaded(obj,obj.animations);release()},undefined,e=>{release();el('status').textContent='Asset generated; preview load failed.'})}catch(e){el('status').textContent='Asset generated; preview load failed: '+e.message}}else if(asset.format==='blend')el('status').textContent='BLEND PROJECT READY · Download and open in Blender for the editable scene.';break}if(q.status==='failed'){refreshHistory();break}}if(!['completed','failed'].includes((await(await fetch(API_BASE+'/api/jobs/'+j.job_id,{headers:{'X-Monsteria-Owner':OWNER_ID}})).json()).status))el('status').textContent='Still processing. Check the job again shortly.'}catch(e){el('status').textContent='Build error: '+e.message+' — configure API_BASE and run the backend.'}finally{el('build').disabled=false}};const customAnimationButton=el('createCustomAnimation');
if(customAnimationButton){
 customAnimationButton.disabled=!currentJobId;
 customAnimationButton.onclick=async()=>{
  const description=el('customAnimationPrompt').value.trim();
  const name=el('customAnimationName').value.trim()||'Monsteria_Custom';
  if(!currentJobId||description.length<8){el('customAnimationStatus').textContent='Select a completed asset and describe the movement in at least 8 characters.';return}
  customAnimationButton.disabled=true;el('customAnimationStatus').textContent='Creating original Blender keyframes…';
  try{
   const response=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/animate',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({description,name,format:'glb'})});
   const queued=await response.json();if(!response.ok)throw Error(queued.detail||'Animation request failed');
   el('customAnimationStatus').textContent='Animation queued · '+queued.job_id;
   for(let attempt=0;attempt<120;attempt++){
    await new Promise(resolve=>setTimeout(resolve,2500));
    const statusResponse=await fetch(API_BASE+'/api/jobs/'+queued.job_id,{headers:{'X-Monsteria-Owner':OWNER_ID}});
    const job=await statusResponse.json();
    el('customAnimationStatus').textContent=(job.status||'').toUpperCase()+' · '+(job.message||'Authoring animation');
    if(job.status==='completed'){
     currentJobId=queued.job_id;asset=job.asset;syncRobloxExportButtons();refreshHistory();
     el('customAnimationStatus').textContent='CUSTOM ANIMATION READY · '+(job.animation?.object_tracks||0)+' object tracks · '+(job.animation?.rig_tracks||0)+' rig clips';
     const packageButton=document.createElement('button');packageButton.type='button';packageButton.textContent='DOWNLOAD ANIMATED ROBLOX PACKAGE';packageButton.onclick=()=>downloadPackage(asset.asset_id);el('customAnimationStatus').appendChild(packageButton);
     const sourceButton=document.createElement('button');sourceButton.type='button';sourceButton.textContent='DOWNLOAD BLENDER SOURCE';sourceButton.onclick=()=>downloadSource(asset.asset_id);el('customAnimationStatus').appendChild(sourceButton);
     const sourceNote=document.createElement('span');sourceNote.textContent=' The source file is also included in the ZIP.';el('customAnimationStatus').appendChild(sourceNote);
     break;
    }
    if(job.status==='failed')throw Error(job.message||'Animation authoring failed');
   }
  }catch(error){el('customAnimationStatus').textContent='Animation error: '+error.message}
  finally{customAnimationButton.disabled=!currentJobId}
 };
}

/* Exact, user-authored Blender keyframe editor. */
const authoredKeyframes=[];
function parseVectorField(id,label){
 const values=el(id).value.split(',').map(value=>Number(value.trim()));
 if(values.length!==3||values.some(value=>!Number.isFinite(value)))throw Error(label+' must be three comma-separated numbers.');
 return values;
}
function renderAuthoredKeyframes(){
 const list=el('keyframeList');if(!list)return;
 list.replaceChildren();
 if(!authoredKeyframes.length){list.textContent='No keyframes added.'}
 authoredKeyframes.forEach((frame,index)=>{
  const row=document.createElement('div');row.style.cssText='display:flex;justify-content:space-between;gap:8px;align-items:center;padding:6px;border-bottom:1px solid #304233';
  const label=document.createElement('span');label.textContent='F'+frame.frame+' · '+frame.target_type+' · '+frame.target+' · '+(frame.rotation_degrees?'rotation':'transform');label.style.cssText='overflow-wrap:anywhere;min-width:0';
  const remove=document.createElement('button');remove.type='button';remove.textContent='REMOVE';remove.onclick=()=>{authoredKeyframes.splice(index,1);renderAuthoredKeyframes()};
  row.append(label,remove);list.appendChild(row);
 });
 el('authorExactAnimation').disabled=!currentJobId||authoredKeyframes.length<2;
 el('exactAnimationStatus').textContent=authoredKeyframes.length+' authored keyframe(s) · at least 2 required.';
}
el('addKeyframe')?.addEventListener('click',()=>{
 try{
  const target=el('kfTarget').value.trim();if(!target)throw Error('Enter the exact object or bone name.');
  const frame=Number(el('kfFrame').value);if(!Number.isInteger(frame)||frame<1||frame>900)throw Error('Frame must be an integer from 1 to 900.');
  const type=el('kfTargetType').value;
  const item={target_type:type,target,frame,location:parseVectorField('kfLocation','Location'),rotation_degrees:parseVectorField('kfRotation','Rotation'),scale:parseVectorField('kfScale','Scale')};
  const armature=el('kfArmature').value.trim();if(type==='bone'&&armature)item.armature=armature;
  if(authoredKeyframes.length>=1000)throw Error('Maximum 1000 keyframes per animation.');
  authoredKeyframes.push(item);authoredKeyframes.sort((a,b)=>a.frame-b.frame);renderAuthoredKeyframes();
  el('kfFrame').value=String(Math.min(900,frame+10));
 }catch(error){el('exactAnimationStatus').textContent=error.message}
});
el('clearKeyframes')?.addEventListener('click',()=>{authoredKeyframes.length=0;renderAuthoredKeyframes()});
el('authorExactAnimation')?.addEventListener('click',async()=>{
 const button=el('authorExactAnimation');if(!currentJobId||authoredKeyframes.length<2)return;
 const fps=Number(el('kfFps').value),frameEnd=Number(el('kfEnd').value),looped=el('kfLooped').checked;
 if(!Number.isInteger(fps)||fps<12||fps>60||!Number.isInteger(frameEnd)||frameEnd<2||frameEnd>900){el('exactAnimationStatus').textContent='FPS must be 12–60 and end frame 2–900.';return}
 if(authoredKeyframes.some(frame=>frame.frame>frameEnd)){el('exactAnimationStatus').textContent='A keyframe is beyond the selected end frame.';return}
 button.disabled=true;el('exactAnimationStatus').textContent='Submitting exact per-frame transforms to Blender…';
 try{
  const response=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/author-animation',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({name:(el('customAnimationName').value.trim()||'Monsteria_Authored'),format:'glb',fps,frame_end:frameEnd,looped,keyframes:authoredKeyframes})});
  const queued=await response.json();if(!response.ok)throw Error(queued.detail||'Exact animation request failed');
  el('exactAnimationStatus').textContent='Exact animation queued · '+queued.job_id;
  for(let attempt=0;attempt<120;attempt++){
   await new Promise(resolve=>setTimeout(resolve,2500));
   const statusResponse=await fetch(API_BASE+'/api/jobs/'+queued.job_id,{headers:{'X-Monsteria-Owner':OWNER_ID}});
   const job=await statusResponse.json();
   el('exactAnimationStatus').textContent=(job.status||'').toUpperCase()+' · '+(job.message||'Writing Blender keyframes');
   if(job.status==='completed'){
    currentJobId=queued.job_id;asset=job.asset;syncRobloxExportButtons();refreshHistory();
    el('exactAnimationStatus').textContent='EXACT ANIMATION READY · '+(job.animation?.object_tracks||0)+' object tracks · '+(job.animation?.rig_tracks||0)+' rig tracks';
    const packageButton=document.createElement('button');packageButton.type='button';packageButton.textContent='DOWNLOAD ROBLOX PACKAGE ZIP';packageButton.onclick=()=>downloadPackage(asset.asset_id);el('exactAnimationStatus').appendChild(packageButton);
    const sourceButton=document.createElement('button');sourceButton.type='button';sourceButton.textContent='DOWNLOAD EDITABLE BLENDER SOURCE';sourceButton.onclick=()=>downloadSource(asset.asset_id);el('exactAnimationStatus').appendChild(sourceButton);
    syncAnimationPicker();
    break;
   }
   if(job.status==='failed')throw Error(job.message||'Exact animation failed');
  }
 }catch(error){el('exactAnimationStatus').textContent='Exact animation error: '+error.message}
 finally{button.disabled=!currentJobId||authoredKeyframes.length<2}
});

function syncRobloxExportButtons(){
 const ready=!!asset?.asset_id;
 ['downloadRbxm','downloadRobloxPackage','downloadMainAsset','downloadBlenderSource'].forEach(id=>{const button=el(id);if(button)button.disabled=!ready});
}
async function downloadNativeRbxm(id){
 const button=el('downloadRbxm');if(button)button.disabled=true;
 el('exportStatus').textContent='Preparing native Roblox model data…';
 try{
  const response=await fetch(API_BASE+'/api/assets/'+encodeURIComponent(id)+'/roblox/export-data',{headers:{'X-Monsteria-Owner':OWNER_ID}});
  const payload=await response.json();if(!response.ok)throw Error(payload.detail||'Roblox export data unavailable');
  const safeName=(payload.model_name||'Monsteria_Model').replace(/[^A-Za-z0-9_-]/g,'_').slice(0,64)||'Monsteria_Model';
  const result=await exportMonsteriaRbxm(payload,safeName);
  el('exportStatus').textContent='Native .rbxm created · '+result.parts+' mesh components · '+result.vertices.toLocaleString()+' vertices · '+(result.bytes/1024).toFixed(1)+' KB. The model includes an importer ModuleScript; follow the in-app Studio instructions to materialize its editable meshes.';
 }catch(error){el('exportStatus').textContent='RBXM export failed: '+error.message}
 finally{if(button)button.disabled=!asset?.asset_id}
}
el('downloadRbxm')?.addEventListener('click',()=>{if(asset?.asset_id)downloadNativeRbxm(asset.asset_id)});
el('downloadRobloxPackage')?.addEventListener('click',()=>{if(asset?.asset_id)downloadPackage(asset.asset_id)});
el('downloadMainAsset')?.addEventListener('click',()=>{if(asset?.asset_id)downloadAsset(asset.asset_id,asset.format)});
el('downloadBlenderSource')?.addEventListener('click',()=>{if(asset?.asset_id)downloadSource(asset.asset_id)});
el('prepare').onclick=async()=>{if(!asset){el('exportStatus').textContent='No completed asset yet.';return}try{const r=await fetch(API_BASE+'/api/assets/'+encodeURIComponent(asset.asset_id)+'/roblox/export-data',{headers:{'X-Monsteria-Owner':OWNER_ID}});const j=await r.json();if(!r.ok)throw Error(j.detail||'Export validation failed');el('exportStatus').textContent='Export ready · '+j.stats.parts+' parts · '+j.stats.vertices.toLocaleString()+' vertices · '+j.stats.triangles.toLocaleString()+' triangles. Choose EXPORT NATIVE ROBLOX MODEL to create the .rbxm file.'}catch(e){el('exportStatus').textContent=e.message}};
el('playAnimation').onclick=()=>{if(!animationMixer||!generatedObject)return;const index=Number(el('animationSelect').value)||0;const clips=animationClips;if(!clips||!clips.length){el('status').textContent='No animation clips in this asset.';return}animationMixer.stopAllAction();const clip=clips[Math.max(0,Math.min(index,clips.length-1))];animationMixer.clipAction(clip).reset().play();el('status').textContent='PLAYING · '+clip.name};
async function refreshHistory(){const box=el('jobHistory');if(!box)return;try{const r=await fetch(API_BASE+'/api/jobs?limit=12',{headers:{'X-Monsteria-Owner':OWNER_ID}});if(!r.ok)throw Error('History unavailable');const data=await r.json();box.innerHTML='';if(!data.jobs.length){box.textContent='No recent builds yet.';return}for(const job of data.jobs){const row=document.createElement('div');row.style.cssText='display:flex;justify-content:space-between;gap:8px;align-items:center;padding:7px 0;border-bottom:1px solid #304233';const info=document.createElement('span');info.textContent=(job.status||'').toUpperCase()+' · '+(job.design_summary||job.format||'Creature build');info.style.cssText='min-width:0;overflow-wrap:anywhere';row.appendChild(info);if(job.asset&&job.asset.download_url){const link=document.createElement('button');link.type='button';link.textContent='DOWNLOAD';link.onclick=()=>downloadAsset(job.asset.asset_id,job.asset.format);row.appendChild(link)}if(job.package&&job.package.download_url){const pack=document.createElement('button');pack.type='button';pack.textContent='ROBLOX ZIP';pack.onclick=()=>downloadPackage(job.asset.asset_id);row.appendChild(pack);if(job.source_blend||job.format==='blend'){const source=document.createElement('button');source.type='button';source.textContent='BLENDER SOURCE';source.onclick=()=>downloadSource(job.asset.asset_id);row.appendChild(source)}}box.appendChild(row)}}catch(e){box.textContent='Build history is unavailable while the backend is offline.'}}refreshHistory();syncRobloxExportButtons();
const editStatus=el('editStatus');
function updateEditStatus(message){if(editStatus)editStatus.textContent=message}
function restoreGroupTransform(){
 if(!groupPivot)return;
 gizmo.detach();
 for(const [mesh,parent] of groupParents){if(mesh?.parent===groupPivot&&parent)parent.attach(mesh);}
 groupPivot.parent?.remove(groupPivot);groupPivot=null;groupParents.clear();
}
function attachSelectionGizmo(){
 restoreGroupTransform();
 const targets=selectedMeshList();
 if(targets.length>1){
  let parent=scene;
  for(let candidate=targets[0].parent;candidate;candidate=candidate.parent){
   const containsAll=targets.every(mesh=>{for(let node=mesh.parent;node;node=node.parent){if(node===candidate)return true}return false});
   if(containsAll){parent=candidate;break}
  }
  groupPivot=new THREE.Group();groupPivot.name='Monsteria_GroupPivot';parent.add(groupPivot);
  scene.updateMatrixWorld(true);const bounds=new THREE.Box3();targets.forEach(mesh=>bounds.expandByObject(mesh));
  const center=bounds.getCenter(new THREE.Vector3());
  groupPivot.position.copy(parent===scene?center:parent.worldToLocal(center.clone()));
  targets.forEach(mesh=>{groupParents.set(mesh,mesh.parent);groupPivot.attach(mesh)});
  gizmo.attach(groupPivot);gizmo.enabled=true;gizmo.getHelper().visible=true;
 }else if(targets.length===1){gizmo.attach(targets[0])}
 else gizmo.detach();
}
gizmo.addEventListener('dragging-changed',event=>{
 controls.enabled=!event.value;
 if(!event.value&&groupPivot){restoreGroupTransform();attachSelectionGizmo();refreshEditableTree();}
});
function drawUVPreview(mesh=activeObject){
 const canvas=el('uvPreview'),status=el('uvStatus');if(!canvas||!status)return;
 const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);ctx.fillStyle='#101811';ctx.fillRect(0,0,w,h);
 ctx.strokeStyle='#293d2d';ctx.lineWidth=1;for(let i=0;i<=10;i++){const p=i*w/10;ctx.beginPath();ctx.moveTo(p,0);ctx.lineTo(p,h);ctx.stroke();ctx.beginPath();ctx.moveTo(0,p);ctx.lineTo(w,p);ctx.stroke()}
 const uv=mesh?.geometry?.attributes?.uv,pos=mesh?.geometry?.attributes?.position;
 if(!uv||!pos){status.textContent='No UV attribute found on selected mesh.';return}
 const index=mesh.geometry.index,triangles=index?Math.floor(index.count/3):Math.floor(pos.count/3);ctx.strokeStyle='#b9e58b';ctx.lineWidth=1.5;ctx.beginPath();
 for(let face=0;face<triangles;face++){const ids=index?[index.getX(face*3),index.getX(face*3+1),index.getX(face*3+2)]:[face*3,face*3+1,face*3+2];for(let k=0;k<3;k++){const a=uv.getXY(ids[k]),b=uv.getXY(ids[(k+1)%3]);ctx.moveTo(a.x*w,(1-a.y)*h);ctx.lineTo(b.x*w,(1-b.y)*h)}}ctx.stroke();status.textContent=(mesh.name||'Selected mesh')+' · '+uv.count+' UV vertices · '+triangles+' triangles · preview only';
}
function selectMesh(mesh,additive=false){
 if(!mesh||!mesh.isMesh)return;
 restoreGroupTransform();
 if(!additive){selectedMeshes.clear();selectedMeshes.add(mesh)}
 else if(selectedMeshes.has(mesh)){selectedMeshes.delete(mesh);if(activeObject===mesh)activeObject=[...selectedMeshes].pop()||editableParent();}
 else selectedMeshes.add(mesh);
 if(!additive||selectedMeshes.has(mesh))activeObject=mesh;
 attachSelectionGizmo();
 drawUVPreview(mesh);refreshEditableTree();updateEditStatus(selectedMeshes.size+' mesh(es) selected · '+(activeObject?.name||'No active mesh')+' is active.');
}
function selectedMeshList(){return [...selectedMeshes].filter(mesh=>mesh?.isMesh&&mesh.parent);}
function sceneMeshes(){const root=editableParent();const list=[];root.traverse(o=>{if(o.isMesh)list.push(o)});return list}
el('selectAllMeshes')?.addEventListener('click',()=>{restoreGroupTransform();selectedMeshes.clear();sceneMeshes().forEach(mesh=>selectedMeshes.add(mesh));activeObject=[...selectedMeshes].pop()||editableParent();attachSelectionGizmo();refreshEditableTree();updateEditStatus(selectedMeshes.size+' mesh parts selected.')});
el('clearMeshSelection')?.addEventListener('click',()=>{restoreGroupTransform();selectedMeshes.clear();activeObject=editableParent();gizmo.detach();refreshEditableTree();updateEditStatus('Selection cleared.')});
el('hideSelectedMeshes')?.addEventListener('click',()=>{const targets=selectedMeshList();targets.forEach(mesh=>mesh.visible=false);refreshEditableTree();updateEditStatus('Hidden '+targets.length+' selected mesh(es). Use SHOW ALL to restore visibility.')});
el('showAllMeshes')?.addEventListener('click',()=>{sceneMeshes().forEach(mesh=>mesh.visible=true);refreshEditableTree();updateEditStatus('All mesh parts are visible.')});
el('toggleMultiSelect').onclick=()=>{
 multiSelectMode=!multiSelectMode;
 el('toggleMultiSelect').textContent=multiSelectMode?'MULTI-SELECT ON · TAP MESHES':'ENABLE MULTI-SELECT';
 el('toggleMultiSelect').classList.toggle('selected',multiSelectMode);
 el('toggleMultiSelect').setAttribute('aria-pressed',String(multiSelectMode));
 updateEditStatus(multiSelectMode?'Multi-select enabled. Tap mesh rows to add/remove; tap the active target last.':'Multi-select disabled.');
};
async function runBoolean(operation,buttonId){
 const button=el(buttonId),targets=selectedMeshList();
 if(targets.length!==2){el('editModeStatus').textContent='Select exactly two meshes. Enable Multi-select, then tap two mesh rows.';return}
 const target=activeObject?.isMesh&&targets.includes(activeObject)?activeObject:targets[targets.length-1];
 const cutter=targets.find(mesh=>mesh!==target);
 if(!currentJobId){el('editModeStatus').textContent='Generate a Blender asset first. Local-only models cannot create server revisions.';return}
 button.disabled=true;
 try{
  await submitPersistentMeshEdit({object:target.name,action:'boolean',cutter:cutter.name,operation},'Boolean '+operation);
  el('editModeStatus').textContent='Boolean '+operation+' applied and saved as a new Blender revision.';
 }catch(error){el('editModeStatus').textContent='Boolean failed: '+error.message}
 finally{button.disabled=false}
}
el('booleanDifference').onclick=()=>runBoolean('DIFFERENCE','booleanDifference');
el('booleanUnion').onclick=()=>runBoolean('UNION','booleanUnion');
el('booleanIntersect').onclick=()=>runBoolean('INTERSECT','booleanIntersect');

function refreshEditableTree(){
 const tree=el('sceneTree');if(!tree)return;
 tree.innerHTML='';
 const rootObject=generatedObject||bug;
 const meshes=[];rootObject.traverse(o=>{if(o.isMesh)meshes.push(o)});
 const heading=document.createElement('div');heading.textContent=(generatedObject?'Generated model':'Starter model')+' · '+meshes.length+' mesh parts · '+selectedMeshList().length+' selected (Multi-select mode: tap to add/remove)';tree.appendChild(heading);
 meshes.slice(0,120).forEach(mesh=>{
  const row=document.createElement('button');row.type='button';row.textContent=mesh.name||'Mesh part';
  row.classList.toggle('multi-selected',selectedMeshes.has(mesh));row.setAttribute('aria-pressed',String(selectedMeshes.has(mesh)));row.onclick=event=>{selectMesh(mesh,event.shiftKey||multiSelectMode);if(el('partName'))el('partName').value=mesh.name||''};
  tree.appendChild(row);
 });
}
function editableParent(){return generatedObject||bug}
el('addPrimitive').onclick=()=>{
 restoreGroupTransform();
 const type=el('primitiveType').value;
 const geometry=(()=>{switch(type){
 case 'sphere':return new THREE.SphereGeometry(.48,48,32);
 case 'cube':return new THREE.BoxGeometry(.85,.85,.85,2,2,2);
 case 'cylinder':return new THREE.CylinderGeometry(.42,.42,.9,48,2);
 case 'cone':return new THREE.ConeGeometry(.48,.95,48,2);
 case 'torus':return new THREE.TorusGeometry(.48,.14,20,64);
 case 'torusKnot':return new THREE.TorusKnotGeometry(.36,.12,96,16,2,3);
 case 'plane':return new THREE.PlaneGeometry(1.2,1.2,12,12);
 case 'ring':return new THREE.RingGeometry(.24,.5,64,4);
 case 'icosphere':return new THREE.IcosahedronGeometry(.5,3);
 case 'capsule':return new THREE.CapsuleGeometry(.28,.55,8,24);
 default:throw new Error('Unsupported primitive type: '+type);
 }})();
 const material=new THREE.MeshStandardMaterial({color:el('partColor').value,roughness:.38,metalness:.08});
 const mesh=new THREE.Mesh(geometry,material);mesh.name='Custom_'+type[0].toUpperCase()+type.slice(1)+'_'+Date.now().toString().slice(-6);
 mesh.castShadow=true;mesh.receiveShadow=true;mesh.position.set(1.9,type==='plane'?0.04:1.15,.2);if(type==='plane')mesh.rotation.x=-Math.PI/2;
 editableParent().add(mesh);selectedMeshes.clear();selectedMeshes.add(mesh);activeObject=mesh;attachSelectionGizmo();gizmo.setMode('translate');gizmo.enabled=true;gizmo.getHelper().visible=true;
 refreshEditableTree();updateEditStatus('Added '+type+'. Use MOVE / ROTATE / SCALE to position it.');
};
el('roughness').addEventListener('input',()=>el('roughnessValue').textContent=el('roughness').value+'%');
el('metallic').addEventListener('input',()=>el('metallicValue').textContent=el('metallic').value+'%');
const materialPresets={plastic:{color:'#d7e5d0',roughness:28,metallic:0,transparent:false,opacity:1},metal:{color:'#aab5bf',roughness:22,metallic:92,transparent:false,opacity:1},rubber:{color:'#252a28',roughness:88,metallic:0,transparent:false,opacity:1},glass:{color:'#a8d9e8',roughness:5,metallic:0,transparent:true,opacity:.32},wood:{color:'#98633b',roughness:78,metallic:0,transparent:false,opacity:1},gold:{color:'#e4b84f',roughness:24,metallic:88,transparent:false,opacity:1}};
document.querySelectorAll('[data-material-preset]').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('[data-material-preset]').forEach(item=>item.classList.toggle('active',item===button));const preset=materialPresets[button.dataset.materialPreset];if(!preset)return;el('partColor').value=preset.color;el('roughness').value=String(preset.roughness);el('metallic').value=String(preset.metallic);el('roughnessValue').textContent=preset.roughness+'%';el('metallicValue').textContent=preset.metallic+'%';updateEditStatus(button.dataset.materialPreset.toUpperCase()+' preset loaded. Select APPLY MATERIAL to apply it to the selected mesh(es).')}));
el('resetMeshTransform')?.addEventListener('click',()=>{const targets=selectedMeshList();if(!targets.length&&activeObject?.isMesh)targets.push(activeObject);if(!targets.length){updateEditStatus('Select one or more mesh parts first.');return}restoreGroupTransform();targets.forEach(mesh=>{mesh.position.set(0,0,0);mesh.rotation.set(0,0,0);mesh.scale.set(1,1,1);mesh.updateMatrix();mesh.updateMatrixWorld(true)});attachSelectionGizmo();refreshEditableTree();updateEditStatus('Reset position, rotation and scale for '+targets.length+' mesh(es).')});
el('applyColor').onclick=()=>{
 if(!activeObject||!activeObject.isMesh){updateEditStatus('Select a mesh part first.');return}
 const roughness=Number(el('roughness').value)/100,metalness=Number(el('metallic').value)/100;
 const apply=material=>{const copy=material.clone();if(copy.color)copy.color.set(el('partColor').value);if('roughness'in copy)copy.roughness=roughness;if('metalness'in copy)copy.metalness=metalness;const preset=materialPresets[document.querySelector('[data-material-preset].active')?.dataset.materialPreset];if(preset){copy.transparent=!!preset.transparent;copy.opacity=preset.opacity??1;copy.depthWrite=!copy.transparent}copy.needsUpdate=true;return copy};
 const targets=selectedMeshList();if(!targets.length&&activeObject?.isMesh)targets.push(activeObject);
 targets.forEach(mesh=>{mesh.material=Array.isArray(mesh.material)?mesh.material.map(apply):apply(mesh.material)});
 updateEditStatus('Material applied to '+targets.length+' selected mesh(es) · roughness '+Math.round(roughness*100)+'% · metallic '+Math.round(metalness*100)+'%.');
};
el('applyMaterialToBlender').onclick=async()=>{
 if(!currentJobId){updateEditStatus('Generate a Blender asset in this session first.');return}
 if(!activeObject||!activeObject.isMesh){updateEditStatus('Select a mesh part first.');return}
 const edits=[{object:activeObject.name,action:'material_settings',color:el('partColor').value,roughness:Number(el('roughness').value)/100,metallic:Number(el('metallic').value)/100}];
 const button=el('applyMaterialToBlender');button.disabled=true;updateEditStatus('Sending PBR material settings to Blender…');
 try{
  const response=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/edit',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({edits,format:el('format').value})});
  const result=await response.json();if(!response.ok)throw Error(result.detail||'Blender revision request failed');
  updateEditStatus('Blender revision queued · '+result.job_id);
  for(let i=0;i<100;i++){
   await new Promise(resolve=>setTimeout(resolve,1500));
   const check=await fetch(API_BASE+'/api/jobs/'+result.job_id,{headers:{'X-Monsteria-Owner':OWNER_ID}});
   const job=await check.json();updateEditStatus((job.status||'').toUpperCase()+' · '+(job.message||'Applying material'));
   if(job.status==='completed'){currentJobId=result.job_id;asset=job.asset||asset;syncRobloxExportButtons();refreshHistory();updateEditStatus('PBR material saved in Blender revision · '+result.job_id);break}
   if(job.status==='failed'){throw Error(job.message||'Blender material revision failed')}
  }
 }catch(error){updateEditStatus('Blender material save failed: '+error.message)}
 finally{button.disabled=false}
};
el('duplicatePart').onclick=()=>{
 restoreGroupTransform();
 const targets=selectedMeshList();if(!targets.length&&activeObject?.isMesh)targets.push(activeObject);
 if(!targets.length){updateEditStatus('Select one or more mesh parts first.');return}
 const copies=targets.map((source,index)=>{const copy=source.clone();copy.geometry=source.geometry.clone();copy.name=(source.name||'Mesh')+'_Copy';copy.position.x+=.45+(index*.08);copy.material=Array.isArray(copy.material)?copy.material.map(m=>m.clone()):copy.material.clone();source.parent.add(copy);return copy});
 selectedMeshes.clear();copies.forEach(mesh=>selectedMeshes.add(mesh));activeObject=copies[copies.length-1];attachSelectionGizmo();refreshEditableTree();updateEditStatus('Duplicated '+copies.length+' mesh(es).');
};
el('deletePart').onclick=()=>{
 restoreGroupTransform();
 const targets=selectedMeshList();if(!targets.length&&activeObject?.isMesh)targets.push(activeObject);
 if(!targets.length){updateEditStatus('Select one or more mesh parts first.');return}
 gizmo.detach();const names=targets.map(mesh=>mesh.name||'Mesh');
 targets.forEach(mesh=>{mesh.parent?.remove(mesh);mesh.geometry?.dispose();if(Array.isArray(mesh.material))mesh.material.forEach(material=>material.dispose());else mesh.material?.dispose()});
 selectedMeshes.clear();activeObject=editableParent();attachSelectionGizmo();refreshEditableTree();updateEditStatus('Deleted '+targets.length+' mesh(es): '+names.slice(0,4).join(', ')+(names.length>4?'…':''));
};
el('exportScene').onclick=()=>{
 const exporter=new GLTFExporter();const rootObject=editableParent();
 const options={binary:true,onlyVisible:true,animations:animationClips||[],trs:false};
 updateEditStatus('Preparing editable scene GLB…');
 exporter.parse(rootObject,result=>{
  const blob=new Blob([result],{type:'model/gltf-binary'});const url=URL.createObjectURL(blob);
  const a=document.createElement('a');a.href=url;a.download='monsteria-edited-scene.glb';document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);updateEditStatus('GLB export complete · '+(blob.size/1024).toFixed(1)+' KB');
 },error=>{updateEditStatus('GLB export failed: '+(error?.message||error))},options);
};
refreshEditableTree();

el('modelFile').addEventListener('change',async event=>{
 const file=event.target.files?.[0];if(!file)return;
 const ext=file.name.toLowerCase().split('.').pop();updateEditStatus('Importing '+file.name+'…');
 try{
  const buffer=await file.arrayBuffer();
  const finish=(object,clips=[])=>{
   if(generatedObject){gizmo.detach();scene.remove(generatedObject)}
   scene.remove(bug);generatedObject=object;generatedObject.name=file.name;scene.add(generatedObject);
   if(animationMixer){animationMixer.stopAllAction();animationMixer=null}
   animationClips=clips||[];if(animationClips.length){animationMixer=new THREE.AnimationMixer(generatedObject);animationMixer.clipAction(animationClips[0]).play()}
   const box=new THREE.Box3().setFromObject(generatedObject);const size=box.getSize(new THREE.Vector3());const center=box.getCenter(new THREE.Vector3());controls.target.copy(center);
   const span=Math.max(size.x,size.y,size.z,1);camera.position.copy(center).add(new THREE.Vector3(span*1.8,span*1.25,span*2.2));camera.near=Math.max(.01,span/100);camera.far=span*100;camera.updateProjectionMatrix();controls.update();
   activeObject=generatedObject;gizmo.attach(generatedObject);refreshEditableTree();
   const select=el('animationSelect');select.innerHTML='';
   animationClips.forEach((clip,index)=>{const option=document.createElement('option');option.value=String(index);option.textContent=clip.name||('Animation '+(index+1));select.appendChild(option)});
   select.disabled=!animationClips.length;el('playAnimation').disabled=!animationClips.length;
   updateEditStatus('Imported '+file.name+' · '+animationClips.length+' animation clips · '+(box.isEmpty()?'No geometry detected':'ready to edit'));
  };
  if(ext==='fbx'){const object=new FBXLoader().parse(buffer,'');finish(object,object.animations||[])}
  else if(ext==='glb'||ext==='gltf'){new GLTFLoader().parse(buffer,'',g=>finish(g.scene,g.animations||[]),error=>updateEditStatus('Import failed: '+(error?.message||error)))}
  else updateEditStatus('Unsupported file. Choose GLB, GLTF or FBX.');
 }catch(error){updateEditStatus('Import failed: '+(error?.message||error))}
 event.target.value='';
});

function syncAnimationPicker(){
 const select=el('animationSelect');select.innerHTML='';
 animationClips.forEach((clip,index)=>{const option=document.createElement('option');option.value=String(index);option.textContent=clip.name||('Animation '+(index+1));select.appendChild(option)});
 select.disabled=!animationClips.length;el('playAnimation').disabled=!animationClips.length;
}
el('saveProject').onclick=()=>{
 try{
  const project={format:'monsteria-project',version:1,object:editableParent().toJSON(),animations:(animationClips||[]).map(clip=>THREE.AnimationClip.toJSON(clip)),camera:{position:camera.position.toArray(),target:controls.target.toArray(),zoom:camera.zoom}};
  const blob=new Blob([JSON.stringify(project)],{type:'application/json'});const url=URL.createObjectURL(blob);
  const a=document.createElement('a');a.href=url;a.download='monsteria-project.monsteria';document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);updateEditStatus('Project saved · '+(blob.size/1024).toFixed(1)+' KB. Keep the .monsteria file to reopen and continue editing.');
 }catch(error){updateEditStatus('Project save failed: '+(error?.message||error))}
};
el('projectFile').addEventListener('change',async event=>{
 const file=event.target.files?.[0];if(!file)return;
 if(file.size>80*1024*1024){updateEditStatus('Project is larger than the 80 MB import limit.');event.target.value='';return}
 updateEditStatus('Opening project '+file.name+'…');
 try{
  const data=JSON.parse(await file.text());
  if(data.format!=='monsteria-project'||data.version!==1||!data.object)throw Error('This is not a supported Monsteria project file.');
  const loaded=new THREE.ObjectLoader().parse(data.object);
  if(!loaded||!loaded.isObject3D)throw Error('Project scene data is invalid.');
  gizmo.detach();scene.remove(bug);if(generatedObject)scene.remove(generatedObject);
  generatedObject=loaded;generatedObject.name=generatedObject.name||'Monsteria Project';scene.add(generatedObject);activeObject=generatedObject;
  if(animationMixer){animationMixer.stopAllAction();animationMixer=null}
  animationClips=Array.isArray(data.animations)?data.animations.map(clip=>THREE.AnimationClip.parse(clip)):[];
  if(animationClips.length){animationMixer=new THREE.AnimationMixer(generatedObject);animationMixer.clipAction(animationClips[0]).play()}
  syncAnimationPicker();gizmo.attach(generatedObject);refreshEditableTree();
  if(data.camera?.position?.length===3){camera.position.fromArray(data.camera.position);if(data.camera.target?.length===3)controls.target.fromArray(data.camera.target);if(Number.isFinite(data.camera.zoom))camera.zoom=data.camera.zoom;camera.updateProjectionMatrix();controls.update()}
  else{const box=new THREE.Box3().setFromObject(generatedObject);const size=box.getSize(new THREE.Vector3());const center=box.getCenter(new THREE.Vector3());const span=Math.max(size.x,size.y,size.z,1);controls.target.copy(center);camera.position.copy(center).add(new THREE.Vector3(span*1.8,span*1.25,span*2.2));camera.updateProjectionMatrix();controls.update()}
  updateEditStatus('Project opened · '+file.name+' · '+animationClips.length+' animation clips. Continue editing or export GLB.');
 }catch(error){updateEditStatus('Could not open project: '+(error?.message||error))}
 event.target.value='';
});
el('renamePart').onclick=()=>{
 if(!activeObject||!activeObject.isMesh){updateEditStatus('Select a mesh part first.');return}
 const name=el('partName').value.trim();if(!name){updateEditStatus('Enter a name for the selected mesh.');return}
 activeObject.name=name;refreshEditableTree();updateEditStatus('Renamed selected mesh to '+name+'.');
};
el('focusPart').onclick=()=>{
 if(!activeObject){updateEditStatus('Select an object first.');return}
 const box=new THREE.Box3().setFromObject(activeObject);if(box.isEmpty()){updateEditStatus('Selected object has no visible geometry.');return}
 const size=box.getSize(new THREE.Vector3());const center=box.getCenter(new THREE.Vector3());const span=Math.max(size.x,size.y,size.z,.2);
 const direction=camera.position.clone().sub(controls.target);if(direction.lengthSq()<.001)direction.set(1,1,1);direction.normalize();
 controls.target.copy(center);camera.position.copy(center).add(direction.multiplyScalar(span*2.5));camera.near=Math.max(.01,span/100);camera.far=Math.max(100,span*100);camera.updateProjectionMatrix();controls.update();
 updateEditStatus('Camera focused on '+(activeObject.name||'selected object')+'.');
};

let sculptEnabled=false,sculptPointerDown=false;const touchedSculptMeshes=new Set();
const adjacencyCache=new WeakMap();
const sculptBrush=new THREE.Mesh(new THREE.TorusGeometry(1,.012,8,48),new THREE.MeshBasicMaterial({color:0xe8c56c,transparent:true,opacity:.85,depthTest:false}));
sculptBrush.visible=false;sculptBrush.renderOrder=999;scene.add(sculptBrush);
function setSculptEnabled(enabled){
 sculptEnabled=enabled;sculptPointerDown=false;const activeTool=document.querySelector('[data-tool].selected')?.dataset.tool||'select';gizmo.enabled=!enabled&&activeTool!=='select';gizmo.getHelper().visible=!enabled&&activeTool!=='select';
 controls.enabled=!enabled;sculptBrush.visible=false;
 el('sculptToggle').textContent=enabled?'DISABLE SCULPT BRUSH':'ENABLE SCULPT BRUSH';
 el('sculptToggle').classList.toggle('selected',enabled);
 renderer.domElement.style.cursor=enabled?'crosshair':'';
 updateEditStatus(enabled?'Sculpt enabled · drag directly over a selected mesh.':'Sculpt disabled.');
}
el('sculptToggle').onclick=()=>setSculptEnabled(!sculptEnabled);
el('brushSize').addEventListener('input',()=>el('brushSizeValue').textContent=(Number(el('brushSize').value)/100).toFixed(2));
el('brushStrength').addEventListener('input',()=>el('brushStrengthValue').textContent=el('brushStrength').value+'%');
function prepareSculptMesh(mesh){
 if(!mesh?.isMesh||!mesh.geometry?.attributes?.position)return false;
 if(mesh.geometry.attributes.position.count>120000){updateEditStatus('This mesh is too dense for live sculpting on mobile. Use a lower-poly mesh.');return false}
 if(!mesh.userData.monsteriaSculptReady){
  let geometry=mesh.geometry.clone();
  if(!geometry.index)geometry=mergeVertices(geometry,1e-4);
  geometry.computeVertexNormals();geometry.computeBoundingBox();geometry.computeBoundingSphere();
  mesh.geometry=geometry;mesh.userData.monsteriaSculptReady=true;
 }
 return true;
}
function getVertexAdjacency(geometry){
 if(adjacencyCache.has(geometry))return adjacencyCache.get(geometry);
 const count=geometry.attributes.position.count,neighbors=Array.from({length:count},()=>new Set()),idx=geometry.index?.array;
 if(idx){for(let i=0;i<idx.length;i+=3){const a=idx[i],b=idx[i+1],c=idx[i+2];neighbors[a].add(b);neighbors[a].add(c);neighbors[b].add(a);neighbors[b].add(c);neighbors[c].add(a);neighbors[c].add(b)}}
 else for(let i=0;i+2<count;i+=3){neighbors[i].add(i+1);neighbors[i].add(i+2);neighbors[i+1].add(i);neighbors[i+1].add(i+2);neighbors[i+2].add(i);neighbors[i+2].add(i+1)}
 const result=neighbors.map(set=>Array.from(set));adjacencyCache.set(geometry,result);return result;
}
function sculptAt(mesh,hit){
 if(!prepareSculptMesh(mesh))return;touchedSculptMeshes.add(mesh);
 const geometry=mesh.geometry,position=geometry.attributes.position,normal=geometry.attributes.normal;
 if(!normal)return;
 const radius=Number(el('brushSize').value)/100,strength=Number(el('brushStrength').value)/100,mode=el('sculptMode').value;
 mesh.updateWorldMatrix(true,false);const normalMatrix=new THREE.Matrix3().getNormalMatrix(mesh.matrixWorld),inverse=mesh.matrixWorld.clone().invert();
 const worldPoint=new THREE.Vector3(),worldNormal=new THREE.Vector3(),localPoint=new THREE.Vector3(),localNormal=new THREE.Vector3();
 const adjacency=mode==='smooth'?getVertexAdjacency(geometry):null;
 const source=mode==='smooth'?position.array.slice():null;
 let changed=0;
 for(let i=0;i<position.count;i++){
  worldPoint.fromBufferAttribute(position,i).applyMatrix4(mesh.matrixWorld);
  const distance=worldPoint.distanceTo(hit.point);if(distance>=radius)continue;
  const falloff=1-distance/radius,weight=falloff*falloff*strength;
  if(mode==='smooth'){
   const links=adjacency[i];if(!links.length)continue;
   let ax=0,ay=0,az=0;for(const j of links){ax+=source[j*3];ay+=source[j*3+1];az+=source[j*3+2]}
   const n=links.length,blend=Math.min(.45,weight*.45);
   position.setXYZ(i,source[i*3]+(ax/n-source[i*3])*blend,source[i*3+1]+(ay/n-source[i*3+1])*blend,source[i*3+2]+(az/n-source[i*3+2])*blend);changed++;continue;
  }
  worldNormal.fromBufferAttribute(normal,i).applyMatrix3(normalMatrix).normalize();
  if(mode==='inflate'){
   worldPoint.addScaledVector(worldNormal,(.018+strength*.045)*weight);
  }else{
   const signed=worldPoint.clone().sub(hit.point).dot(hit.normal);
   worldPoint.addScaledVector(hit.normal,-signed*weight*.6);
  }
  localPoint.copy(worldPoint).applyMatrix4(inverse);position.setXYZ(i,localPoint.x,localPoint.y,localPoint.z);changed++;
 }
 if(changed){position.needsUpdate=true;geometry.computeBoundingSphere();sculptBrush.position.copy(hit.point);sculptBrush.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),hit.normal);sculptBrush.scale.setScalar(radius);sculptBrush.visible=true}
}
renderer.domElement.addEventListener('pointerdown',event=>{if(sculptEnabled){sculptPointerDown=true;renderer.domElement.setPointerCapture?.(event.pointerId)}});
renderer.domElement.addEventListener('pointermove',event=>{
 if(!sculptEnabled)return;
 const rect=renderer.domElement.getBoundingClientRect();pointer.x=((event.clientX-rect.left)/rect.width)*2-1;pointer.y=-((event.clientY-rect.top)/rect.height)*2+1;
 raycaster.setFromCamera(pointer,camera);
 if(sculptPointerDown&&(event.buttons&1)&&activeObject){
  const hits=raycaster.intersectObject(activeObject,true);
  if(hits.length&&hits[0].object.isMesh)sculptAt(hits[0].object,hits[0]);
 }else if(activeObject){
  const hits=raycaster.intersectObject(activeObject,true);
  if(hits.length){const hit=hits[0];sculptBrush.position.copy(hit.point);sculptBrush.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),hit.normal);sculptBrush.scale.setScalar(Number(el('brushSize').value)/100);sculptBrush.visible=true}else sculptBrush.visible=false;
 }
});
function finishSculptStroke(){
 if(!sculptPointerDown)return;sculptPointerDown=false;
 for(const mesh of touchedSculptMeshes){mesh.geometry.computeVertexNormals();mesh.geometry.computeBoundingBox();mesh.geometry.computeBoundingSphere()}
 if(touchedSculptMeshes.size)refreshEditableTree();touchedSculptMeshes.clear();
 updateEditStatus('Sculpt stroke applied to mesh vertices.');
}
renderer.domElement.addEventListener('pointerup',finishSculptStroke);
renderer.domElement.addEventListener('pointercancel',finishSculptStroke);
renderer.domElement.addEventListener('pointerleave',()=>{if(!sculptPointerDown)sculptBrush.visible=false});

let meshEditMode='object',meshSelection=null,meshOperationHistory=[],persistentRevisionHistory=[];
const editMarkerMaterial=new THREE.MeshBasicMaterial({color:0xffd36b,depthTest:false});
const vertexMarker=new THREE.Mesh(new THREE.SphereGeometry(.035,12,10),editMarkerMaterial);vertexMarker.visible=false;vertexMarker.renderOrder=1001;scene.add(vertexMarker);
const edgeMarker=new THREE.Line(new THREE.BufferGeometry(),new THREE.LineBasicMaterial({color:0x68d8ff,depthTest:false}));edgeMarker.visible=false;edgeMarker.renderOrder=1001;scene.add(edgeMarker);
const faceMarker=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshBasicMaterial({color:0xffcf62,transparent:true,opacity:.32,side:THREE.DoubleSide,depthTest:false,polygonOffset:true,polygonOffsetFactor:-2}));faceMarker.visible=false;faceMarker.renderOrder=1000;scene.add(faceMarker);
function setMeshEditMode(mode){
 meshEditMode=mode;meshSelection=null;vertexMarker.visible=edgeMarker.visible=faceMarker.visible=false;
 document.querySelectorAll('[data-edit-mode]').forEach(button=>button.classList.toggle('selected',button.dataset.editMode===mode));
 const sculptWasOn=sculptEnabled;if(sculptWasOn)setSculptEnabled(false);
 if(mode==='object'){
  gizmo.enabled=document.querySelector('[data-tool].selected')?.dataset.tool!=='select';
  gizmo.getHelper().visible=gizmo.enabled;
  controls.enabled=true;
 }else{
  gizmo.detach();gizmo.enabled=false;gizmo.getHelper().visible=false;controls.enabled=false;
 }
 el('editModeStatus').textContent=mode.toUpperCase()+' MODE · '+(mode==='face'?'Tap a triangle face, then Extrude or Inset.':mode==='vertex'?'Tap near a vertex to select it.':'Tap near an edge to select it.');
}
document.querySelectorAll('[data-edit-mode]').forEach(button=>button.addEventListener('click',()=>setMeshEditMode(button.dataset.editMode)));
el('extrudeDistance').addEventListener('input',()=>el('extrudeValue').textContent=(Number(el('extrudeDistance').value)/100).toFixed(2));
el('insetAmount').addEventListener('input',()=>el('insetValue').textContent=el('insetAmount').value+'%');
function getTriangleLocal(mesh,faceIndex){
 const geometry=mesh.geometry,position=geometry?.attributes?.position;if(!position||!Number.isInteger(faceIndex))return null;
 const indices=geometry.index,ids=indices?[indices.getX(faceIndex*3),indices.getX(faceIndex*3+1),indices.getX(faceIndex*3+2)]:[faceIndex*3,faceIndex*3+1,faceIndex*3+2];
 if(ids.some(id=>id>=position.count))return null;
 return ids.map(id=>new THREE.Vector3().fromBufferAttribute(position,id));
}
function showMeshElementSelection(mesh,hit,mode){
 const triangle=getTriangleLocal(mesh,hit.faceIndex);if(!triangle)return;
 mesh.updateWorldMatrix(true,false);const world=triangle.map(v=>v.clone().applyMatrix4(mesh.matrixWorld));
 meshSelection={mesh,faceIndex:hit.faceIndex,triangle};
 vertexMarker.visible=edgeMarker.visible=faceMarker.visible=false;
 if(mode==='face'){
  const geometry=new THREE.BufferGeometry().setFromPoints(world);geometry.setIndex([0,1,2]);geometry.computeVertexNormals();faceMarker.geometry.dispose();faceMarker.geometry=geometry;faceMarker.visible=true;
 }else if(mode==='vertex'){
  const localHit=mesh.worldToLocal(hit.point.clone());let best=0,bestDistance=Infinity;
  triangle.forEach((v,i)=>{const d=v.distanceToSquared(localHit);if(d<bestDistance){bestDistance=d;best=i}});
  meshSelection.vertexIndex=mesh.geometry.index?mesh.geometry.index.getX(hit.faceIndex*3+best):hit.faceIndex*3+best;
  vertexMarker.position.copy(world[best]);vertexMarker.visible=true;
 }else if(mode==='edge'){
  const point=hit.point;let best=0,bestDistance=Infinity;
  for(let i=0;i<3;i++){const a=world[i],b=world[(i+1)%3],ab=b.clone().sub(a);const t=THREE.MathUtils.clamp(point.clone().sub(a).dot(ab)/Math.max(ab.lengthSq(),1e-9),0,1);const d=a.clone().addScaledVector(ab,t).distanceToSquared(point);if(d<bestDistance){bestDistance=d;best=i}}
  const edgePoints=[world[best],world[(best+1)%3]];meshSelection.edgeLocal=[triangle[best].clone(),triangle[(best+1)%3].clone()];meshSelection.edgeNormal=triangle[1].clone().sub(triangle[0]).cross(triangle[2].clone().sub(triangle[0])).normalize();edgeMarker.geometry.dispose();edgeMarker.geometry=new THREE.BufferGeometry().setFromPoints(edgePoints);edgeMarker.visible=true;
 }
 el('editModeStatus').textContent=mode.toUpperCase()+' SELECTED · '+(mesh.name||'Mesh')+' · face '+hit.faceIndex+(meshSelection.vertexIndex!==undefined?' · vertex '+meshSelection.vertexIndex:'');
}
function makeOperationMesh(parent,positions,name,sourceMaterial){
 const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));geometry.computeVertexNormals();geometry.computeBoundingBox();geometry.computeBoundingSphere();
 const material=(Array.isArray(sourceMaterial)?sourceMaterial[0]:sourceMaterial)?.clone()||new THREE.MeshStandardMaterial({color:0x8eaa70,roughness:.5});
 const mesh=new THREE.Mesh(geometry,material);mesh.name=name;mesh.castShadow=true;mesh.receiveShadow=true;parent.add(mesh);meshOperationHistory.push(mesh);activeObject=parent;gizmo.attach(parent);refreshEditableTree();return mesh;
}
async function inspectBackendMesh(mesh){
 if(!currentJobId)throw Error('Generate a Blender model first. Imported local-only models cannot create server revisions.');
 const response=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/inspect?object_name='+encodeURIComponent(mesh.name||'')+'&limit=250&face_limit=250&edge_limit=250',{headers:{'X-Monsteria-Owner':OWNER_ID}});
 const data=await response.json();if(!response.ok)throw Error(data.detail||'Could not inspect Blender mesh');
 const info=data.inspection?.objects?.[0];if(!info)throw Error('Selected mesh was not found in Blender asset');return info;
}
async function findBackendFace(mesh,triangle){
 const info=await inspectBackendMesh(mesh);const vertexMap=new Map(),faces=[];
 const pages=Math.ceil(Math.max(info.vertices,info.faces)/250);
 for(let page=0;page<pages;page++){
  const start=page*250;
  const r=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/inspect?object_name='+encodeURIComponent(mesh.name||'')+'&start_index='+start+'&limit=250&face_start='+start+'&face_limit=250',{headers:{'X-Monsteria-Owner':OWNER_ID}});
  const d=await r.json();if(!r.ok)throw Error(d.detail||'Face mapping failed');
  const obj=d.inspection?.objects?.[0];if(!obj)break;
  for(const v of obj.vertex_page?.vertices||[])vertexMap.set(v.index,new THREE.Vector3(...v.co));
  faces.push(...(obj.face_page?.faces||[]));
 }
 const normal=triangle[1].clone().sub(triangle[0]).cross(triangle[2].clone().sub(triangle[0])).normalize();
 let best=null,scoreBest=Infinity;
 for(const face of faces){
  const coords=(face.vertex_indices||[]).map(index=>vertexMap.get(index)).filter(Boolean);
  if(coords.length<3)continue;
  let maxDistance=0;
  for(const point of triangle){let nearest=Infinity;for(const coord of coords)nearest=Math.min(nearest,coord.distanceTo(point));maxDistance=Math.max(maxDistance,nearest)}
  const faceNormal=new THREE.Vector3(...face.normal),score=maxDistance+(1-Math.abs(faceNormal.dot(normal)))*.02;
  if(score<scoreBest){scoreBest=score;best=face}
 }
 const diag=new THREE.Box3().setFromObject(mesh).getSize(new THREE.Vector3()).length();
 if(!best||scoreBest>Math.max(.01,diag*.01))throw Error('Could not safely match selected preview triangle to Blender polygon; no edit submitted.');
 return best.index;
}
async function findBackendVertex(mesh,vertexIndex){
 const target=new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position,vertexIndex),info=await inspectBackendMesh(mesh);
 let best=null,bestD=Infinity;
 for(let start=0;start<info.vertices;start+=250){
  const r=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/inspect?object_name='+encodeURIComponent(mesh.name||'')+'&start_index='+start+'&limit=250&face_limit=1',{headers:{'X-Monsteria-Owner':OWNER_ID}});
  const d=await r.json();if(!r.ok)throw Error(d.detail||'Vertex mapping failed');
  const vertices=d.inspection?.objects?.[0]?.vertex_page?.vertices||[];
  for(const v of vertices){const dist=new THREE.Vector3(...v.co).distanceToSquared(target);if(dist<bestD){bestD=dist;best=v}}
  if(vertices.length<250)break;
 }
 const diag=new THREE.Box3().setFromObject(mesh).getSize(new THREE.Vector3()).length();
 if(!best||Math.sqrt(bestD)>Math.max(.01,diag*.01))throw Error('Could not safely match selected preview vertex to Blender topology; no edit submitted.');
 return best.index;
}
async function findBackendEdge(mesh,edgeLocal){
 const position=mesh.geometry.attributes.position;
 const nearest=point=>{let index=0,distance=Infinity;for(let i=0;i<position.count;i++){const d=new THREE.Vector3().fromBufferAttribute(position,i).distanceToSquared(point);if(d<distance){distance=d;index=i}}return index};
 const endpoints=await Promise.all(edgeLocal.map(point=>findBackendVertex(mesh,nearest(point))));
 const wanted=[...endpoints].sort((a,b)=>a-b),info=await inspectBackendMesh(mesh);
 for(let start=0;start<info.edges;start+=250){
  const response=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/inspect?object_name='+encodeURIComponent(mesh.name||'')+'&edge_start='+start+'&edge_limit=250',{headers:{'X-Monsteria-Owner':OWNER_ID}});
  const data=await response.json();if(!response.ok)throw Error(data.detail||'Edge mapping failed');
  const edges=data.inspection?.objects?.[0]?.edge_page?.edges||[];
  const found=edges.find(edge=>{const pair=[...edge.vertex_indices].sort((a,b)=>a-b);return pair[0]===wanted[0]&&pair[1]===wanted[1]});
  if(found)return found.index;
  if(edges.length<250)break;
 }
 throw Error('Could not safely match selected preview edge to Blender topology; no edit submitted.');
}
async function reloadRevisionPreview(nextAsset){
 const previousSelectionName=activeObject?.isMesh?activeObject.name:null;
 const r=await fetch(API_BASE+'/api/assets/'+nextAsset.asset_id+'/download',{headers:{'X-Monsteria-Owner':OWNER_ID}});if(!r.ok)throw Error('Revision saved, but preview download failed');
 const buffer=await r.arrayBuffer();
 const loaded=(object,clips=[])=>{gizmo.detach();if(generatedObject)scene.remove(generatedObject);scene.remove(bug);generatedObject=object;generatedObject.name='Generated Creature';scene.add(object);animationClips=clips||[];if(animationMixer){animationMixer.stopAllAction();animationMixer=null}if(animationClips.length){animationMixer=new THREE.AnimationMixer(object);animationMixer.clipAction(animationClips[0]).play()}let restored=null;if(previousSelectionName)object.traverse(node=>{if(!restored&&node.isMesh&&node.name===previousSelectionName)restored=node});activeObject=restored||object;selectedMeshes.clear();if(restored)selectedMeshes.add(restored);refreshEditableTree();gizmo.attach(restored||object);syncAnimationPicker()};
 if(nextAsset.format==='glb')new GLTFLoader().parse(buffer,'',g=>loaded(g.scene,g.animations),e=>updateEditStatus('Preview reload failed: '+e.message));
 else if(nextAsset.format==='fbx')loaded(new FBXLoader().parse(buffer,''),[]);
}
async function submitPersistentMeshEdit(edit,label){
 const r=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/edit',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({edits:[edit],format:asset?.format||el('format').value})});
 const q=await r.json();if(!r.ok)throw Error(q.detail||'Blender revision request failed');
 const previousJobId=currentJobId;
 for(let i=0;i<200;i++){await new Promise(resolve=>setTimeout(resolve,1500));const check=await fetch(API_BASE+'/api/jobs/'+q.job_id,{headers:{'X-Monsteria-Owner':OWNER_ID}}),job=await check.json();updateEditStatus((job.status||'').toUpperCase()+' · '+(job.message||label));if(job.status==='failed')throw Error(job.message||'Blender revision failed');if(job.status==='completed'){persistentRevisionHistory.push(previousJobId);currentJobId=q.job_id;asset=job.asset||asset;syncRobloxExportButtons();refreshHistory();if(asset?.format==='glb'||asset?.format==='fbx')await reloadRevisionPreview(asset);return job}}
 throw Error('Revision is still processing. Check Recent Builds shortly.');
}
async function toggleModifierInStack(name,enabled){
 try{
  await submitPersistentMeshEdit({object:activeObject.name,action:'modifier_toggle',modifier_name:name,show_viewport:enabled,show_render:enabled},'Toggling modifier');
  await refreshModifierStack();el('modifierStatus').textContent=name+' is now '+(enabled?'enabled':'disabled')+' in viewport and render.';
 }catch(error){el('modifierStatus').textContent='Modifier toggle failed: '+error.message}
}
async function moveModifierInStack(name,targetIndex){
 try{
  await submitPersistentMeshEdit({object:activeObject.name,action:'modifier_move',modifier_name:name,target_index:targetIndex},'Reordering modifier stack');
  await refreshModifierStack();el('modifierStatus').textContent='Moved '+name+' to stack position '+(targetIndex+1)+'.';
 }catch(error){el('modifierStatus').textContent='Modifier reorder failed: '+error.message}
}
async function refreshModifierStack(){
 const box=el('modifierStackList');
 if(!currentJobId||!activeObject?.isMesh){box.textContent='Select a generated Blender mesh first.';return}
 box.textContent='Reading Blender modifier stack…';
 try{
  const response=await fetch(API_BASE+'/api/jobs/'+currentJobId+'/inspect?object_name='+encodeURIComponent(activeObject.name||'')+'&limit=1&face_limit=1',{headers:{'X-Monsteria-Owner':OWNER_ID}});
  const data=await response.json();if(!response.ok)throw Error(data.detail||'Modifier inspection failed');
  const info=data.inspection?.objects?.[0];if(!info)throw Error('Selected mesh was not found in the Blender source');
  const modifiers=info.modifiers||[];box.replaceChildren();
  if(!modifiers.length){box.textContent='No modifiers on '+info.name+'.';return}
  modifiers.forEach((modifier,index)=>{
   const item=document.createElement('div');item.style.cssText='display:flex;gap:4px;align-items:center;margin:4px 0';
   const row=document.createElement('button');row.type='button';row.className='secondary';row.style.cssText='flex:1;text-align:left;min-width:0';
   row.textContent=(index+1)+'. '+modifier.name+' · '+modifier.type+' · '+(modifier.show_viewport?'VIEW ON':'VIEW OFF');
   row.onclick=()=>{el('modifierApplyName').value=modifier.name;el('modifierStatus').textContent='Selected '+modifier.name+' · apply or reorder this modifier.'};
   const toggle=document.createElement('button');toggle.type='button';toggle.className='secondary';toggle.textContent=modifier.show_viewport?'ON':'OFF';toggle.title='Toggle viewport and render';toggle.onclick=()=>toggleModifierInStack(modifier.name,!modifier.show_viewport);
   const up=document.createElement('button');up.type='button';up.className='secondary';up.textContent='↑';up.title='Move modifier up';up.disabled=index===0;
   up.onclick=()=>moveModifierInStack(modifier.name,index-1);
   const down=document.createElement('button');down.type='button';down.className='secondary';down.textContent='↓';down.title='Move modifier down';down.disabled=index===modifiers.length-1;
   down.onclick=()=>moveModifierInStack(modifier.name,index+1);
   item.append(row,toggle,up,down);box.appendChild(item);
  });
  el('modifierStatus').textContent=modifiers.length+' real Blender modifier(s) on '+info.name+'. Use arrows to reorder the non-destructive stack.';
 }catch(error){box.textContent='Modifier stack unavailable: '+error.message}
}
el('uvMargin')?.addEventListener('input',()=>{el('uvMarginValue').textContent=(Number(el('uvMargin').value)/1000).toFixed(3)});
el('unwrapBlenderUV')?.addEventListener('click',async()=>{
 if(!currentJobId||!activeObject?.isMesh){el('blenderUVStatus').textContent='Generate a Blender asset and select a mesh first.';return}
 const button=el('unwrapBlenderUV');button.disabled=true;
 try{
  const method=el('uvProjectionMethod').value,margin=Number(el('uvMargin').value)/1000;
  const result=await submitPersistentMeshEdit({object:activeObject.name,action:'uv_unwrap',method,margin},'Generating '+method+' UVs');
  const edit=result.edit_result?.edits?.[0];
  el('blenderUVStatus').textContent='UV unwrap saved · '+(edit?.uv_map||'UV map')+' · '+(edit?.loops||0)+' UV loops · '+method+' projection.';
  await refreshModifierStack();
 }catch(error){el('blenderUVStatus').textContent='UV unwrap failed: '+error.message}
 finally{button.disabled=false}
});
el('refreshModifiers')?.addEventListener('click',refreshModifierStack);
el('modifierType')?.addEventListener('change',()=>{
 const type=el('modifierType').value;
 const defaults={BEVEL:[.1,3],SUBSURF:[.1,2],SOLIDIFY:[.1,1],ARRAY:[1,2],MIRROR:[.1,1],DECIMATE:[.5,1],WIREFRAME:[.03,1],SMOOTH:[.5,3],WEIGHTED_NORMAL:[.1,1],TRIANGULATE:[.1,1],DISPLACE:[.15,1],REMESH:[.05,1],SIMPLE_DEFORM:[.25,1]};
 const value=defaults[type]||[.1,1];el('modifierValue').value=value[0];el('modifierSteps').value=value[1];
});
el('addModifier')?.addEventListener('click',async()=>{
 if(!currentJobId||!activeObject?.isMesh){el('modifierStatus').textContent='Generate a Blender asset and select one mesh first.';return}
 const type=el('modifierType').value,value=Number(el('modifierValue').value),steps=Math.round(Number(el('modifierSteps').value));
 const settings={
  BEVEL:{width:value,segments:steps},SUBSURF:{levels:steps,render_levels:Math.min(5,steps)},
  SOLIDIFY:{thickness:value,offset:0},ARRAY:{count:steps,relative_offset:[1.2,0,0]},
  MIRROR:{use_axis:[true,false,false]},DECIMATE:{ratio:value},
  WIREFRAME:{thickness:value},SMOOTH:{factor:Math.min(1,value),iterations:steps},
  WEIGHTED_NORMAL:{},TRIANGULATE:{},
  DISPLACE:{strength:value,mid_level:.5,direction:'NORMAL'},
  REMESH:{mode:'VOXEL',voxel_size:Math.max(.001,Math.min(1,value)),use_smooth_shade:true},
  SIMPLE_DEFORM:{deform_method:'TWIST',factor:value,limits:[0,1],lock_x:false,lock_y:false,lock_z:false}
 }[type];
 const button=el('addModifier');button.disabled=true;el('modifierStatus').textContent='Adding real '+type+' modifier to Blender…';
 try{
  const result=await submitPersistentMeshEdit({object:activeObject.name,action:'modifier_add',modifier_type:type,settings},'Adding '+type+' modifier');
  const edit=result.edit_result?.edits?.[0];if(edit?.modifier)el('modifierApplyName').value=edit.modifier;
  await refreshModifierStack();el('modifierStatus').textContent=type+' added as a non-destructive Blender modifier. Native .blend preserves the stack.';
 }catch(error){el('modifierStatus').textContent='Modifier failed: '+error.message}
 finally{button.disabled=false}
});
el('applyModifier')?.addEventListener('click',async()=>{
 if(!currentJobId||!activeObject?.isMesh){el('modifierStatus').textContent='Select a generated Blender mesh first.';return}
 const name=el('modifierApplyName').value.trim();if(!name){el('modifierStatus').textContent='Select a modifier from the stack first.';return}
 if(!confirm('Apply '+name+' to a new Blender revision? The previous revision will remain available.'))return;
 const button=el('applyModifier');button.disabled=true;
 try{
  await submitPersistentMeshEdit({object:activeObject.name,action:'modifier_apply',modifier_name:name},'Applying '+name);
  el('modifierApplyName').value='';await refreshModifierStack();el('modifierStatus').textContent=name+' applied to a new revision. Previous revision preserved.';
 }catch(error){el('modifierStatus').textContent='Apply failed: '+error.message}
 finally{button.disabled=false}
});
el('extrudeFace').onclick=async()=>{
 if(meshEditMode!=='face'||!meshSelection?.mesh){el('editModeStatus').textContent='Select a face in FACE mode first.';return}
 const buttons=['extrudeFace','insetFace','moveVertex'];buttons.forEach(id=>el(id).disabled=true);
 try{const face=await findBackendFace(meshSelection.mesh,meshSelection.triangle);await submitPersistentMeshEdit({object:meshSelection.mesh.name,action:'face_extrude',face_indices:[face],distance:Number(el('extrudeDistance').value)/100},'Face extrude');el('editModeStatus').textContent='Face extruded and saved to Blender.'}
 catch(e){el('editModeStatus').textContent='Extrude failed: '+e.message}finally{buttons.forEach(id=>el(id).disabled=false)}
};
el('insetFace').onclick=async()=>{
 if(meshEditMode!=='face'||!meshSelection?.mesh){el('editModeStatus').textContent='Select a face in FACE mode first.';return}
 const buttons=['extrudeFace','insetFace','moveVertex'];buttons.forEach(id=>el(id).disabled=true);
 try{const face=await findBackendFace(meshSelection.mesh,meshSelection.triangle);await submitPersistentMeshEdit({object:meshSelection.mesh.name,action:'face_inset',face_indices:[face],thickness:Number(el('insetAmount').value)/100,depth:0},'Face inset');el('editModeStatus').textContent='Face inset and saved to Blender.'}
 catch(e){el('editModeStatus').textContent='Inset failed: '+e.message}finally{buttons.forEach(id=>el(id).disabled=false)}
};
async function applySelectedFaceTopology(action,label,buttonId){
 if(meshEditMode!=='face'||!meshSelection?.mesh){el('editModeStatus').textContent='Select a face in FACE mode first.';return}
 if(action==='delete_faces'&&!confirm('Delete the selected face in a new Blender revision? The previous revision remains available.'))return;
 const button=el(buttonId);button.disabled=true;
 try{
  const face=await findBackendFace(meshSelection.mesh,meshSelection.triangle);
  await submitPersistentMeshEdit({object:meshSelection.mesh.name,action,face_indices:[face]},label);
  el('editModeStatus').textContent=label+' completed on the Blender mesh and saved as a new revision.';
 }catch(error){el('editModeStatus').textContent=label+' failed: '+error.message}
 finally{button.disabled=false}
}
el('triangulateSelectedFace')?.addEventListener('click',()=>applySelectedFaceTopology('triangulate_faces','Triangulate face','triangulateSelectedFace'));
el('dissolveSelectedFace')?.addEventListener('click',()=>applySelectedFaceTopology('dissolve_faces','Dissolve face','dissolveSelectedFace'));
el('deleteSelectedFace')?.addEventListener('click',()=>applySelectedFaceTopology('delete_faces','Delete face','deleteSelectedFace'));
async function applyWholeMeshTopology(action,label,buttonId,extra={}){
 if(!currentJobId||!activeObject?.isMesh){el('editModeStatus').textContent='Select a generated Blender mesh first.';return}
 const button=el(buttonId);button.disabled=true;
 try{
  await submitPersistentMeshEdit({object:activeObject.name,action,...extra},label);
  el('editModeStatus').textContent=label+' completed and saved as a new Blender revision.';
 }catch(error){el('editModeStatus').textContent=label+' failed: '+error.message}
 finally{button.disabled=false}
}
el('recalculateNormals')?.addEventListener('click',()=>applyWholeMeshTopology('recalculate_normals','Recalculate normals','recalculateNormals',{face_indices:[]}));
el('flipNormals')?.addEventListener('click',()=>applyWholeMeshTopology('flip_normals','Flip normals','flipNormals',{face_indices:[]}));
el('mergeByDistance')?.addEventListener('click',()=>applyWholeMeshTopology('merge_by_distance','Merge by distance','mergeByDistance',{distance:0.0001}));
el('fillMeshHoles')?.addEventListener('click',()=>applyWholeMeshTopology('fill_holes','Fill mesh holes','fillMeshHoles',{max_sides:0}));
el('extrudeEdge').onclick=async()=>{
 if(meshEditMode!=='edge'||!meshSelection?.mesh||!meshSelection.edgeLocal){el('editModeStatus').textContent='Select an edge in EDGE mode first.';return}
 const button=el('extrudeEdge');button.disabled=true;
 try{
  const {mesh,edgeLocal,edgeNormal}=meshSelection;
  const nearest=point=>{const p=mesh.geometry.attributes.position;let index=0,distance=Infinity;for(let i=0;i<p.count;i++){const d=new THREE.Vector3().fromBufferAttribute(p,i).distanceToSquared(point);if(d<distance){distance=d;index=i}}return index};
  const indices=[await findBackendVertex(mesh,nearest(edgeLocal[0])),await findBackendVertex(mesh,nearest(edgeLocal[1]))];
  if(indices[0]===indices[1])throw Error('Selected edge endpoints mapped to the same Blender vertex.');
  const distance=Number(el('extrudeDistance').value)/100,offset=edgeNormal.clone().multiplyScalar(distance);
  await submitPersistentMeshEdit({object:mesh.name,action:'edge_extrude',vertex_indices:indices,offset:offset.toArray()},'Edge extrude');
  el('editModeStatus').textContent='Edge extruded and saved to Blender.';
 }catch(e){el('editModeStatus').textContent='Edge extrusion failed: '+e.message}
 finally{button.disabled=false}
};
el('bevelWidth').oninput=()=>{el('bevelWidthValue').textContent=(Number(el('bevelWidth').value)/100).toFixed(2)};
el('bevelSegments').oninput=()=>{el('bevelSegmentsValue').textContent=el('bevelSegments').value};
el('bevelEdge').onclick=async()=>{
 if(meshEditMode!=='edge'||!meshSelection?.mesh||!meshSelection.edgeLocal){el('editModeStatus').textContent='Select an edge in EDGE mode first.';return}
 const button=el('bevelEdge');button.disabled=true;
 try{
  const {mesh,edgeLocal}=meshSelection,p=mesh.geometry.attributes.position;
  const nearest=point=>{let index=0,distance=Infinity;for(let i=0;i<p.count;i++){const d=new THREE.Vector3().fromBufferAttribute(p,i).distanceToSquared(point);if(d<distance){distance=d;index=i}}return index};
  const indices=[await findBackendVertex(mesh,nearest(edgeLocal[0])),await findBackendVertex(mesh,nearest(edgeLocal[1]))];
  if(indices[0]===indices[1])throw Error('Selected edge endpoints mapped to the same Blender vertex.');
  const width=Number(el('bevelWidth').value)/100,segments=Number(el('bevelSegments').value);
  await submitPersistentMeshEdit({object:mesh.name,action:'edge_bevel',vertex_indices:indices,width,segments},'Edge bevel');
  el('editModeStatus').textContent='Edge bevel saved to Blender revision.';
 }catch(error){el('editModeStatus').textContent='Bevel failed: '+error.message}
 finally{button.disabled=false}
};
async function applySelectedEdgeTopology(action,label,buttonId,extra={}){
 if(meshEditMode!=='edge'||!meshSelection?.mesh||!meshSelection.edgeLocal){el('editModeStatus').textContent='Select an edge in EDGE mode first.';return}
 const button=el(buttonId);button.disabled=true;
 try{
  const edge=await findBackendEdge(meshSelection.mesh,meshSelection.edgeLocal);
  const edit=action==='loop_cut'?{object:meshSelection.mesh.name,action,edge_index:edge,cuts:1}:{object:meshSelection.mesh.name,action,edge_indices:[edge],...extra};
  await submitPersistentMeshEdit(edit,label);
  el('editModeStatus').textContent=label+' completed on the actual Blender edge and saved as a new revision.';
 }catch(error){el('editModeStatus').textContent=label+' failed: '+error.message}
 finally{button.disabled=false}
}
el('subdivideSelectedEdge')?.addEventListener('click',()=>applySelectedEdgeTopology('subdivide_edges','Subdivide edge','subdivideSelectedEdge',{cuts:1}));
el('loopCutSelectedEdge')?.addEventListener('click',()=>applySelectedEdgeTopology('loop_cut','Loop cut','loopCutSelectedEdge'));
el('dissolveSelectedEdge')?.addEventListener('click',()=>applySelectedEdgeTopology('dissolve_edges','Dissolve edge','dissolveSelectedEdge'));
el('undoMeshOp').onclick=async()=>{
 if(persistentRevisionHistory.length){
  const previousId=persistentRevisionHistory.pop();el('undoMeshOp').disabled=true;
  try{const response=await fetch(API_BASE+'/api/jobs/'+previousId,{headers:{'X-Monsteria-Owner':OWNER_ID}});const job=await response.json();if(!response.ok||job.status!=='completed')throw Error(job.detail||'Previous revision is unavailable');currentJobId=previousId;asset=job.asset||asset;syncRobloxExportButtons();if(asset?.format==='glb'||asset?.format==='fbx')await reloadRevisionPreview(asset);refreshHistory();el('editModeStatus').textContent='Restored previous Blender revision · '+previousId;}
  catch(error){persistentRevisionHistory.push(previousId);el('editModeStatus').textContent='Undo failed: '+error.message}
  finally{el('undoMeshOp').disabled=false}
  return;
 }
 const operation=meshOperationHistory.pop();if(!operation){el('editModeStatus').textContent='No local or server revision to undo.';return}
 operation.parent?.remove(operation);operation.geometry?.dispose();if(Array.isArray(operation.material))operation.material.forEach(m=>m.dispose());else operation.material?.dispose();
 refreshEditableTree();el('editModeStatus').textContent='Undid local operation '+operation.name+'.';
};el('moveVertex').onclick=async()=>{
 if(meshEditMode!=='vertex'||!meshSelection?.mesh||!Number.isInteger(meshSelection.vertexIndex)){el('editModeStatus').textContent='Select a vertex in VERTEX mode first.';return}
 const button=el('moveVertex');button.disabled=true;
 try{const index=await findBackendVertex(meshSelection.mesh,meshSelection.vertexIndex);await submitPersistentMeshEdit({object:meshSelection.mesh.name,action:'vertex_offset',indices:[index],offset:[Number(el('vertexX').value||0),Number(el('vertexY').value||0),Number(el('vertexZ').value||0)]},'Vertex offset');el('editModeStatus').textContent='Vertex moved and saved to Blender.'}
 catch(e){el('editModeStatus').textContent='Vertex edit failed: '+e.message}finally{button.disabled=false}
};


el('deleteSelectedVertex')?.addEventListener('click',async()=>{
 if(meshEditMode!=='vertex'||!meshSelection?.mesh||!Number.isInteger(meshSelection.vertexIndex)){el('editModeStatus').textContent='Select a vertex in VERTEX mode first.';return}
 if(!confirm('Delete the selected vertex and connected geometry in a new revision?'))return;
 const button=el('deleteSelectedVertex');button.disabled=true;
 try{const index=await findBackendVertex(meshSelection.mesh,meshSelection.vertexIndex);await submitPersistentMeshEdit({object:meshSelection.mesh.name,action:'delete_vertices',vertex_indices:[index]},'Delete vertex');el('editModeStatus').textContent='Vertex and connected geometry deleted in a new Blender revision.'}
 catch(error){el('editModeStatus').textContent='Vertex deletion failed: '+error.message}
 finally{button.disabled=false}
});
el('deleteSelectedEdge')?.addEventListener('click',async()=>{
 if(meshEditMode!=='edge'||!meshSelection?.mesh||!meshSelection.edgeLocal){el('editModeStatus').textContent='Select an edge in EDGE mode first.';return}
 if(!confirm('Delete the selected edge in a new revision?'))return;
 const button=el('deleteSelectedEdge');button.disabled=true;
 try{const index=await findBackendEdge(meshSelection.mesh,meshSelection.edgeLocal);await submitPersistentMeshEdit({object:meshSelection.mesh.name,action:'delete_edges',edge_indices:[index]},'Delete edge');el('editModeStatus').textContent='Edge deleted in a new Blender revision.'}
 catch(error){el('editModeStatus').textContent='Edge deletion failed: '+error.message}
 finally{button.disabled=false}
});
// Device-local project library with list, restore, import, export and delete.
const MONSTERIA_DB_NAME='monsteria-local-projects';
function openMonsteriaProjectDB(){return new Promise((resolve,reject)=>{const request=indexedDB.open(MONSTERIA_DB_NAME,1);request.onupgradeneeded=()=>{const db=request.result;if(!db.objectStoreNames.contains('projects'))db.createObjectStore('projects',{keyPath:'id'})};request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error||new Error('Could not open device library'))})}
function makeLibraryProject(){return {format:'monsteria-project',version:1,object:editableParent().toJSON(),animations:(animationClips||[]).map(clip=>THREE.AnimationClip.toJSON(clip)),camera:{position:camera.position.toArray(),target:controls.target.toArray(),zoom:camera.zoom}}}
async function libraryRecords(){const db=await openMonsteriaProjectDB();try{return await new Promise((resolve,reject)=>{const tx=db.transaction('projects','readonly'),req=tx.objectStore('projects').getAll();req.onsuccess=()=>resolve((req.result||[]).sort((a,b)=>b.updatedAt-a.updatedAt));req.onerror=()=>reject(req.error)})}finally{db.close()}}
async function putLibraryRecord(record){const db=await openMonsteriaProjectDB();try{await new Promise((resolve,reject)=>{const tx=db.transaction('projects','readwrite');tx.objectStore('projects').put(record);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error||new Error('Save failed'))})}finally{db.close()}}
async function deleteLibraryRecord(id){const db=await openMonsteriaProjectDB();try{await new Promise((resolve,reject)=>{const tx=db.transaction('projects','readwrite');tx.objectStore('projects').delete(id);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error)})}finally{db.close()}}
function downloadMonsteriaJSON(project,filename){const blob=new Blob([JSON.stringify(project)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);return blob.size}
async function restoreLibraryProject(record){const data=record.project;if(data?.format!=='monsteria-project'||data.version!==1||!data.object)throw new Error('Unsupported or damaged project file');const loaded=new THREE.ObjectLoader().parse(data.object);if(!loaded?.isObject3D)throw new Error('Saved scene could not be restored');gizmo.detach();scene.remove(bug);if(generatedObject)scene.remove(generatedObject);generatedObject=loaded;generatedObject.name=generatedObject.name||record.name||'Monsteria Project';scene.add(generatedObject);activeObject=generatedObject;if(animationMixer){animationMixer.stopAllAction();animationMixer=null}animationClips=Array.isArray(data.animations)?data.animations.map(clip=>THREE.AnimationClip.parse(clip)):[];if(animationClips.length){animationMixer=new THREE.AnimationMixer(generatedObject);animationMixer.clipAction(animationClips[0]).play()}syncAnimationPicker();gizmo.attach(generatedObject);refreshEditableTree();if(data.camera?.position?.length===3){camera.position.fromArray(data.camera.position);if(data.camera.target?.length===3)controls.target.fromArray(data.camera.target);if(Number.isFinite(data.camera.zoom))camera.zoom=data.camera.zoom;camera.updateProjectionMatrix();controls.update()}}
async function refreshProjectLibrary(){const list=el('projectLibraryList');if(!list)return;try{const records=await libraryRecords();list.replaceChildren();if(!records.length){list.textContent='No saved projects yet.';return}records.forEach(record=>{const row=document.createElement('div');row.className='library-row';const title=document.createElement('strong');title.textContent=record.name||'Untitled project';const meta=document.createElement('small');meta.textContent=new Date(record.updatedAt).toLocaleString()+' · '+(new Blob([JSON.stringify(record.project)]).size/1024).toFixed(1)+' KB';const open=document.createElement('button');open.textContent='OPEN';open.onclick=async()=>{try{await restoreLibraryProject(record);el('libraryStatus').textContent='Opened '+record.name}catch(e){el('libraryStatus').textContent='Open failed: '+e.message}};const exp=document.createElement('button');exp.textContent='EXPORT';exp.onclick=()=>downloadMonsteriaJSON(record.project,(record.name||'monsteria-project').replace(/[^a-z0-9-_]+/gi,'-')+'.monsteria');const del=document.createElement('button');del.textContent='DELETE';del.onclick=async()=>{if(!confirm('Delete '+(record.name||'this project')+' from this device?'))return;await deleteLibraryRecord(record.id);await refreshProjectLibrary();el('libraryStatus').textContent='Project deleted.'};row.append(title,meta,open,exp,del);list.appendChild(row)})}catch(e){list.textContent='Library error: '+e.message}}
async function storeMonsteriaProject(){const status=el('libraryStatus'),button=el('saveLibraryProject');button.disabled=true;try{const project=makeLibraryProject(),record={id:'project-'+Date.now(),name:'Monsteria Project '+new Date().toLocaleString(),updatedAt:Date.now(),project};await putLibraryRecord(record);status.textContent='Saved locally · '+(new Blob([JSON.stringify(project)]).size/1024).toFixed(1)+' KB';await refreshProjectLibrary()}catch(e){status.textContent='Save failed: '+e.message}finally{button.disabled=false}}
async function importProjectToLibrary(file){if(!file)return;try{const project=JSON.parse(await file.text());if(project?.format!=='monsteria-project'||project.version!==1||!project.object)throw new Error('Unsupported .monsteria file');new THREE.ObjectLoader().parse(project.object);const record={id:'import-'+Date.now(),name:file.name.replace(/\\.monsteria$|\\.json$/i,''),updatedAt:Date.now(),project};await putLibraryRecord(record);el('libraryStatus').textContent='Imported '+record.name;await refreshProjectLibrary()}catch(e){el('libraryStatus').textContent='Import failed: '+e.message}}
el('saveLibraryProject')?.addEventListener('click',storeMonsteriaProject);
el('libraryImportFile')?.addEventListener('change',e=>{importProjectToLibrary(e.target.files?.[0]);e.target.value=''});
el('saveProject').onclick=()=>{try{const size=downloadMonsteriaJSON(makeLibraryProject(),'monsteria-project.monsteria');updateEditStatus('Project exported · '+(size/1024).toFixed(1)+' KB')}catch(e){updateEditStatus('Export failed: '+e.message)}};
refreshProjectLibrary();
/* Practical UV box projection for selected meshes without usable UV coordinates. */
function generateBoxUV(mesh){
 if(!mesh?.isMesh||!mesh.geometry?.attributes?.position)throw new Error('Select a mesh with vertex positions first.');
 const source=mesh.geometry;
 const geometry=source.index?source.toNonIndexed():source.clone();
 const position=geometry.attributes.position;
 geometry.computeVertexNormals();
 const normal=geometry.attributes.normal;
 const uv=new Float32Array(position.count*2);
 const bounds=new THREE.Box3().setFromBufferAttribute(position);
 const size=bounds.getSize(new THREE.Vector3());
 const safe=(v)=>Math.max(v,1e-6);
 for(let i=0;i<position.count;i+=3){
  const ax=normal.getX(i)+normal.getX(i+1)+normal.getX(i+2);
  const ay=normal.getY(i)+normal.getY(i+1)+normal.getY(i+2);
  const az=normal.getZ(i)+normal.getZ(i+1)+normal.getZ(i+2);
  const axis=Math.abs(ax)>=Math.abs(ay)&&Math.abs(ax)>=Math.abs(az)?'x':Math.abs(ay)>=Math.abs(az)?'y':'z';
  for(let k=0;k<3;k++){
   const n=i+k,x=position.getX(n),y=position.getY(n),z=position.getZ(n);
   let u,v;
   if(axis==='x'){u=(z-bounds.min.z)/safe(size.z);v=(y-bounds.min.y)/safe(size.y)}
   else if(axis==='y'){u=(x-bounds.min.x)/safe(size.x);v=(z-bounds.min.z)/safe(size.z)}
   else{u=(x-bounds.min.x)/safe(size.x);v=(y-bounds.min.y)/safe(size.y)}
   uv[n*2]=u;uv[n*2+1]=v;
  }
 }
 geometry.setAttribute('uv',new THREE.BufferAttribute(uv,2));
 geometry.computeVertexNormals();geometry.computeBoundingBox();geometry.computeBoundingSphere();
 mesh.geometry=geometry;
 if(source!==geometry)source.dispose();
 drawUVPreview(mesh);
 return Math.floor(position.count/3);
}
el('generateBoxUV')?.addEventListener('click',()=>{
 const targets=selectedMeshList().length?selectedMeshList():(activeObject?.isMesh?[activeObject]:[]);
 if(!targets.length){el('uvToolStatus').textContent='Select one or more mesh parts first.';return}
 try{
  let triangles=0;
  targets.forEach(mesh=>{triangles+=generateBoxUV(mesh)});
  el('uvToolStatus').textContent='Box-projected UVs generated for '+targets.length+' mesh(es) · '+triangles+' triangles. This is automatic projection, not seam-optimized manual unwrap.';
  updateEditStatus('Generated UV coordinates for '+targets.length+' selected mesh(es). Export the edited scene as GLB to preserve them.');
  refreshEditableTree();
 }catch(error){el('uvToolStatus').textContent='UV generation failed: '+error.message}
});
el('exportUVPreview')?.addEventListener('click',()=>{
 const canvas=el('uvPreview');
 if(!canvas)return;
 const link=document.createElement('a');link.download='monsteria-uv-layout.png';link.href=canvas.toDataURL('image/png');link.click();
});
/* Periodic local recovery snapshot. It remains on this browser/device only. */
const AUTOSAVE_ID='monsteria-autosave-v1';
async function writeAutosave(){
 const status=el('autosaveStatus');if(!status)return;
 try{
  const project=makeLibraryProject();
  const record={id:AUTOSAVE_ID,name:'Automatic Recovery',updatedAt:Date.now(),project};
  await putLibraryRecord(record);
  status.textContent='Autosaved locally · '+new Date(record.updatedAt).toLocaleTimeString();
 }catch(error){status.textContent='Autosave unavailable: '+error.message}
}
async function restoreAutosave(){
 const status=el('autosaveStatus');
 try{
  const records=await libraryRecords();
  const record=records.find(item=>item.id===AUTOSAVE_ID);
  if(!record){status.textContent='No automatic recovery snapshot exists yet.';return}
  await restoreLibraryProject(record);
  status.textContent='Restored autosave from '+new Date(record.updatedAt).toLocaleString();
 }catch(error){status.textContent='Restore failed: '+error.message}
}
el('restoreAutosave')?.addEventListener('click',restoreAutosave);
el('clearAutosave')?.addEventListener('click',async()=>{
 try{await deleteLibraryRecord(AUTOSAVE_ID);el('autosaveStatus').textContent='Automatic recovery snapshot cleared.'}
 catch(error){el('autosaveStatus').textContent='Could not clear snapshot: '+error.message}
});
setTimeout(writeAutosave,5000);
setInterval(writeAutosave,30000);
/* Desktop shortcuts; ignored while the user is typing in an editor field. */
document.addEventListener('keydown',event=>{
 const target=event.target;
 const typing=target&&(target.isContentEditable||/INPUT|TEXTAREA|SELECT/.test(target.tagName));
 if(typing)return;
 if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='s'){
  event.preventDefault();storeMonsteriaProject();return;
 }
 if(event.key.toLowerCase()==='f'){
  event.preventDefault();const targets=selectedMeshList();if(targets.length===1)frameObject(targets[0]);else frameObject(editableParent());
 }
 if(event.key.toLowerCase()==='w'&&!event.ctrlKey&&!event.metaKey){
  setWireframe(!wireframeEnabled);
 }
 if(event.key==='Delete'||event.key==='Backspace'){
  const targets=selectedMeshList();if(!targets.length)return;
  restoreGroupTransform();targets.forEach(mesh=>{mesh.parent?.remove(mesh);mesh.geometry?.dispose()});
  selectedMeshes.clear();activeObject=editableParent();gizmo.detach();refreshEditableTree();updateEditStatus('Deleted '+targets.length+' selected mesh(es).');
 }
});

/* Authenticated build-plan preview. This inspects the proposed structure without starting a Blender job. */
const previewPlanButton=el('previewBuildPlan');
if(previewPlanButton){
 previewPlanButton.addEventListener('click',async()=>{
  const prompt=el('assistantCommand').value.trim();
  const output=el('buildPlanPreview');
  if(prompt.length<8){output.textContent='Describe the model in at least 8 characters first.';return;}
  previewPlanButton.disabled=true;output.textContent='Generating a structured build plan…';
  try{
   const response=await fetch(API_BASE+'/api/plan',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({prompt,detail:el('assistantQuality').value})});
   const result=await response.json();
   if(!response.ok)throw Error(result.detail||'Plan preview failed');
   output.textContent=JSON.stringify({planner:result.planner,ai_configured:result.ai_configured,plan:result.plan},null,2);
   window.monsteriaPlanOverride={prompt,detail:el('assistantQuality').value,plan:result.plan,planner:result.planner};
   if(buildFromPreview)buildFromPreview.disabled=false;
  }catch(error){output.textContent='Plan preview error: '+error.message;}
  finally{previewPlanButton.disabled=false;}
 });
}

/* Previewed, schema-validated plans can be used directly for the next build. */
window.monsteriaPlanOverride=null;
const buildFromPreview=el('buildFromPreview');
if(buildFromPreview){
 buildFromPreview.addEventListener('click',()=>{
  const prompt=el('assistantCommand').value.trim();
  if(!window.monsteriaPlanOverride||window.monsteriaPlanOverride.prompt!==prompt||window.monsteriaPlanOverride.detail!==el('assistantQuality').value){el('buildPlanPreview').textContent='Preview the current prompt and quality again before using it.';buildFromPreview.disabled=true;return;}
  el('prompt').value=prompt;el('detail').value=el('assistantQuality').value;el('format').value=el('assistantFormat').value;
  document.querySelector('[data-tab="build"]').click();el('status').textContent='Using the validated preview plan for this build.';el('build').click();
 });
}


/* ChatGPT MCP pairing: completed Blender assets arrive in this app's viewport. */
let studioInboxBusy=false;
async function pairChatGPTWorkspace(){
 const code=(el('mcpPairCode')?.value||'').trim().toUpperCase();
 const status=el('mcpPairStatus');
 if(!code){status.textContent='Enter the one-time code returned by ChatGPT connect_studio.';return}
 const button=el('mcpPairButton');button.disabled=true;status.textContent='Pairing this workspace…';
 try{
  const response=await fetch(API_BASE+'/api/studio/pair',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({pairing_code:code})});
  const result=await response.json();if(!response.ok)throw Error(result.detail||'Pairing failed');
  status.textContent='CONNECTED · '+result.message;
  el('mcpPairCode').value='';
  pollStudioInbox();
 }catch(error){status.textContent='Pairing failed · '+error.message}
 finally{button.disabled=false}
}
el('mcpPairButton')?.addEventListener('click',pairChatGPTWorkspace);
el('mcpPairCode')?.addEventListener('keydown',event=>{if(event.key==='Enter')pairChatGPTWorkspace()});

function importMcpAssetIntoViewport(object,clips,item){
 restoreGroupTransform();selectedMeshes.clear();gizmo.detach();
 if(generatedObject){scene.remove(generatedObject);generatedObject.traverse(node=>{if(node.geometry)node.geometry.dispose();if(node.material){const mats=Array.isArray(node.material)?node.material:[node.material];mats.forEach(mat=>mat?.dispose?.())}})}
 scene.remove(bug);
 generatedObject=object;generatedObject.name='ChatGPT · '+(item.prompt||'Generated Model').slice(0,60);scene.add(generatedObject);
 currentJobId=item.job_id;asset=item.asset;activeObject=generatedObject;animationClips=clips||[];
 if(animationMixer){animationMixer.stopAllAction();animationMixer=null}
 if(animationClips.length){animationMixer=new THREE.AnimationMixer(generatedObject);animationMixer.clipAction(animationClips[0]).play()}
 syncRobloxExportButtons();refreshEditableTree();frameObject(generatedObject);
 const select=el('animationSelect');
 if(select){select.replaceChildren();animationClips.forEach((clip,index)=>{const option=document.createElement('option');option.value=String(index);option.textContent=clip.name||('Animation '+(index+1));select.appendChild(option)});select.disabled=!animationClips.length;el('playAnimation').disabled=!animationClips.length}
 el('status').textContent='CHATGPT MODEL IMPORTED · '+(item.asset.filename||'3D asset')+' · '+sceneMeshes().length+' editable mesh parts';
 el('exportStatus').textContent='Loaded directly from ChatGPT · '+item.job_id;
}


function findMcpObject(name){
 const matches=[];editableParent().traverse(node=>{if(node.name===name)matches.push(node)});
 if(!matches.length)throw Error('No object named "'+name+'" exists in the current editable model.');
 if(matches.length>1)throw Error('Object name "'+name+'" is ambiguous. Rename objects so the target is unique.');
 return matches[0];
}
async function executeMcpSceneCommand(command){
 const action=command.action;
 if(action==='create_primitive'){
  const type=command.primitive||'cube';
  const geometry=(()=>{switch(type){
   case 'sphere':return new THREE.SphereGeometry(.48,48,32);
   case 'cube':return new THREE.BoxGeometry(1,1,1,2,2,2);
   case 'cylinder':return new THREE.CylinderGeometry(.42,.42,.9,48,2);
   case 'cone':return new THREE.ConeGeometry(.48,.95,48,2);
   case 'torus':return new THREE.TorusGeometry(.48,.14,20,64);
   case 'torusKnot':return new THREE.TorusKnotGeometry(.36,.12,96,16,2,3);
   case 'plane':return new THREE.PlaneGeometry(1.2,1.2,12,12);
   case 'ring':return new THREE.RingGeometry(.24,.5,64,4);
   case 'icosphere':return new THREE.IcosahedronGeometry(.5,3);
   case 'capsule':return new THREE.CapsuleGeometry(.28,.55,8,24);
   default:throw Error('Unsupported primitive '+type);
  }})();
  const mesh=new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({color:command.color||'#d7e5d0',roughness:.38,metalness:.08}));
  mesh.name=command.object_name||('ChatGPT_'+type+'_'+String(command.command_id||Date.now()).slice(-8));
  mesh.castShadow=true;mesh.receiveShadow=true;
  const p=command.position||[0,1,0],s=command.scale||[1,1,1];
  mesh.position.set(...p);mesh.scale.set(...s);if(type==='plane')mesh.rotation.x=-Math.PI/2;
  editableParent().add(mesh);selectedMeshes.clear();selectedMeshes.add(mesh);activeObject=mesh;attachSelectionGizmo();refreshEditableTree();frameObject(mesh);
  el('status').textContent='CHATGPT · CREATED '+mesh.name;
 }else if(action==='transform_object'){
  const object=findMcpObject(command.object_name);
  if(command.position)object.position.set(...command.position);
  if(command.rotation)object.rotation.set(...command.rotation);
  if(command.scale)object.scale.set(...command.scale);
  object.updateMatrixWorld(true);selectMesh(object.isMesh?object:(object.getObjectByProperty('isMesh',true)||object),false);refreshEditableTree();frameObject(object);
  el('status').textContent='CHATGPT · TRANSFORMED '+object.name;
 }else if(action==='set_material'){
  const object=findMcpObject(command.object_name);let count=0;
  object.traverse(node=>{if(!node.isMesh)return;const materials=Array.isArray(node.material)?node.material:[node.material];materials.forEach(material=>{
   if(command.color)material.color.set(command.color);
   if(command.roughness!==undefined)material.roughness=command.roughness;
   if(command.metalness!==undefined)material.metalness=command.metalness;
   if(command.opacity!==undefined){material.opacity=command.opacity;material.transparent=command.opacity<1||!!command.transparent}
   if(command.transparent!==undefined)material.transparent=command.transparent;
   material.needsUpdate=true;count++;
  })});
  if(!count)throw Error('Target object has no editable mesh materials.');
  refreshEditableTree();el('status').textContent='CHATGPT · UPDATED MATERIAL ON '+count+' MESH MATERIAL(S)';
 }else if(action==='delete_object'){
  const object=findMcpObject(command.object_name);
  if(object===editableParent()||object===bug)throw Error('The model root cannot be deleted.');
  const wasActive=activeObject===object||!!(activeObject&&object.getObjectById(activeObject.id));object.traverse(node=>{selectedMeshes.delete(node)});if(wasActive){activeObject=editableParent();gizmo.detach()}object.parent.remove(object);object.traverse(node=>{node.geometry?.dispose?.();if(node.material){(Array.isArray(node.material)?node.material:[node.material]).forEach(material=>material?.dispose?.())}});refreshEditableTree();el('status').textContent='CHATGPT · DELETED '+object.name;
 
 }else if(action==='rename_object'){
  const object=findMcpObject(command.object_name);object.name=command.new_name;refreshEditableTree();el('status').textContent='CHATGPT · RENAMED OBJECT TO '+object.name;
 }else if(action==='duplicate_object'){
  const original=findMcpObject(command.object_name),copy=original.clone(true);
  copy.traverse(node=>{if(node.isMesh){node.geometry=node.geometry?.clone?.()||node.geometry;if(node.material)node.material=Array.isArray(node.material)?node.material.map(material=>material.clone()):node.material.clone()}});
  copy.name=original.name+'_Copy_'+String(command.command_id||Date.now()).slice(-6);
  copy.position.x+=0.6;original.parent.add(copy);selectedMeshes.clear();const first=copy.isMesh?copy:copy.getObjectByProperty('isMesh',true);if(first)selectedMeshes.add(first);activeObject=first||copy;attachSelectionGizmo();refreshEditableTree();frameObject(copy);el('status').textContent='CHATGPT · DUPLICATED '+original.name;
 }else if(action==='set_visibility'){
  const object=findMcpObject(command.object_name);object.visible=command.visible;refreshEditableTree();el('status').textContent='CHATGPT · '+(object.visible?'SHOWING ':'HIDING ')+object.name;
}else if(action==='export_scene'){
  await exportStudioSceneToBackend(command.command_id);
 }else if(action==='set_camera'){
  if(command.position)camera.position.set(...command.position);
  if(command.target)controls.target.set(...command.target);
  if(command.fov!==undefined){camera.fov=command.fov;camera.updateProjectionMatrix()}
  controls.update();el('status').textContent='CHATGPT · CAMERA UPDATED';
 }else if(action==='set_lighting'){
  if(command.ambient_intensity!==undefined)ambientLight.intensity=command.ambient_intensity;
  if(command.key_intensity!==undefined)light.intensity=command.key_intensity;
  if(command.key_color)light.color.set(command.key_color);
  if(command.key_position)light.position.set(...command.key_position);
  el('status').textContent='CHATGPT · LIGHTING UPDATED';
 }else throw Error('Unsupported scene action '+action);
}

async function loadMcpInboxItem(item){
 if(item.type!=='load_asset'||!item.download_url)return;
 const format=(item.asset?.format||'').toLowerCase();
 if(format==='blend')throw Error('Native .blend files cannot be imported into the Three.js viewport. Download the source project and open it in Blender.')
 if(!['glb','fbx'].includes(format))throw Error('Unsupported viewport import format: '+format);
 el('status').textContent='IMPORTING CHATGPT MODEL · '+(item.asset.filename||item.job_id);
 const response=await fetch(item.download_url);
 if(!response.ok)throw Error('Asset download failed with HTTP '+response.status);
 const buffer=await response.arrayBuffer();
 if(format==='glb'){
  await new Promise((resolve,reject)=>new GLTFLoader().parse(buffer,'',gltf=>{importMcpAssetIntoViewport(gltf.scene,gltf.animations,item);resolve()},reject));
 }else{
  const object=new FBXLoader().parse(buffer,'');
  importMcpAssetIntoViewport(object,object.animations||[],item);
 }
}



let lastMcpExport=null;
async function exportStudioSceneToBackend(commandId){
 el('status').textContent='CHATGPT · EXPORTING LIVE SCENE TO GLB…';
 const exporter=new GLTFExporter();
 const rootObject=editableParent();
 const result=await new Promise((resolve,reject)=>exporter.parse(rootObject,resolve,reject,{binary:true,onlyVisible:true,animations:animationClips||[],trs:false}));
 const response=await fetch(API_BASE+'/api/studio/export',{method:'POST',headers:{'Content-Type':'model/gltf-binary','X-Monsteria-Owner':OWNER_ID},body:result});
 const data=await response.json();if(!response.ok)throw Error(data.detail||'GLB export upload failed');
 lastMcpExport={command_id:commandId,job_id:data.job_id,asset:data.asset,completed_at:Date.now()};
 el('status').textContent='CHATGPT · EXPORTED GLB · '+data.job_id;
 await publishStudioState(true);
}

let lastStudioStateSent=0;
async function publishStudioState(force=false){
 const now=Date.now();if(!force&&now-lastStudioStateSent<5000)return;lastStudioStateSent=now;
 const objects=[];editableParent().traverse(node=>{
  if(objects.length>=250)return;
  const entry={name:node.name||'',type:node.type,is_mesh:!!node.isMesh,visible:node.visible,position:node.position.toArray().map(v=>Number(v.toFixed(4))),rotation:node.rotation.toArray().slice(0,3).map(v=>Number(v.toFixed(4))),scale:node.scale.toArray().map(v=>Number(v.toFixed(4)))};
  if(node.isMesh){const materials=Array.isArray(node.material)?node.material:[node.material];entry.materials=materials.slice(0,8).map(material=>({name:material.name||'',color:material.color?.getHexString?.()||null,roughness:material.roughness??null,metalness:material.metalness??null,opacity:material.opacity??1,transparent:!!material.transparent}))}
  objects.push(entry);
 });
 const response=await fetch(API_BASE+'/api/studio/state',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({objects,camera:{position:camera.position.toArray(),target:controls.target.toArray(),fov:camera.fov},selected:activeObject?.name||'',last_export:lastMcpExport})});
 if(!response.ok)throw Error('Could not publish scene state');
}

const processedMcpResults=(()=>{
 try{
  const saved=JSON.parse(localStorage.getItem('monsteria_mcp_processed')||'{}');
  if(Array.isArray(saved))return Object.fromEntries(saved.map(id=>[id,{command_id:id,ok:true,message:'Previously completed'}]));
  return saved&&typeof saved==='object'?saved:{};
 }catch{return {}}
})();
async function acknowledgeMcpCommands(ids,results){
 if(!ids.length)return;
 const response=await fetch(API_BASE+'/api/studio/inbox/ack',{method:'POST',headers:{'Content-Type':'application/json','X-Monsteria-Owner':OWNER_ID},body:JSON.stringify({command_ids:ids,results})});
 if(!response.ok)throw Error('Could not acknowledge completed ChatGPT commands');
}
async function pollStudioInbox(){
 if(studioInboxBusy)return;
 studioInboxBusy=true;
 try{
  const response=await fetch(API_BASE+'/api/studio/inbox',{headers:{'X-Monsteria-Owner':OWNER_ID}});
  if(!response.ok)throw Error('Studio inbox unavailable');
  const result=await response.json();
  if(result.paired){const status=el('mcpPairStatus');if(status&&!status.textContent.startsWith('CONNECTED'))status.textContent='CONNECTED · Waiting for ChatGPT models…'}
  if(result.paired)publishStudioState().catch(()=>{});
  const acknowledged=[],results=[];
  for(const item of result.items||[]){
   const id=item.command_id;
   try{
    if(id&&processedMcpResults[id]){acknowledged.push(id);results.push(processedMcpResults[id]);continue}
    if(item.type==='scene_command')await executeMcpSceneCommand(item);else await loadMcpInboxItem(item);
    await publishStudioState(true).catch(()=>{});
    if(id){
     const resultEntry={command_id:id,ok:true,message:(el('status')?.textContent||'Command completed').slice(0,500)};
     processedMcpResults[id]=resultEntry;acknowledged.push(id);results.push(resultEntry);
     const keys=Object.keys(processedMcpResults);while(keys.length>300)delete processedMcpResults[keys.shift()];
     localStorage.setItem('monsteria_mcp_processed',JSON.stringify(processedMcpResults));
    }
   }catch(error){
    el('status').textContent='ChatGPT command error · '+error.message;
    const message=String(error.message||error);
    const transient=item.type==='load_asset'&&(/Failed to fetch|NetworkError|HTTP 5\d\d|timeout/i.test(message));
    if(id&&!transient){
     const resultEntry={command_id:id,ok:false,message:message.slice(0,500)};
     processedMcpResults[id]=resultEntry;acknowledged.push(id);results.push(resultEntry);
     localStorage.setItem('monsteria_mcp_processed',JSON.stringify(processedMcpResults));
    }
   }
  }
  if(acknowledged.length)await acknowledgeMcpCommands(acknowledged,results);
 }catch(error){/* Keep the editor usable while the backend reconnects. */}
 finally{studioInboxBusy=false}
}

pollStudioInbox();
setInterval(pollStudioInbox,2500);

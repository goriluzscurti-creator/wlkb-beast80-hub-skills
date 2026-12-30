// The user's three original drawings form a one-shot strike, never an idle loop.
const MUYU_THEMES=[['dark','曜石黑'],['purple','暮光紫'],['light','云朵白']];
const MUYU_STAGES=[
  {id:'white',name:'普通白色木鱼',at:0},
  {id:'wood',name:'木制木鱼',at:1000},
  {id:'gold',name:'黄金木鱼',at:5000},
  {id:'crystal',name:'水晶木鱼',at:20000},
  {id:'rainbow',name:'炫彩木鱼',at:50000},
  {id:'diamond',name:'钻石木鱼',at:100000}
];
const muyuFrameNames=['rest','swing','hit'],muyuAssetCache=new Map();
function muyuStage(){return MUYU_STAGES.findLast(stage=>state.muyuLifetime>=stage.at)||MUYU_STAGES[0];}
function muyuFrameURL(stage,frame){return `assets/muyu/${stage.id}/${frame}.png`;}
function customMuyuFrames(){
  const fn=window.BEAST_SKIN?.muyuFrame;
  if(typeof fn!=='function')return null;
  const raw=muyuFrameNames.map(frame=>{const out=fn(frame);return typeof out==='string'?out.trim():'';});
  if(!raw.some(Boolean))return null;
  const fallback=raw[0]||raw.find(Boolean)||'';
  return raw.map(m=>m||fallback);
}
function muyuFallbackDataURI(frame){
  const body=frame==='hit'
    ?'<g transform="translate(130 166) scale(1.04 .93) translate(-130 -166)">'
    :'<g>';
  const mallet=frame==='hit'
    ?'<g transform="rotate(-10 198 112)"><line x1="218" y1="118" x2="152" y2="86" stroke="#c8b398" stroke-width="8" stroke-linecap="round"/><circle cx="144" cy="82" r="14" fill="#e6d7c3" stroke="#8b7355" stroke-width="3"/></g>'
      +'<path d="M114 66l-8-14M132 58v-15M150 64l10-12" stroke="#f0b86c" stroke-width="3.5" stroke-linecap="round"/>'
    :frame==='swing'
    ?'<g transform="rotate(14 202 104)"><line x1="224" y1="96" x2="158" y2="62" stroke="#c8b398" stroke-width="8" stroke-linecap="round"/><circle cx="150" cy="58" r="14" fill="#e6d7c3" stroke="#8b7355" stroke-width="3"/></g>'
    :'<g><line x1="222" y1="108" x2="156" y2="74" stroke="#c8b398" stroke-width="8" stroke-linecap="round"/><circle cx="148" cy="70" r="14" fill="#e6d7c3" stroke="#8b7355" stroke-width="3"/></g>';
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 220" fill="none">`
    +`<ellipse cx="130" cy="186" rx="68" ry="11" fill="#000" fill-opacity=".18"/>`
    +body
    +`<path d="M62 146c0-42 30-66 68-66s68 24 68 66c0 24-22 38-68 38s-68-14-68-38Z" fill="#e9decb" stroke="#8b7355" stroke-width="4"/>`
    +`<path d="M74 146c18-10 38-12 58-6" stroke="#8b7355" stroke-width="4.5" stroke-linecap="round"/>`
    +`<circle cx="140" cy="141" r="7.5" fill="#8b7355"/>`
    +`<ellipse cx="110" cy="108" rx="22" ry="9" fill="#fff" fill-opacity=".42"/>`
    +`</g>`+mallet+`</svg>`;
  return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
}
function muyuCandidateURLs(stage,frame){
  const urls=[],manifest=window.__BEAST_MUYU_MANIFEST__;
  if(manifest){
    const direct=typeof manifest[frame]==='string'&&manifest[frame]?manifest[frame]:'';
    const restFallback=manifest._explicit&&typeof manifest.rest==='string'&&manifest.rest?manifest.rest:'';
    if(direct)urls.push(direct);
    else if(restFallback)urls.push(restFallback);
  }
  if(!window.__BEAST_MUYU_NO_DISK_ASSETS__){
    urls.push(`assets/muyu/${frame}.png`,`assets/muyu/${frame}.svg`,muyuFrameURL(stage,frame));
  }
  return urls;
}
function muyuHandleImgError(img){
  const frame=img.dataset.frame||'rest';
  const stage=MUYU_STAGES.find(s=>s.id===img.dataset.stage)||MUYU_STAGES[0];
  const urls=muyuCandidateURLs(stage,frame);
  const nextIdx=Number(img.dataset.fallbackIdx||0)+1;
  if(nextIdx<urls.length){img.dataset.fallbackIdx=String(nextIdx);img.src=urls[nextIdx];return;}
  img.onerror=null;img.dataset.muyuFallback='1';img.src=muyuFallbackDataURI(frame);
}
function warmMuyuStage(stage){
  if(!stage||window.__BEAST_MUYU_NO_DISK_ASSETS__||window.__BEAST_MUYU_MANIFEST__)return Promise.resolve();
  if(!muyuAssetCache.has(stage.id))muyuAssetCache.set(stage.id,Promise.all(muyuFrameNames.map(frame=>{
    const img=new Image();img.src=muyuFrameURL(stage,frame);return img.decode();
  })).catch(()=>{muyuAssetCache.delete(stage.id);}));
  return muyuAssetCache.get(stage.id);
}
async function updateMuyuStage(){
  const stage=muyuStage(),frames=live.querySelector('.muyu-frames');
  if(!frames||frames.dataset.customMuyu==='1'||frames.dataset.stage===stage.id)return;
  if(window.__BEAST_MUYU_MANIFEST__||window.__BEAST_MUYU_NO_DISK_ASSETS__)return;
  const imgs=[...frames.querySelectorAll('img')];
  if(!imgs.length||imgs.some(img=>img.dataset.muyuFallback==='1'||/assets\/muyu\/(rest|swing|hit)\.(png|svg)$/i.test(img.getAttribute('src')||'')))return;
  await warmMuyuStage(stage);
  if(!frames.isConnected||muyuStage().id!==stage.id)return;
  frames.dataset.stage=stage.id;
  imgs.forEach((img,i)=>{img.getAnimations().forEach(a=>a.cancel());img.dataset.stage=stage.id;img.src=muyuFrameURL(stage,muyuFrameNames[i]);});
  warmMuyuStage(MUYU_STAGES[MUYU_STAGES.indexOf(stage)+1]);
}
let muyuAudioContext=null;
function initMuyu(){
  const saved=readJSON(themeStorageKey('muyu'),{});
  state.meritCount=Number.isSafeInteger(saved?.count)&&saved.count>=0?saved.count:0;
  state.muyuLifetime=Math.max(state.meritCount,Number.isSafeInteger(saved?.lifetime)&&saved.lifetime>=0?saved.lifetime:0);
  state.muyuSound=saved?.sound===true;
  state.muyuTheme=MUYU_THEMES.some(([id])=>id===saved?.theme)?saved.theme:'light';
  state.muyuActive=true;state.muyuResetConfirm=false;
}
function saveMuyu(){writeJSON(themeStorageKey('muyu'),{count:state.meritCount,lifetime:state.muyuLifetime,sound:state.muyuSound,theme:state.muyuTheme});}
function muyuPage(){
  const stage=muyuStage();
  const manifest=window.__BEAST_MUYU_MANIFEST__;
  const explicitManifest=!!(manifest&&manifest._explicit&&(manifest.rest||manifest.swing||manifest.hit));
  const custom=explicitManifest?null:customMuyuFrames();
  const bgStyle=(manifest&&typeof manifest.bg==='string'&&manifest.bg)
    ?` style="background-image:url('${esc(manifest.bg)}');background-size:cover;background-position:center"`
    :'';
  let framesMarkup;
  if(custom){
    framesMarkup=`<span class="muyu-frames" data-stage="${stage.id}" data-custom-muyu="1" aria-hidden="true">${muyuFrameNames.map((frame,i)=>`<span class="muyu-frame" data-frame="${frame}">${custom[i]}</span>`).join('')}</span>`;
  }else{
    framesMarkup=`<span class="muyu-frames" data-stage="${stage.id}" aria-hidden="true">${muyuFrameNames.map(frame=>{
      const urls=muyuCandidateURLs(stage,frame);
      if(!urls.length)return `<img src="${muyuFallbackDataURI(frame)}" data-frame="${frame}" data-stage="${stage.id}" data-muyu-fallback="1" alt="" draggable="false">`;
      return `<img src="${esc(urls[0])}" data-frame="${frame}" data-stage="${stage.id}" data-fallback-idx="0" onerror="muyuHandleImgError(this)" alt="" draggable="false">`;
    }).join('')}</span>`;
  }
  return `<div class="muyu-page" data-muyu-theme="${state.muyuTheme}"${bgStyle}><header class="muyu-header"><button data-back aria-label="返回">‹</button><span>电子木鱼</span><button class="muyu-sound ${state.muyuSound?'enabled':''}" data-muyu-sound aria-label="木鱼音效" aria-pressed="${state.muyuSound}">${icon('volume')}${state.muyuSound?'':'<i aria-hidden="true"></i>'}</button></header><div class="muyu-total"><span>本次功德</span><strong data-merit-count>${state.meritCount.toLocaleString()}</strong><span class="muyu-paused" ${state.muyuActive?'hidden':''}>已暂停</span></div><button class="muyu-character" data-muyu-hit aria-label="敲木鱼" ${!state.muyuActive||state.muyuResetConfirm?'disabled':''}>${framesMarkup}<span class="muyu-float-layer" aria-hidden="true"></span></button><div class="muyu-themes" role="group" aria-label="切换背景">${MUYU_THEMES.map(([id,label])=>`<button data-muyu-theme-choice="${id}" aria-pressed="${state.muyuTheme===id}"><i class="muyu-swatch ${id}" aria-hidden="true"></i><span>${tr(label)}</span></button>`).join('')}</div><div class="muyu-actions"><button data-muyu-toggle>${state.muyuActive?'暂停':'继续'}</button><button data-muyu-reset ${state.meritCount===0&&state.muyuLifetime===0?'disabled':''}>手动清零</button></div>${state.muyuResetConfirm?`<div class="muyu-reset-shade"><section class="muyu-reset-dialog" role="dialog" aria-modal="true" aria-labelledby="muyu-reset-title"><h2 id="muyu-reset-title">清零本次功德？</h2><p>清零次数并恢复普通白色木鱼，是否继续？</p><div><button data-muyu-cancel>取消</button><button data-muyu-confirm>确认清零</button></div></section></div>`:''}</div>`;
}
function strikeMuyu(source){
  if(state.page!=='muyu'||!state.muyuActive||state.muyuResetConfirm||state.meritCount>=Number.MAX_SAFE_INTEGER)return;
  state.meritCount++;state.muyuLifetime=Math.min(Number.MAX_SAFE_INTEGER,state.muyuLifetime+1);saveMuyu();updateMuyuStage();
  const number=live.querySelector('[data-merit-count]');if(number)number.textContent=state.meritCount.toLocaleString();
  const reset=live.querySelector('[data-muyu-reset]');if(reset)reset.disabled=false;
  animateMuyu();if(state.muyuSound)playMuyuSound();
}
function animateMuyu(){
  const stage=live.querySelector('.muyu-character');if(!stage)return;
  const frames=stage.querySelectorAll('.muyu-frames > *');
  if(frames.length<3)return;
  for(const frame of frames)frame.getAnimations().forEach(a=>a.cancel());
  const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
  // Transparent frames are mutually exclusive: never overlay a pose on the resting frame.
  frames[0].animate([{opacity:0,offset:0},{opacity:0,offset:reduced?.999:.74},{opacity:1,offset:reduced?1:.741},{opacity:1,offset:1}],{duration:reduced?160:320,easing:'linear'});
  // Contact immediately, rebound, then return to the resting drawing.
  frames[2].animate([{opacity:1,offset:0},{opacity:1,offset:reduced?.999:.4},{opacity:0,offset:reduced?1:.401},{opacity:0,offset:1}],{duration:reduced?160:320,easing:'linear'});
  if(!reduced)frames[1].animate([{opacity:0,offset:0},{opacity:0,offset:.4},{opacity:1,offset:.401},{opacity:1,offset:.74},{opacity:0,offset:.741},{opacity:0,offset:1}],{duration:320,easing:'linear'});
  const layer=stage.querySelector('.muyu-float-layer');
  while(layer.children.length>=5)layer.firstElementChild.remove();
  const text=document.createElement('span');text.className='merit-float';text.textContent=tr('功德 +1');layer.append(text);
  const a=text.animate(reduced?[{opacity:1},{opacity:0}]:[{opacity:0,transform:'translate(-50%, 12px)'},{opacity:1,transform:'translate(-50%, 0)',offset:.15},{opacity:0,transform:'translate(-50%, -38px)'}],{duration:reduced?350:850,easing:'ease-out'});
  a.onfinish=()=>text.remove();
}
function playMuyuSound(){
  try{
    const AudioContext=window.AudioContext||window.webkitAudioContext;if(!AudioContext)return;
    muyuAudioContext||=new AudioContext();
    if(muyuAudioContext.state!=='running'){muyuAudioContext.resume().catch(()=>{});return;}
    const now=muyuAudioContext.currentTime;
    // Short synthesized wooden knock; no third-party recordings or external requests.
    for(const [frequency,volume] of [[740,.17],[1270,.055],[1910,.025]]){
      const tone=muyuAudioContext.createOscillator(),gain=muyuAudioContext.createGain();
      tone.frequency.setValueAtTime(frequency,now);tone.frequency.exponentialRampToValueAtTime(frequency*.8,now+.12);
      gain.gain.setValueAtTime(.0001,now);gain.gain.exponentialRampToValueAtTime(volume,now+.003);gain.gain.exponentialRampToValueAtTime(.0001,now+.15);
      tone.connect(gain);gain.connect(muyuAudioContext.destination);tone.start(now);tone.stop(now+.16);tone.onended=()=>{tone.disconnect();gain.disconnect();};
    }
  }catch{/* Sound is optional; visual feedback and counts remain available. */}
}
function handleMuyuClick(button){
  if(button.dataset.muyuThemeChoice&&MUYU_THEMES.some(([id])=>id===button.dataset.muyuThemeChoice)){state.muyuTheme=button.dataset.muyuThemeChoice;saveMuyu();render();live.querySelector(`[data-muyu-theme-choice="${state.muyuTheme}"]`)?.focus({preventScroll:true});}
  if(button.hasAttribute('data-muyu-hit'))strikeMuyu('touch');
  if(button.hasAttribute('data-muyu-toggle')){state.muyuActive=!state.muyuActive;render();live.querySelector('[data-muyu-toggle]')?.focus({preventScroll:true});}
  if(button.hasAttribute('data-muyu-sound')){state.muyuSound=!state.muyuSound;saveMuyu();if(state.muyuSound)playMuyuSound();render();live.querySelector('[data-muyu-sound]')?.focus({preventScroll:true});}
  if(button.hasAttribute('data-muyu-reset')&&(state.meritCount>0||state.muyuLifetime>0)){state.muyuResetConfirm=true;render();live.querySelector('[data-muyu-cancel]')?.focus({preventScroll:true});}
  if(button.hasAttribute('data-muyu-cancel'))closeMuyuReset();
  if(button.hasAttribute('data-muyu-confirm')&&state.muyuResetConfirm){state.meritCount=0;state.muyuLifetime=0;saveMuyu();closeMuyuReset();}
}
function closeMuyuReset(){state.muyuResetConfirm=false;render();live.querySelector('[data-muyu-reset]')?.focus({preventScroll:true});}
document.addEventListener('keydown',e=>{
  if(state.page!=='muyu'||!state.muyuResetConfirm)return;
  if(e.key==='Escape'){e.preventDefault();closeMuyuReset();return;}
  if(e.key==='Tab'){
    const buttons=[...live.querySelectorAll('.muyu-reset-dialog button')],first=buttons[0],last=buttons.at(-1);
    if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
    else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
  }
});

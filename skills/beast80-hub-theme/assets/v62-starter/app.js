'use strict';
/* Frozen V6.2 application controller with unified window.BEAST_SKIN hooks. */
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const clamp=(n,min,max)=>Math.min(max,Math.max(min,Number(n)||0));
const TRAVEL_MAX_MM = 4;
const initialConfigs=()=>[1,2,3,4].map((_,i)=>({rt:true,actuation:[1,.8,1,1][i],press:.2,release:.2,polling:1000}));
const state={connection:'wired',battery:{level:82,charging:false},page:'home',section:'home',history:[],mode:new URLSearchParams(location.search).get('mode')==='hub'?'hub':'docked',finish:'black',profile:0,configs:initialConfigs(),volume:64,playing:true,track:0,brightness:53,computerBrightness:68,lightBrightness:70,lightMode:'流光',color:'彩色',system:'Windows',language:'简体中文',depth:0,photos:AlbumStore.defaults(),selectedPhoto:'sample-0',photoMode:'静态展示',photoIndex:0,calc:'0',windows:[{id:'ps-1',name:'Photoshop',title:'Canvas 01.psd',mark:'Ps',bg:'#123251',color:'#74beff',active:true},{id:'code-1',name:'Visual Studio Code',title:'BEAST HUB',mark:'〈〉',bg:'#113c55',color:'#69c8ff'},{id:'game-1',name:'Game Client',title:'Lobby',mark:'G',bg:'#40381c',color:'#efd080'},{id:'browser-1',name:'Browser',title:'Web Driver',mark:'◎',bg:'#24423c',color:'#a1e0ca'},{id:'music-1',name:'Music',title:'Playlist',mark:'♪',bg:'#48283c',color:'#f0a4ca',minimized:true}],telemetry:{cpu:32,temp:48,memory:12.8,memoryTotal:32}};
try{const p=JSON.parse(localStorage.getItem(themeStorageKey('settings'))||'null');if(p){if(Array.isArray(p.configs)&&[3,4].includes(p.configs.length))state.configs=p.configs.map(c=>({rt:!!c.rt,actuation:keyboardValue(c.actuation),press:keyboardValue(c.press),release:keyboardValue(c.release),polling:[1000,2000,4000,8000].includes(c.polling)?c.polling:1000}));if(state.configs.length===3)state.configs.push(initialConfigs()[3]);state.profile=clamp(p.profile,0,3)|0;state.volume=clamp(p.volume,0,100);for(const k of ['color','lightMode','system','language','photoMode'])if(typeof p[k]==='string')state[k]=p[k];}}catch{}
const route=new URLSearchParams(location.search);
const embeddedReview=route.get('view')==='screen';
const APPS_PER_PAGE=9;
const appCatalog=[
  ['相册','album','photo'],['灯光','lighting','bulb'],['性能监测','performance','monitor'],
  ['拓展功能','knob','key'],['触控板','touch','touch'],['桌面控制','desktop','desktop'],
  ['计算器','calculator','calc'],['显示亮度','brightness','light'],['设备设置','settings','settings'],
  ['待办','todo','check'],['电子木鱼','muyu','heart'],['时钟','clock','clock']
];
const dockedOnlyPages=new Set(['keyboard','keySettings','tuning','lighting','colorPicker','muyu','keys','binding']);
const pageAvailable=page=>state.mode==='docked'||!dockedOnlyPages.has(page);
const appsForMode=()=>appCatalog.filter(([,page])=>pageAvailable(page));
function appPageFor(page){
  const index=appsForMode().findIndex(([,id])=>id===page);
  return index<0?0:Math.floor(index/APPS_PER_PAGE);
}
initFeatures();initMuyu();initScreenTheme();initKeyPreview();
const initialPage=route.get('page');
if(initialPage==='keyboard'&&state.mode==='docked')state.page=state.section='keyboard';
if(['todo','keystats','muyu','themes','clock','knob'].includes(initialPage)){
  const page=initialPage==='keystats'?'muyu':initialPage;
  state.page=pageAvailable(page)?page:'apps';
  state.appPage=appPageFor(state.page);
  state.section='apps';
}
function persist(){if(KEY_PREVIEW_COUNT)return;try{localStorage.setItem(themeStorageKey('settings'),JSON.stringify({configs:state.configs,profile:state.profile,volume:state.volume,color:state.color,lightMode:state.lightMode,system:state.system,language:state.language,photoMode:state.photoMode}));}catch{}}
if(route.get('page')==='media')state.page=state.section='media';
if(route.get('page')==='apps'){state.page=state.section='apps';state.appPage=route.get('p')==='2'&&appsForMode().length>APPS_PER_PAGE?1:0;}
const cfg=()=>state.configs[state.profile];
let transport=null,lastCommand=null,slideTimer=0,toastTimer=0;
function command(type,payload){if(KEY_PREVIEW_COUNT)return;if(state.mode==='hub'&&['setKeyboardConfig','selectProfile'].includes(type))return;const detail={type,payload};lastCommand=detail;window.dispatchEvent(new CustomEvent('hub-command',{detail}));if(transport)Promise.resolve().then(()=>transport(detail)).catch(()=>toast('连接中断，请重试'));}
window.HubBridge={updatePhysicalRT(enabled){if(typeof enabled!=='boolean')return;state.physicalRT=enabled;const rtEl=document.getElementById('rt-preview');if(rtEl)rtEl.checked=enabled;const notice=document.querySelector('#live .toast');if(enabled&&notice?.textContent===tr('请先打开实体 RT 按键'))notice.remove();},updateConnection(mode){if(!Object.hasOwn(CONNECTION_LABELS,mode))return;state.connection=mode;if(mode==='disconnected'){state.physicalRT=null;const rtEl=document.getElementById('rt-preview');if(rtEl)rtEl.checked=false;HubBridge.updateBattery(null);}refreshConnection();},updateBattery(data){const value=typeof data==='number'?{level:data}:data;if(value!==null&&(!value||!Number.isFinite(value.level)))return;state.battery={level:value===null?null:Math.round(clamp(value.level,0,100)),charging:value?.charging===true};refreshBattery();},setTransport(fn){transport=typeof fn==='function'?fn:null;},updateWindows(list){state.windows=Array.isArray(list)?list.filter(w=>w&&typeof w.id==='string').map(w=>({...w})):[];if(state.page==='desktop')render();},updatePressDepth(n){state.depth=clamp(n,0,TRAVEL_MAX_MM);updateTravel();},updateTelemetry(data){for(const k of Object.keys(state.telemetry))if(Number.isFinite(data?.[k]))state.telemetry[k]=Math.max(0,data[k]);if(state.page==='performance')render();},updateVolume(n){if(!Number.isFinite(n))return;state.volume=Math.round(clamp(n,0,100));updateVolume();},get lastCommand(){return lastCommand;}};
const colors=[['彩色','conic-gradient(#ff5267,#ffe65f,#90df63,#68e7ef,#4388ff,#bf78ee,#ff5267)'],['红色','#fa505c'],['黄色','#f8d95b'],['黄绿色','#b3e75a'],['绿色','#59d487'],['冰蓝色','#94e4f4'],['深蓝色','#497af1'],['紫色','#b68aeb'],['白色','#f3f6f7']];
const tracks=[['Evening Current','BEAST SESSIONS'],['Soft Horizons','DESK SESSIONS'],['Blue Hour','NIGHT SESSIONS']];
const range=(key,val,min=0,max=100,step=1,label='')=>`<input type="range" data-range="${key}" aria-label="${label||key}" min="${min}" max="${max}" step="${step}" value="${val}" style="--pct:${(val-min)/(max-min)*100}%">`;
const selectLabels={lightSleepMinutes:'休眠时间',polling:'回报率',lightMode:'灯光模式',system:'系统模式',language:'界面语言'};
const select=(key,values,current)=>`<div class="custom-select"><select hidden tabindex="-1" aria-hidden="true" data-select="${key}">${values.map(v=>`<option value="${v}" ${String(v)===String(current)?'selected':''}>${esc(v)}${key==='polling'?' Hz':''}</option>`).join('')}</select><button class="select-trigger" data-select-trigger="${key}" aria-label="${selectLabels[key]||key}：${esc(current)}${key==='polling'?' Hz':''}" aria-haspopup="listbox" aria-expanded="false"><span>${esc(current)}${key==='polling'?' Hz':''}</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4"/></svg></button></div>`;

/* Unified window.BEAST_SKIN extension helpers (all hooks optional with safe fallbacks). */
function skinPart(prop, ...args) {
  const skin = window.BEAST_SKIN;
  if (!skin || skin[prop] === undefined || skin[prop] === null) return null;
  const val = typeof skin[prop] === 'function' ? skin[prop](...args) : skin[prop];
  return typeof val === 'string' ? val : '';
}
function skinProfile(num) {
  const custom = skinPart('profile', num);
  if (custom) return custom;
  const label = tr('配置' + num);
  return `${esc(label.slice(0, -1))}<span class="one">${esc(label.slice(-1))}</span>`;
}
function skinHeroMarkup(screenIndex, mode) {
  return skinPart('heroMarkup', screenIndex, mode) || '';
}
function skinAlbumArt() {
  return skinPart('albumArt') || '';
}
function skinSlidersIcon() {
  const custom = skinPart('slidersIcon');
  if (custom !== null) return custom;
  return icon('sliders');
}

function title(text,back=false,tail=''){
  const badge=skinPart('titleBadge',text)||'';
  return `<div class="screen-title">${back?'<button class="back" data-back aria-label="返回">‹</button>':''}<h2>${text}</h2>${badge}${tail}</div>`;
}
const actionChevron='<svg class="arrow action-chevron" viewBox="0 0 23 30" width="9" height="12" aria-hidden="true" focusable="false"><path fill="currentColor" d="M0 0 23 15 0 30V23L12 15 0 7Z"/></svg>';
const quick=(text,page,ico,fallbackIco)=>`<button class="quick" data-go="${page}">${ico?icon(ico,fallbackIco):''}<span>${text}</span>${actionChevron}</button>`;
function travel(){return `<div class="travel" role="slider" tabindex="0" aria-label="按压测试" aria-valuemin="0" aria-valuemax="${TRAVEL_MAX_MM.toFixed(2)}" aria-valuenow="${state.depth}" aria-valuetext="${state.depth.toFixed(2)} mm"><div class="travel-reading"><b>${state.depth.toFixed(2)}</b><small>mm</small></div><div class="ruler"><div class="travel-fill" style="height:${state.depth/TRAVEL_MAX_MM*100}%"></div><div class="travel-marker" style="top:${state.depth/TRAVEL_MAX_MM*100}%"></div></div><small class="travel-max">${TRAVEL_MAX_MM.toFixed(2)}</small></div>`;}

function pageContent(page,staticId='live'){
if(FEATURE_PAGES.includes(page))return featurePage(page);
const c=cfg();
const captionBadge=skinPart('homeCaptionBadge')||'';
if(page==='home'&&state.mode==='docked'){
  const heroArt=skinHeroMarkup(staticId,'docked');
  const heroSlot=heroArt?`<div class="keyboard-art">${heroArt}</div>`:'';
  return `<div class="dock-main"><div><div class="caption">当前配置${captionBadge}</div><div class="profile-name">${skinProfile(state.profile+1)}</div><div class="micro">PROFILE / <strong>0${state.profile+1}</strong></div></div>${heroSlot}</div><div class="dock-stats"><div><label>Rapid Trigger</label><b class="rt-value">${rtSummary()}</b></div><div><label>回报率</label><b>${c.polling}</b><small>Hz</small></div></div><button class="full-action" data-go="keyboard">${skinSlidersIcon()}<span>调整键盘参数</span>${actionChevron}</button><div class="row2 home-shortcuts">${quick('屏幕亮度','brightness','brightness','light')}${quick('灯光设置','lighting','lighting','bulb')}</div>`;
}
if(page==='home'){
  const hubHero=skinHeroMarkup(staticId,'hub');
  return `<div class="hub-overview"><div class="port-total hub-hero"><div><div class="caption">总电流${captionBadge}</div><strong>${state.ports.reduce((sum,p)=>sum+p.current,0).toLocaleString()} <small>mA</small></strong></div><div class="hub-port-icon">${hubHero||icon('hub')}<span>2 USB-C · 1 USB-A</span></div></div><div class="ports">${state.ports.map(p=>`<div class="port"><b>${p.name}</b><span>${p.voltage.toFixed(1)} V <em>/</em> ${p.current.toLocaleString()} mA</span></div>`).join('')}</div><button class="full-action" data-go="media">${icon('media')}<span>媒体控制</span>${actionChevron}</button></div>`;
}
if(page==='keyboard')return state.mode==='docked'?keyboardPage():'';
if(page==='media')return `${title('正在播放')}<div class="music-card"><div class="album-art">${skinAlbumArt()}</div><div><div class="track-title">${tracks[state.track][0]}</div><div class="track-sub">${tracks[state.track][1]}</div><div class="progress-track"><i style="width:42%"></i></div><div class="track-time"><span>01:42</span><span>04:08</span></div></div></div><div class="transport"><button data-track="-1" aria-label="上一首">${icon('prev')}</button><button class="play" data-play aria-label="${state.playing?'暂停':'播放'}">${icon(state.playing?'pause':'play')}</button><button data-track="1" aria-label="下一首">${icon('next')}</button></div>${volumeKeys()}<div class="row2">${quick('屏幕亮度','brightness','brightness','light')}${state.mode==='docked'?quick('灯光设置','lighting','lighting','bulb'):''}</div>`;
if(page==='apps'){
  const apps=appsForMode();
  const pageCount=Math.ceil(apps.length/APPS_PER_PAGE);
  const start=state.appPage*APPS_PER_PAGE;
  const tiles=apps.slice(start,start+APPS_PER_PAGE).map(([label,appPage,ico])=>
    `<button class="app-tile" data-go="${appPage}">${icon(appPage,ico)}<span>${label}</span></button>`
  ).join('');
  const pager=pageCount>1?`<div class="app-pagination"><button data-app-page="${Math.max(0,state.appPage-1)}" aria-label="上一页" ${state.appPage===0?'disabled':''}>‹</button><span>${state.appPage+1} / ${pageCount}</span><button data-app-page="${Math.min(pageCount-1,state.appPage+1)}" aria-label="下一页" ${state.appPage===pageCount-1?'disabled':''}>›</button></div>`:'';
  return `${title('应用')}<div class="apps-grid">${tiles}</div>${pager}`;
}
if(page==='brightness'){
  return `<div class="hub-brightness">
    ${title('显示亮度',true)}
    <header>${icon('brightness','light')}<span>HUB 屏幕</span></header>
    ${range('brightness',state.brightness,1,100,1,'HUB 屏幕亮度')}
    <header>${icon('desktop')}<span>电脑屏幕</span></header>
    <div class="brightness-keys" role="group" aria-label="电脑屏幕亮度">
      <button type="button" data-brightness-step="-1" aria-label="降低电脑屏幕亮度">−</button>
      <button type="button" data-brightness-step="1" aria-label="提高电脑屏幕亮度">+</button>
    </div>
  </div>`;
}

if(page==='performance'){const t=state.telemetry;return `${title('性能监测',true)}<div class="performance"><div class="metric"><label>CPU 负载</label><b>${t.cpu}<small> % / ${t.temp}°C</small></b><div class="meter"><i style="width:${clamp(t.cpu,0,100)}%"></i></div></div><div class="metric"><label>内存占用</label><b>${t.memory}<small> / ${t.memoryTotal} GB</small></b><div class="meter"><i style="width:${clamp(t.memory/Math.max(t.memoryTotal,1)*100,0,100)}%"></i></div></div></div>`;}
if(page==='album')return `${title('相册',true,`<span class="photo-count">${state.photos.length} 张</span>`)}<div class="photo-grid">${state.photos.map(p=>`<button class="photo-thumb ${p.id===state.selectedPhoto?'selected':''}" data-photo="${esc(p.id)}" aria-label="选择 ${esc(p.name)}"><img src="${esc(p.src)}" alt="${esc(p.name)}"></button>`).join('')||'<div class="empty">相册中还没有图片<small>请在网页驱动上传并同步</small></div>'}</div><div class="mode-chips">${['循环播放','随机播放','静态展示'].map(m=>`<button data-photo-mode="${m}" class="${state.photoMode===m?'selected':''}">${m}</button>`).join('')}</div><button class="full-action" data-apply-photo ${state.photos.length?'':'disabled'}>全屏展示 ${actionChevron}</button>`;
if(page==='photoFull'){const p=state.photos[state.photoIndex];return `<div class="full-photo">${p?`<img id="fullscreen-photo" src="${esc(p.src)}" alt="${esc(p.name)}">`:''}<button class="full-exit" data-back aria-label="退出全屏">‹</button><span class="photo-mode-label">${state.photoMode}</span></div>`;}
if(page==='knob')return VolumeDial.markup(state.volume,expansionPager('knob'));
if(page==='touch')return `${title('触控板',true)}<div class="touch-area" aria-label="触控区域"><i class="touch-dot"></i></div><div class="mouse-buttons">${['左键','中键','右键'].map((s,i)=>`<button data-mouse="${i}" aria-label="${s}">${s}</button>`).join('')}</div>`;
if(page==='desktop')return `${title('桌面控制',true,`<span class="photo-count">${state.windows.length} 个窗口</span>`)}<div class="window-grid">${state.windows.map(w=>`<button class="window-button ${w.active?'selected':''}" data-window="${esc(w.id)}"><span class="window-icon" style="--app-bg:${/^#[0-9a-f]{3,8}$/i.test(w.bg)?w.bg:'#163e65'};--app-color:${/^#[0-9a-f]{3,8}$/i.test(w.color)?w.color:'#76c6ff'}">${esc(w.mark||w.name?.slice(0,2)||'▣')}</span><strong>${esc(w.name)}</strong><small>${esc(w.title||'')}${w.minimized?' · 已最小化':''}</small>${w.active?'<i class="window-dot"></i>':''}</button>`).join('')||'<div class="empty">暂无可切换的窗口</div>'}</div>`;
if(page==='themes')return screenThemePage();
if(page==='settings'){
  const systemRow=state.mode==='docked'?`<div class="setting-row"><span>系统模式</span>${select('system',['Windows','macOS','Linux'],state.system)}</div>`:'';
  return `${title('设备设置',true)}<div class="setting-row"><span>HUB 屏幕亮度</span><button class="pill" data-go="brightness"><span>调节</span>${actionChevron}</button></div>${systemRow}<div class="setting-row"><span>界面语言</span>${select('language',LANGUAGES,state.language)}</div>`;
}
if(page==='calculator')return `${title('计算器',true)}<div class="calc-output" id="calc-output">${esc(state.calc)}</div><div class="calc-grid">${['C','±','%','÷','7','8','9','×','4','5','6','−','1','2','3','+','⌫','0','.','='].map(k=>`<button data-calc="${k}">${k}</button>`).join('')}</div>`;
return '';
}
const CONNECTION_LABELS={'2.4g':'2.4G',wired:'有线',bluetooth:'蓝牙',disconnected:'未连接'};
function connectionMarkup(){return `<i aria-hidden="true"></i><span>${esc(tr(CONNECTION_LABELS[state.connection]))}</span>`;}
function refreshConnection(){document.querySelectorAll('.connection-state').forEach(el=>{el.innerHTML=connectionMarkup();el.classList.toggle('offline',state.connection==='disconnected');el.setAttribute('aria-label',tr('键盘连接')+'：'+tr(CONNECTION_LABELS[state.connection]));});document.querySelectorAll('[data-connection-preview]').forEach(b=>{const selected=b.dataset.connectionPreview===state.connection;b.classList.toggle('selected',selected);b.setAttribute('aria-pressed',selected);});}
function batteryLabel(){const b=state.battery;return tr('键盘电量')+'：'+(b.level===null?tr('未知'):b.level+'%')+(b.charging?' · '+tr('充电中'):'');}
function batteryMarkup(){const b=state.battery;return `<svg class="battery-icon" viewBox="0 0 25 16" aria-hidden="true"><rect class="battery-outline" x=".75" y="2.25" width="20.5" height="11.5" rx="2.5"/><path class="battery-tip" d="M23 6v4"/><rect class="battery-fill" x="3" y="4.5" width="${(b.level??0)/100*16}" height="7" rx=".8"/></svg><span>${b.level===null?'—':b.level+'%'}</span>${b.charging?'<svg class="battery-charge" viewBox="0 0 10 16" aria-hidden="true"><path d="M6 0 0 9h4l-1 7 7-10H6Z"/></svg>':''}`;}
function refreshBattery(){document.querySelectorAll('.battery-state').forEach(el=>{el.innerHTML=batteryMarkup();el.classList.toggle('low',state.battery.level!==null&&state.battery.level<=20&&!state.battery.charging);el.classList.toggle('charging',state.battery.charging);el.setAttribute('aria-label',batteryLabel());el.title=batteryLabel();});}
function statusBar(page){
  if(state.mode==='hub'&&page==='brightness'){
    return '<div class="status hub-brightness-status"><span class="status-brand">BEAST / HUB</span></div>';
  }
  return `<div class="status"><span class="connection-state ${state.connection==='disconnected'?'offline':''}" role="status" aria-label="${tr('键盘连接')}：${tr(CONNECTION_LABELS[state.connection])}">${connectionMarkup()}</span><span class="status-brand">BEAST / ${state.mode==='docked'?'KEYBOARD':'HUB'}</span><span class="battery-state ${state.battery.level!==null&&state.battery.level<=20&&!state.battery.charging?'low':''} ${state.battery.charging?'charging':''}" role="status" aria-label="${batteryLabel()}" title="${batteryLabel()}">${batteryMarkup()}</span></div>`;
}
function shell(page=state.page,section=state.section,id='live'){if(page==='clock')return HubClock.markup();if(['photoFull','knob','keys','binding','tuning','muyu'].includes(page))return pageContent(page,id);const tabs=[['home','概览','home'],...(state.mode==='docked'?[['keyboard','键盘','keyboard']]:[]),['media','媒体','media'],['apps','应用','apps']];return `${statusBar(page)}<div class="body">${pageContent(page,id)}</div><nav class="nav" style="grid-template-columns:repeat(${tabs.length},1fr)">${tabs.map(([page,label,ico])=>`<button data-nav="${page}" class="${section===page?'active':''}" aria-label="${label}">${icon(ico)}<span>${label}</span></button>`).join('')}</nav>`;}
function go(page){if(!pageAvailable(page))return;state.history.push({page:state.page,section:state.section});if(state.page==='home'){state.section=page==='keyboard'?(state.mode==='docked'?'keyboard':'apps'):page==='media'?'media':page==='ports'?'ports':'apps';}state.page=page;render();}
function back(){const p=state.history.pop();state.page=p?.page||'apps';state.section=p?.section||'apps';render();}
// A keyboard session starts on entry from another section, not on a settings redraw.
const KEYBOARD_ENTRY_MS = 1500;
let keyboardEntryTimer;
function endKeyboardEntry(){
  clearTimeout(keyboardEntryTimer);
  keyboardEntryTimer = undefined;
  live.removeAttribute('aria-busy');
  live.querySelector('.keyboard-loading')?.remove();
  const panel = live.querySelector('.body[inert]');
  if(panel) panel.inert=false;
}
function updateKeyboardEntry(previousPage){
  if(state.page!=='keyboard'){
    if(keyboardEntryTimer!==undefined) endKeyboardEntry();
    return;
  }
  if(!['keyboard','keySettings','tuning'].includes(previousPage)){
    keyboardEntryTimer = setTimeout(endKeyboardEntry, KEYBOARD_ENTRY_MS);
  }
  if(keyboardEntryTimer===undefined)return;
  live.setAttribute('aria-busy','true');
  live.querySelector('.body').inert=true;
  live.insertAdjacentHTML('beforeend',`
    <div class="keyboard-loading" aria-hidden="true">
      <svg viewBox="0 0 68 68" width="68" height="68" fill="none" stroke-width="6.5">
        <circle cx="34" cy="34" r="29" stroke="#32363b"/>
        <circle class="keyboard-loading-arc" cx="34" cy="34" r="29" pathLength="100"
                stroke="#ffda71" stroke-linecap="round" stroke-dasharray="32 100"/>
      </svg>
    </div>`);
}
function render(){if(state.page!=='muyu')state.muyuResetConfirm=false;if(state.page==='tuning'&&!tuningDraftValid()){state.page=state.mode==='docked'?'keyboard':'home';state.section=state.page;}if(state.page!=='tuning')state.tuningDraft=null;if(state.page==='colorPicker'&&!state.colorDraft)state.colorDraft=hexToHSV(state.colorHex);if(state.mode==='hub'&&['keyboard','keySettings','tuning'].includes(state.page)){state.page=state.section='home';state.history=[];}closeSelect(false);clearInterval(slideTimer);const live=document.querySelector('#live');const photoScroll=live.dataset.page===state.page?live.querySelector('.photo-grid')?.scrollTop||0:0;const previousPage=live.dataset.page;live.dataset.page=state.page;live.innerHTML=shell();updateKeyboardEntry(previousPage);const photoGrid=live.querySelector('.photo-grid');if(photoGrid)photoGrid.scrollTop=photoScroll;live.classList.toggle('blue',state.finish==='silver');applyScreenTheme();wirePointers();wireFeatures();localize(live);HubClock.mount();if(state.page==='photoFull'&&state.photoMode!=='静态展示'&&state.photos.length>1)slideTimer=setInterval(nextPhoto,5000);}
function nextPhoto(){const n=state.photos.length;if(n<2)return;state.photoIndex=state.photoMode==='随机播放'?(state.photoIndex+1+Math.floor(Math.random()*(n-1)))%n:(state.photoIndex+1)%n;const p=state.photos[state.photoIndex],img=document.querySelector('#fullscreen-photo');if(img){img.src=p.src;img.alt=p.name;}}
function toast(msg,duration=1800){document.querySelector('#live .toast')?.remove();clearTimeout(toastTimer);const el=document.createElement('div');el.className='toast';el.setAttribute('role','status');el.textContent=tr(msg);document.querySelector('#live').append(el);toastTimer=setTimeout(()=>el.remove(),duration);}
function updateTravel(){const el=document.querySelector('#live .travel');if(!el)return;el.setAttribute('aria-valuenow',state.depth.toFixed(2));el.setAttribute('aria-valuetext',state.depth.toFixed(2)+' mm');el.querySelector('.travel-marker').style.top=state.depth/TRAVEL_MAX_MM*100+'%';el.querySelector('.travel-fill').style.height=state.depth/TRAVEL_MAX_MM*100+'%';el.querySelector('.travel-reading b').textContent=state.depth.toFixed(2);}

function updateVolume(){VolumeDial.sync(state.volume);}
function setVolume(n){state.volume=Math.round(clamp(n,0,100));persist();updateVolume();command('setVolume',{value:state.volume});}
const live=document.querySelector('#live');
bindVolumeKeys(live);
function setDisplayBrightness(target,value){
  state[target]=value;
  command('setBrightness',{target,value});
  persistFeatures();
}
bindStepKeys(live,'[data-brightness-step]','brightness',button=>{
  const next=clamp(Number(state.computerBrightness)+Number(button.dataset.brightnessStep),1,100);
  if(next!==state.computerBrightness)setDisplayBrightness('computerBrightness',next);
  toast(tr('电脑屏幕亮度')+'  '+next+'%',800);
  return next>1&&next<100;
});
live.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.hasAttribute('data-select-trigger')){openSelect(b);return;}if(b.hasAttribute('data-back'))return back();if(b.dataset.nav){state.page=state.section=b.dataset.nav;state.history=[];render();return;}if(b.dataset.go)return go(b.dataset.go);if(b.hasAttribute('data-toggle-rt')){if(changeKeyboard('rt',!activeKeyboardConfig().rt)!==false)render();}if(b.dataset.profile!==undefined){state.profile=+b.dataset.profile;persist();command('selectProfile',{profile:state.profile+1});render();}if(b.dataset.color){state.color=b.dataset.color;persist();command('setLighting',{mode:state.lightMode,color:state.color,brightness:state.lightBrightness});render();}if(b.dataset.photo){state.selectedPhoto=b.dataset.photo;render();}if(b.dataset.photoMode){state.photoMode=b.dataset.photoMode;persist();render();}if(b.hasAttribute('data-apply-photo')){state.photoIndex=Math.max(0,state.photos.findIndex(p=>p.id===state.selectedPhoto));go('photoFull');}if(b.hasAttribute('data-play')){state.playing=!state.playing;command('media',{action:state.playing?'play':'pause'});render();}if(b.dataset.track){state.track=(state.track+Number(b.dataset.track)+tracks.length)%tracks.length;command('media',{action:Number(b.dataset.track)>0?'next':'previous'});render();}if(b.dataset.window){command('focusWindow',{id:b.dataset.window,restore:true});if(!transport){state.windows=state.windows.map(w=>({...w,active:w.id===b.dataset.window,minimized:w.id===b.dataset.window?false:w.minimized}));render();}}if(b.dataset.calc)calculate(b.dataset.calc);if(b.dataset.mouse!==undefined&&e.detail===0){command('mouseButton',{button:Number(b.dataset.mouse),action:'down'});command('mouseButton',{button:Number(b.dataset.mouse),action:'up'});}});
live.addEventListener('input',e=>{
  const r=e.target,key=r.dataset.range;
  if(!key)return;
  const val=clamp(r.value,+r.min,+r.max);
  r.style.setProperty('--pct',((val-r.min)/(r.max-r.min))*100+'%');
  if(key==='brightness'||key==='computerBrightness')return setDisplayBrightness(key,val);
  if(key==='hue'){state.colorDraft.h=val;updateColorDraft();}
  else if(['lightBrightness','lightSpeed'].includes(key)){state[key]=val;sendLighting();}
  persist();persistFeatures();
});
live.addEventListener('change',e=>{const key=e.target.dataset.select;if(!key)return;syncSelect(e.target);if(key==='polling'){cfg().polling=+e.target.value;command('setKeyboardConfig',{profile:state.profile+1,scope:'all',parameter:'polling',value:cfg().polling});}else state[key]=e.target.value;persist();if(key==='language'){render();renderGallery();}else if(['lightMode','lightSleepMinutes'].includes(key)){if(key==='lightMode'&&state.lightMode==='自定义模式'&&state.lightCustom){const saved=state.lightCustom;state.lightBrightness=saved.brightness;state.lightSpeed=saved.speed;state.color=saved.color==='rainbow'?'彩色':'自定义';if(saved.color!=='rainbow')state.colorHex=saved.color;state.lightZone=saved.zone;state.lightSleep=saved.sleep;state.lightSleepMinutes=saved.sleepMinutes+'分钟';state.lightReverse=saved.reverse;}sendLighting();render();}else if(key!=='polling')command('setDeviceSetting',{key,value:state[key]});});
let selectPopup=null,selectAnchor=null;
function syncSelect(native){const trigger=native.parentElement.querySelector('.select-trigger'),label=native.selectedOptions[0]?.textContent||native.value;trigger.querySelector('span').textContent=tr(label);trigger.setAttribute('aria-label',`${selectLabels[native.dataset.select]}：${label}`);}
function closeSelect(restore=true){const anchor=selectAnchor;selectPopup?.remove();selectPopup=null;selectAnchor=null;if(anchor){anchor.setAttribute('aria-expanded','false');anchor.removeAttribute('aria-controls');if(restore&&anchor.isConnected)anchor.focus({preventScroll:true});}}
function openSelect(anchor,edge){if(selectAnchor===anchor){closeSelect();return;}closeSelect(false);const native=anchor.parentElement.querySelector('select');const popup=document.createElement('div');popup.className='select-menu';popup.id='live-select-menu';popup.setAttribute('role','listbox');popup.setAttribute('aria-label',selectLabels[native.dataset.select]);popup.innerHTML=[...native.options].map((o,i)=>`<button role="option" tabindex="-1" data-option-index="${i}" aria-selected="${o.selected}" class="select-option ${o.selected?'selected':''}"><span>${esc(o.textContent)}</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3 8 3 3 7-7"/></svg></button>`).join('');localize(popup);live.append(popup);selectPopup=popup;selectAnchor=anchor;anchor.setAttribute('aria-expanded','true');anchor.setAttribute('aria-controls',popup.id);
const screenRect=live.getBoundingClientRect(),r=anchor.getBoundingClientRect(),scale=screenRect.width/480;const width=Math.max(native.dataset.select==='lightMode'?190:146,r.width/scale),left=clamp((r.right-screenRect.left)/scale-width,12,480-width-12),bottom=(r.bottom-screenRect.top)/scale,top=(r.top-screenRect.top)/scale;const natural=popup.scrollHeight,lower=408-bottom-6,upper=top-12-6,up=natural>lower&&upper>lower;const height=Math.min(natural,Math.max(50,up?upper:lower));popup.style.cssText=`width:${width}px;left:${left}px;max-height:${height}px;top:${up?top-height-6:bottom+6}px`;popup.dataset.direction=up?'up':'down';
const options=[...popup.querySelectorAll('[role="option"]')];let active=edge==='last'?options.length-1:edge==='first'?0:Math.max(0,native.selectedIndex);function focus(index){active=(index+options.length)%options.length;options.forEach((o,i)=>o.tabIndex=i===active?0:-1);options[active].focus({preventScroll:true});options[active].scrollIntoView({block:'nearest'});}focus(active);
popup.onclick=e=>{const option=e.target.closest('[data-option-index]');if(!option)return;native.selectedIndex=+option.dataset.optionIndex;native.dispatchEvent(new Event('change',{bubbles:true}));closeSelect();};popup.onkeydown=e=>{if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){e.preventDefault();focus(e.key==='Home'?0:e.key==='End'?options.length-1:active+(e.key==='ArrowDown'?1:-1));}else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();closeSelect();}else if(e.key==='Tab'){closeSelect();}else if(e.key.length===1&&!e.ctrlKey&&!e.metaKey){const next=options.findIndex((o,i)=>i>active&&o.textContent.trim().toLowerCase().startsWith(e.key.toLowerCase()));const first=options.findIndex(o=>o.textContent.trim().toLowerCase().startsWith(e.key.toLowerCase()));if(next>=0||first>=0){e.preventDefault();focus(next>=0?next:first);}}};
}
live.addEventListener('keydown',e=>{const trigger=e.target.closest('[data-select-trigger]');if(trigger&&['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();openSelect(trigger,e.key==='ArrowUp'?'last':undefined);}});
document.addEventListener('pointerdown',e=>{if(selectPopup&&!selectPopup.contains(e.target)&&!selectAnchor?.contains(e.target))closeSelect(false);});
document.addEventListener('focusin',e=>{if(selectPopup&&!selectPopup.contains(e.target)&&e.target!==selectAnchor)closeSelect(false);});
function wirePointers(){
const travelEl=live.querySelector('.travel');if(travelEl){const update=e=>{const rect=travelEl.querySelector('.ruler').getBoundingClientRect();state.depth=clamp((e.clientY-rect.top)/rect.height*TRAVEL_MAX_MM,0,TRAVEL_MAX_MM);updateTravel();};travelEl.onpointerdown=e=>{travelEl.setPointerCapture(e.pointerId);update(e);};travelEl.onpointermove=e=>{if(travelEl.hasPointerCapture(e.pointerId))update(e);};travelEl.onpointerup=travelEl.onpointercancel=e=>{if(travelEl.hasPointerCapture(e.pointerId))travelEl.releasePointerCapture(e.pointerId);};travelEl.onkeydown=e=>{if(['ArrowUp','ArrowDown','Home','End'].includes(e.key)){e.preventDefault();state.depth=e.key==='Home'?0:e.key==='End'?TRAVEL_MAX_MM:clamp(state.depth+(e.key==='ArrowDown'?.1:-.1),0,TRAVEL_MAX_MM);updateTravel();}};}
VolumeDial.mount(live.querySelector('.u463'),setVolume);
const area=live.querySelector('.touch-area');if(area){let previous=null;const update=e=>{const r=area.getBoundingClientRect(),x=clamp((e.clientX-r.left)/r.width,0,1),y=clamp((e.clientY-r.top)/r.height,0,1);area.querySelector('.touch-dot').style.left=x*100+'%';area.querySelector('.touch-dot').style.top=y*100+'%';if(previous)command('pointerMove',{dx:(x-previous.x)*440,dy:(y-previous.y)*233});previous={x,y};};area.onpointerdown=e=>{area.setPointerCapture(e.pointerId);previous=null;update(e);};area.onpointermove=e=>{if(area.hasPointerCapture(e.pointerId))update(e);};area.onpointerup=area.onpointercancel=e=>{previous=null;if(area.hasPointerCapture(e.pointerId))area.releasePointerCapture(e.pointerId);};area.onwheel=e=>{e.preventDefault();command('pointerScroll',{dx:e.deltaX,dy:e.deltaY});};area.oncontextmenu=e=>e.preventDefault();}
live.querySelectorAll('[data-mouse]').forEach(b=>{b.onpointerdown=e=>{e.preventDefault();b.setPointerCapture(e.pointerId);b.classList.add('pressed');command('mouseButton',{button:+b.dataset.mouse,action:'down'});};const release=()=>{if(b.classList.contains('pressed')){b.classList.remove('pressed');command('mouseButton',{button:+b.dataset.mouse,action:'up'});}};b.onpointerup=b.onpointercancel=b.onlostpointercapture=release;});
}
const cards=[['home','home','01 / Home','Overview'],['keyboard','keyboard','02 / Keyboard','All · Per-Key'],['lighting','apps','03 / Lighting','19 Effects'],['colorPicker','apps','04 / Color Picker','Custom HSV'],['knob','apps','05 / Extras','Volume Dial'],['keys','apps','06 / Custom Keys','Macro Grid'],['todo','apps','07 / To-Do','Quick Tasks'],['muyu','apps','08 / Muyu','Strike Counter'],['album','apps','09 / Album','Sync · Fullscreen'],['media','media','10 / Media','Now Playing'],['touch','apps','11 / Touchpad','3-Button Pad'],['settings','apps','12 / Settings','5 Languages'],['clock','apps','13 / Clock','10 Watch Faces']];
function renderGallery(){if(embeddedReview){resize();return;}const gallery=document.querySelector('#gallery');if(!gallery)return;gallery.innerHTML=cards.filter(([page])=>pageAvailable(page)).map(([page,section,label,sub],i)=>`<article class="tile"><div class="mini" data-preview="${page}" data-section="${section}" role="button" tabindex="0" aria-label="Preview ${label}"><div class="mini-wrap" inert aria-hidden="true"><div data-page="${page}" class="screen ${state.finish==='silver'?'blue':''}">${shell(page,section,'card-'+i)}</div></div></div><div class="tile-heading">${label}<span>${sub}</span></div></article>`).join('');document.querySelectorAll('#gallery .screen').forEach(localize);applyScreenTheme();const clockCard=document.querySelector('#gallery .hub-clock');if(clockCard)HubClock.update(clockCard,new Date());resize();}
function resize(){if(embeddedReview)return;document.querySelectorAll('.mini').forEach(m=>{const scale=(m.clientWidth-20)/480;m.querySelector('.mini-wrap').style.transform=`scale(${scale})`;m.style.height=480*scale+20+'px';});const device=document.querySelector('#device');if(!device)return;const stage=device.parentElement;const scale=Math.min(1,stage.clientWidth/540);device.style.transform=`scale(${scale})`;device.style.marginBottom=(device.offsetHeight*(scale-1))+'px';}
document.querySelectorAll('[data-finish]').forEach(b=>b.onclick=()=>{state.finish=b.dataset.finish;document.querySelectorAll('[data-finish]').forEach(x=>x.classList.toggle('active',x===b));document.querySelector('#device')?.classList.toggle('silver',state.finish==='silver');render();renderGallery();});
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{if(state.mode!==b.dataset.mode)state.appPage=0;state.mode=b.dataset.mode;state.keyCapture=false;state.scope='all';state.page=state.section='home';state.history=[];document.querySelectorAll('[data-mode]').forEach(x=>x.classList.toggle('selected',x===b));render();renderGallery();});
function preview(e){const card=e.target.closest('[data-preview]');if(!card)return;state.page=card.dataset.preview;state.section=card.dataset.section;if(state.section==='apps')state.appPage=appPageFor(state.page);state.history=['home','keyboard','media'].includes(state.page)?[]:[{page:state.section==='media'?'media':'apps',section:state.section}];render();document.querySelector('.stage')?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth',block:'center'});}
const galleryEl=document.querySelector('#gallery');if(galleryEl){galleryEl.onclick=preview;galleryEl.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();preview(e);}};}
window.addEventListener('resize',resize);document.addEventListener('keydown',e=>{if(e.key==='Escape'&&['photoFull','knob','keys','clock'].includes(state.page))back();});
async function refreshAlbum(){try{const data=await AlbumStore.read();state.photos=data??AlbumStore.defaults();if(!state.photos.some(p=>p.id===state.selectedPhoto))state.selectedPhoto=state.photos[0]?.id||'';state.photoIndex=clamp(state.photoIndex,0,Math.max(0,state.photos.length-1));if(state.page==='photoFull'&&!state.photos.length){back();}else if(['album','photoFull'].includes(state.page))render();renderGallery();}catch{toast('相册存储不可用');}}
if('BroadcastChannel' in window){const channel=new BroadcastChannel(themeStorageKey('album'));channel.onmessage=refreshAlbum;}
window.addEventListener('focus',refreshAlbum);document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('selected',b.dataset.mode===state.mode));setupFeatures();setupTuning();render();renderGallery();refreshAlbum();

document.querySelectorAll('[data-connection-preview]').forEach(b=>b.onclick=()=>HubBridge.updateConnection(b.dataset.connectionPreview));refreshConnection();

if(KEY_PREVIEW_COUNT){const noteEl=document.querySelector('.key-preview-note');if(noteEl)noteEl.textContent=`${KEY_PREVIEW_COUNT}-key sample preview (changes are not saved)`;document.querySelector(`[data-key-preview="${KEY_PREVIEW_COUNT}"]`)?.classList.add('selected');}

// This demo switch emulates the hardware RT prerequisite only.
document.getElementById('rt-preview')?.addEventListener('change',e=>HubBridge.updatePhysicalRT(e.target.checked));

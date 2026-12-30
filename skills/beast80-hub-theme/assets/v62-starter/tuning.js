// Parameter editing is a local draft until the user explicitly confirms.
function openTuning(parameter){
  if(state.mode!=='docked'||state.page!=='keyboard'||!KEYBOARD_PARAMETERS.includes(parameter))return;
  const c=activeKeyboardConfig();
  if((state.scope==='single'&&!state.selectedKey)||(parameter!=='actuation'&&!c.rt))return;
  state.keyCapture=false;
  state.tuningDraft={parameter,profile:state.profile,scope:state.scope,key:state.selectedKey,rt:c.rt,original:c[parameter],value:Math.round(c[parameter]*100)};
  go('tuning');
  live.querySelector('[data-tuning-slider]')?.focus({preventScroll:true});
}
function tuningDraftValid(){
  const d=state.tuningDraft;
  return !!d&&state.mode==='docked'&&state.profile===d.profile&&state.scope===d.scope&&(d.scope!=='single'||state.selectedKey===d.key)&&activeKeyboardConfig()[d.parameter]===d.original&&activeKeyboardConfig().rt===d.rt;
}
function tuningPage(){
  const d=state.tuningDraft;if(!d)return '';
  const label=d.parameter==='actuation'?(d.rt?'首次触发':'机械触发'):d.parameter==='press'?'RT 按下灵敏度':'RT 抬起灵敏度';
  return `<section class="tuning-page" aria-labelledby="tuning-title"><header class="tuning-heading"><div class="tuning-context"><span>${tr('配置'+(d.profile+1))}</span><i></i><span>${tr(d.scope==='single'?'单键调整':'全键调整')}</span>${d.scope==='single'?`<strong data-user-text>${esc(distinctKeyLabel(d.key))}</strong>`:''}</div><h2 id="tuning-title">${tr(label)}</h2></header><div class="tuning-adjustment"><button class="tuning-step" data-tuning-step="-1" aria-label="${tr('减少')} 0.01 mm" ${d.value<=1?'disabled':''}>−</button><div class="tuning-readout"><output aria-live="polite" aria-atomic="true" data-tuning-value>${(d.value/100).toFixed(2)}</output><span>mm</span></div><button class="tuning-step" data-tuning-step="1" aria-label="${tr('增加')} 0.01 mm" ${d.value>=330?'disabled':''}>＋</button></div><p class="tuning-step-note">每次调整 0.01 mm</p><div class="tuning-slider-area"><input data-tuning-slider type="range" min="1" max="330" step="1" value="${d.value}" style="--pct:${(d.value-1)/329*100}%" aria-label="${tr(label)}" aria-valuetext="${(d.value/100).toFixed(2)} mm"><div class="tuning-endpoints"><span>0.01 mm</span><span>3.30 mm</span></div></div><p class="tuning-confirm-note">确认后生效</p><footer class="tuning-actions"><button data-tuning-cancel>取消</button><button data-tuning-confirm>确认</button></footer></section>`;
}
function updateTuning(value){
  if(!tuningDraftValid())return;
  const d=state.tuningDraft;d.value=Math.round(clamp(value,1,330));
  live.querySelector('[data-tuning-value]').textContent=(d.value/100).toFixed(2);
  const slider=live.querySelector('[data-tuning-slider]');slider.value=d.value;slider.style.setProperty('--pct',((d.value-1)/329*100)+'%');slider.setAttribute('aria-valuetext',(d.value/100).toFixed(2)+' mm');
  live.querySelector('[data-tuning-step="-1"]').disabled=d.value===1;
  live.querySelector('[data-tuning-step="1"]').disabled=d.value===330;
}
function closeTuning(confirm=false){
  const d=state.tuningDraft;
  if(confirm&&tuningDraftValid()&&d.value/100!==d.original)changeKeyboard(d.parameter,d.value/100);
  state.tuningDraft=null;back();
  live.querySelector(`[data-open-tuning="${d?.parameter}"]`)?.focus({preventScroll:true});
}
function setupTuning(){
  live.addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.disabled)return;if(b.dataset.openTuning)openTuning(b.dataset.openTuning);if(b.dataset.tuningStep&&state.page==='tuning')updateTuning(state.tuningDraft.value+Number(b.dataset.tuningStep));if(b.hasAttribute('data-tuning-cancel'))closeTuning();if(b.hasAttribute('data-tuning-confirm'))closeTuning(true);});
  live.addEventListener('input',e=>{if(e.target.hasAttribute('data-tuning-slider'))updateTuning(Number(e.target.value));});
  live.addEventListener('keydown',e=>{if(state.page==='tuning'&&e.key==='Escape'){e.preventDefault();closeTuning();}});
}

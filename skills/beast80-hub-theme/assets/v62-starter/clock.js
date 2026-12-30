const HubClock = (() => {
  const key=themeStorageKey('clock');
  const saved=readJSON(key,{});
  let h12=saved?.h12===true;
  let timer,hideTimer;
  const query=new URLSearchParams(location.search);
  const paletteIDs=ChristmasKnit.palettes;
  let palette=Math.max(0,paletteIDs.indexOf(query.get('knit')||saved?.knit));
  const pad=n=>String(n).padStart(2,'0');
  const lang=()=>({'English':'en-US','日本語':'ja','한국어':'ko','Русский':'ru'}[state.language]||'zh-CN');
  const list=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const ticks=list(60,i=>`<i class="${i%5===0?'major':''}"></i>`);
  const indices=list(60,i=>`<i style="--deg:${i*6}deg" class="${i%5?'':'major'}"></i>`);
  const nums=list(12,i=>i===3?'':`<b style="--x:${240+156*Math.sin(i*Math.PI/6)}px;--y:${240-156*Math.cos(i*Math.PI/6)}px">${i||12}</b>`);
  function dial(){
    return `<div class="dial-plate"></div><div class="dial-ticks">${indices}</div>${nums}
      <div class="dial-logo">BEAST</div><div class="dial-date"><span data-day></span><strong data-date></strong></div>
      <div class="hand hour-arm"><i></i></div><div class="hand min-arm"><i></i></div>
      <div class="hand sec-arm"><i></i></div><div class="dial-cap"></div>`;
  }
  function digital(){
    return `<canvas width="1440" height="1440"></canvas>
      <div class="clock-date"><span data-day></span><i></i><span data-date></span></div>
      <div class="clock-time"><span data-hour></span><i></i><span data-minute></span></div>
      <div class="clock-scale"><div class="clock-marks">${ticks}</div>
      <div class="clock-labels"><span>00</span><span>15</span><span>30</span><span>45</span><span>60</span></div></div>`;
  }
  const groups=[['round','flip','dome','noel'],['edge','stack','prism','deck','digital','analog']];
  const designs=groups.flat();
  const names=['圆糖','翻页','弧光','圣诞针织','环刻','叠字','透彩','仪表','山岚','机械'];
  const legacy=typeof saved?.analog==='boolean'?(saved.analog?'analog':'digital'):'round';
  let current=designs.includes(query.get('face'))?query.get('face'):designs.includes(saved?.face)?saved.face:legacy;
  const isHand=name=>['round','dome','edge','prism','analog'].includes(name);
  const ui={round:TrioFaces.round,flip:FlipFace.markup,dome:TrioFaces.dome,edge:BeastFaces.perimeter,stack:BeastFaces.stack,prism:BeastFaces.prism,deck:BeastFaces.deck,digital,analog:dial,noel:ChristmasKnit.markup};
  function face(id){
    return `<div class="clock-art ${id}" role="timer" aria-live="off">${ui[id]()}</div>`;
  }
  function markup(){
    return `<section class="hub-clock" aria-label="时钟">
      ${face(current)}<button class="clock-pad" aria-label="时钟选项" aria-expanded="false"></button>
      <div class="clock-tools" hidden>
        <button data-back aria-label="返回"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button>
        <button data-switch-face aria-label="切换表盘"><svg viewBox="0 0 24 24"><path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"/></svg><span>表盘</span></button>
        <button data-knit hidden aria-label="更换配色"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 1 0 0 18c4 0-1-5 3-5h2c6 0 5-13-5-13Z"/><circle cx="8" cy="9" r="1"/><circle cx="13" cy="7" r="1"/><circle cx="17" cy="10.5" r="1"/><circle cx="7" cy="14" r="1"/></svg></button>
        <button data-hour-cycle></button>
      </div>
      <div class="clock-library" hidden>
        <header><button data-close-library aria-label="返回">‹</button><strong>表盘</strong>
          <button data-group-step="-1" aria-label="上一组表盘">‹</button>
          <span class="clock-index" aria-live="polite"></span>
          <button data-group-step="1" aria-label="下一组表盘">›</button>
        </header>
        <div>${designs.map((id,i)=>`<button data-face="${id}"><div class="thumb" aria-hidden="true"></div><span>${names[i]}</span></button>`).join('')}</div>
      </div></section>`;
  }
  function update(root,now){
    const art=root.querySelector('.clock-art'),id=art.classList[1];
    const find=q=>art.querySelector(q);
    const set=(q,v)=>{find(q).textContent=v};
    const hour=now.getHours(),minute=now.getMinutes(),sec=now.getSeconds();
    if(id==='digital'&&!art.dataset.painted){drawHorizon(find('canvas'));art.dataset.painted='1'}
    const stamp=[now.getFullYear(),now.getMonth(),now.getDate(),hour,minute,lang(),h12].join('-');
    if(art.dataset.stamp!==stamp){
      art.dataset.stamp=stamp;
      const day=now.toLocaleDateString(lang(),{weekday:'short'}).toLocaleUpperCase(lang());
      const date=now.toLocaleDateString(lang(),{month:'short',day:'numeric'}).toLocaleUpperCase(lang());
      const hh=pad(h12?hour%12||12:hour),mm=pad(minute),period=h12?(hour<12?'AM':'PM'):'';
      if(id==='stack')BeastFaces.pair(art,hh,mm,period);
      if(id==='deck')BeastFaces.deckTime(art,hh,mm,period);
      if(id==='edge')art.querySelectorAll('[data-index]').forEach((g,i)=>g.classList.toggle('current',i===hour%12));
      if(id==='flip')FlipFace.update(art,hh,mm,period);
      if(id==='dome')TrioFaces.dateText(art,now,lang());
      if(['edge','prism','deck','digital','analog'].includes(id)){
        set('[data-day]',day);
        set('[data-date]',isHand(id)?pad(now.getDate()):date+(id==='digital'&&h12?'   '+period:''));
      }
      art.setAttribute('aria-label',day+' '+date+' '+now.toLocaleTimeString(lang(),{hour:'2-digit',minute:'2-digit',hour12:h12}));
      if(id==='digital'){set('[data-hour]',hh);set('[data-minute]',mm)}
    }
    if(id==='noel'){
      ChristmasKnit.paint(art,now,pad(h12?hour%12||12:hour),pad(minute),h12?(hour<12?'AM':'PM'):'',palette);
    }else if(isHand(id)){
      const angles=[hour%12*30+minute/2+sec/120,minute*6+sec/10,sec*6];
      if(id==='dome')TrioFaces.datePosition(art,angles);
      if(id==='edge'||id==='prism'){
        const slots=id==='edge'?[90,270,180,0]:[180,0,90,270];
        const safe=slots.find(a=>angles.slice(0,2).every(v=>Math.abs((v-a+540)%360-180)>(a%180===0?37:23)));
        art.querySelector('.face-date').dataset.slot=safe??slots[0];
      }
      if(id==='prism')art.querySelectorAll('.lenses div').forEach((lens,i)=>lens.style.setProperty('--rot',angles[i]+'deg'));
      art.querySelectorAll('.hand').forEach((arm,i)=>arm.style.transform='rotate('+angles[i]+'deg)');
      // The thumbnails stay still. Run only the live face's second sweep.
      if(root.closest('#live, [data-motion]')&&!root.closest('.clock-library')&&id!=='analog'&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
        const time=sec*1000+now.getMilliseconds();
        const sweep=art.sweep;
        if(!sweep||Math.abs(((sweep.currentTime+art.startTime-time+90000)%60000)-30000)>100){
          art.startTime=time;
          for(const el of art.querySelectorAll('.sec-arm,.lenses div:nth-child(3)')){
            el.getAnimations().forEach(a=>a.cancel());
            art.sweep=el.animate([{transform:'rotate(0deg)'},{transform:'rotate(360deg)'}],{duration:60000,iterations:Infinity,delay:-time});
          }
        }
      }
    }else if(id==='deck')BeastFaces.metrics(art,sec);
    else if(id==='digital')art.querySelectorAll('.clock-marks i').forEach((mark,i)=>{
      mark.classList.toggle('past',i<sec);mark.classList.toggle('now',i===sec);
    });
  }
  function tick(){
    clearTimeout(timer);
    const root=document.querySelector('#live .hub-clock');
    if(!root||document.hidden)return;
    update(root,new Date());
    timer=setTimeout(tick,1010-Date.now()%1000);
  }
  document.addEventListener('visibilitychange',tick);
  let select, setPalette;
  function mount(){
    clearTimeout(timer);clearTimeout(hideTimer);
    select=setPalette=null;
    const root=document.querySelector('#live .hub-clock');
    if(!root)return;
    const touch=root.querySelector('.clock-pad'),tools=root.querySelector('.clock-tools');
    const toggle=tools.querySelector('[data-switch-face]'),cycle=tools.querySelector('[data-hour-cycle]');
    const library=root.querySelector('.clock-library'), knit=tools.querySelector('[data-knit]');
    function controls(open){
      clearTimeout(hideTimer);
      tools.hidden=!open;touch.setAttribute('aria-expanded',String(open));
      if(open)hideTimer=setTimeout(()=>{if(!tools.querySelector(':focus-visible'))controls(false)},4500);
    }
    function labels(){
      knit.hidden=current!=='noel';
      cycle.hidden=isHand(current);
      cycle.textContent=h12?'12H':'24H';
      cycle.setAttribute('aria-label',tr(h12?'切换为24小时制':'切换为12小时制'));
    }
    function closeLibrary(){
      const restore=library.contains(document.activeElement);library.hidden=true;touch.inert=false;
      library.querySelectorAll('.thumb').forEach(el=>el.replaceChildren());
      if(restore)touch.focus({preventScroll:true});
    }
    select=id=>{
      if(!designs.includes(id))return;
      current=id;
      controls(false);closeLibrary();
      root.querySelector('.clock-art').outerHTML=face(current);
      writeJSON(key,{face:current,h12,knit:paletteIDs[palette]});
      labels();tick();
      window.dispatchEvent(new CustomEvent('clock-face',{detail:id}));
    };
    const change=step=>select(designs[(designs.indexOf(current)+step+designs.length)%designs.length]);
    labels();tick();
    let page=0;
    const grid=library.querySelector(':scope > div');
    function showGroup(group,focus=false){
      page=(group+groups.length)%groups.length;
      grid.dataset.count=groups[page].length;
      library.querySelector('.clock-index').textContent=(page+1)+' / '+groups.length;
      const now=new Date();
      library.querySelectorAll('[data-face]').forEach(btn=>{
        const id=btn.dataset.face;
        const thumb=btn.querySelector('.thumb');
        btn.hidden=!groups[page].includes(id);
        if(btn.hidden){thumb.replaceChildren();return}
        btn.setAttribute('aria-pressed',id===current);
        thumb.innerHTML=face(id);
        if(id==='digital')thumb.querySelector('canvas').width=thumb.querySelector('canvas').height=480;
        update(thumb,now);
        btn.onclick=()=>select(id);
      });
      if(focus)(grid.querySelector('button:not([hidden])[aria-pressed=true]')||grid.querySelector('button:not([hidden])')).focus({preventScroll:true});
    }
    toggle.onclick=()=>{
      controls(false);
      library.hidden=false;touch.inert=true;
      showGroup(groups.findIndex(items=>items.includes(current)),true);
    };
    library.querySelectorAll('[data-group-step]').forEach(btn=>btn.onclick=()=>showGroup(page+Number(btn.dataset.groupStep)));
    library.onkeydown=e=>{
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
        e.preventDefault();showGroup(page+(e.key==='ArrowRight'?1:-1),true);
      }
      if(e.key==='Escape'){e.stopPropagation();closeLibrary()}
    };
    // Delay capture until a horizontal swipe is clear, leaving taps to the buttons.
    let origin;
    grid.onpointerdown=e=>{if(e.isPrimary)origin=[e.clientX,e.clientY]};
    grid.onpointermove=e=>{
      if(!origin||!e.isPrimary||!e.buttons)return;
      const dx=e.clientX-origin[0],dy=e.clientY-origin[1];
      if(Math.abs(dx)>12&&Math.abs(dx)>Math.abs(dy)*1.4&&!grid.hasPointerCapture(e.pointerId))grid.setPointerCapture(e.pointerId);
    };
    grid.onpointerup=e=>{
      if(!origin||!e.isPrimary)return;
      const dx=e.clientX-origin[0],dy=e.clientY-origin[1];
      origin=null;
      if(Math.abs(dx)>grid.getBoundingClientRect().width*.14&&Math.abs(dx)>Math.abs(dy)*1.4)showGroup(page+(dx<0?1:-1));
    };
    grid.onpointercancel=()=>{origin=null};
    library.querySelector('[data-close-library]').onclick=closeLibrary;
    setPalette=i=>{
      if(!paletteIDs[i])return;
      palette=i;select('noel');
    };
    knit.onclick=()=>{setPalette((palette+1)%paletteIDs.length);controls(true)};
    cycle.onclick=()=>{h12=!h12;select(current)};
    let start,drag=false;
    touch.onpointerdown=e=>{
      if(!e.isPrimary)return;
      touch.setPointerCapture(e.pointerId);start=[e.clientX,e.clientY];drag=false;
    };
    touch.onpointercancel=()=>{start=null;drag=false};
    touch.onpointerup=e=>{
      if(!start||!e.isPrimary)return;
      const dx=e.clientX-start[0],dy=Math.abs(e.clientY-start[1]);
      start=null;drag=Math.max(Math.abs(dx),dy)>12;
      if(Math.abs(dx)>touch.getBoundingClientRect().width*.14&&Math.abs(dx)>dy*1.4)change(dx<0?1:-1);
    };
    touch.onclick=e=>{if(!drag||!e.detail)controls(tools.hidden);drag=false};
    touch.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();change(e.key==='ArrowLeft'?-1:1)}};
  }
  return {face,markup,mount,update,choose:id=>select?.(id),designs,names,get current(){return current},get palette(){return palette},color:i=>setPalette?.(i)};
})();

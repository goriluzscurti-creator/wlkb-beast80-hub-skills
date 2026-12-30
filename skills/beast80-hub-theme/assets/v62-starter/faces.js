// Geometry is expressed in a 480-unit square. Centerline drawings are shared
// between the condensed perimeter numerals and the heavier digital display.
const BeastFaces=(()=>{
  const paths=[
    'M50 0C17 0 0 17 0 50C0 83 17 100 50 100C83 100 100 83 100 50C100 17 83 0 50 0Z',
    'M0 35L50 0L50 100',
    'M2 24C8 -7 94 -10 97 21C101 53 3 55 0 100L100 100',
    'M4 17C20 -10 96 -5 96 22C96 40 72 49 42 49C78 49 100 58 100 75C100 103 20 110 0 81',
    'M80 100L80 0L65 0L0 68L100 68',
    'M96 0L11 0L6 45C45 33 100 37 100 69C100 105 22 111 0 82',
    'M88 10C53 -13 0 3 0 57C0 86 16 100 51 100C81 100 100 89 100 69C100 34 34 30 1 56',
    'M0 0L100 0C53 33 35 68 33 100',
    'M50 47C78 47 94 37 94 24C94 -8 6 -8 6 24C6 37 22 47 50 47C18 47 0 58 0 74C0 109 100 109 100 74C100 58 82 47 50 47Z',
    'M12 90C47 113 100 97 100 43C100 14 84 0 49 0C19 0 0 11 0 31C0 66 66 70 99 44'
  ];
  function digit(n,x,y,w,h,weight,options='',map=null){
    // Transform coordinates directly, so horizontal and vertical strokes retain equal thickness.
    const d=paths[n].replace(/(-?\d+) (-?\d+)/g,(_,a,b)=>{
      const px=x+w*a/100,py=y+h*b/100;
      return (map?map(px,py):[px,py]).map(v=>v.toFixed(2)).join(' ');
    });
    return `<path d="${d}" fill="none" stroke-width="${weight}" stroke-linecap="round" stroke-linejoin="round" ${options}/>`;
  }
  const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const svg=body=>`<svg class="face-svg" viewBox="0 0 480 480" aria-hidden="true">${body}</svg>`;
  const hands=()=>'<div class="hand hour-arm"></div><div class="hand min-arm"></div><div class="hand sec-arm"></div><i class="pivot"></i>';
  const date=()=>'<div class="face-date"><span data-day></span><span data-date></span></div>';
  function perimeter(){
    // Fit to a softly squared perimeter. The corner numerals fan out
    // toward the edges and leave room for the hands in the middle.
    const coords=[
      [240,65,111,80],[393,65,105,80],[402,156,96,56],
      [419,240,71,59],[403,323,93,55],[366,415,103,80],
      [240,419,80,72],[114,415,103,80],[77,323,93,55],
      [61,240,71,59],[79,156,108,56],[83,65,113,80]
    ];
    return svg(coords.map(([x,y,w,h],i)=>{
      const n=i||12,weight=15;
      const warp=(a,b)=>{
        const side=x<240?-1:1;
        if([1,11,7,5].includes(n)){
          const t=y<240?(b-25)/80:(455-b)/80;
          return [a-side*t*((y<240?16:24)+side*(a-x)*.27),b];
        }
        if([2,4,8,10].includes(n)){
          const t=side*(a-x)/w+.5;
          return [a,b+(y<240?1:-1)*(1-t)*5];
        }
        return [a,b];
      };
      const draw=(v,start,width)=>digit(v,start,y-h/2,width,h,weight,'',warp);
      let glyph;
      if(n===12 || n===10){
        glyph=draw(1,x-w/2,w*.46)+draw(n%10,x-w*.02,w*.52);
      }else if(n===11){
        glyph=draw(1,x-w/2,w*.72)+draw(1,x+w*.12,w*.72);
      }else if(n===1)glyph=draw(1,x-w*.12,w*.88);
      else glyph=draw(n,x-w/2,w);
      return `<g data-index="${i}">${glyph}</g>`
    }).join(''))+date()+hands();
  }
  // A bespoke wide pair of numerals. The '1' has an intentionally narrow
  // width, shared proportionally with its neighbour to maintain optical centering.
  function row(str,y,h,weight,width,offset,style){
    const gap=weight+13,room=width-gap-weight;
    const ratio=str[0]===str[1] ? .5 : str[0]==='1' ? .31 : str[1]==='1' ? .69 : .5;
    const x=offset+weight/2;
    return [...str].map((n,i)=>{
      const w=i?room*(1-ratio):room*ratio;
      const inset=n==='1'?Math.max(0,(w-h*.61)/2):0;
      return digit(n,x+(i?room*ratio+gap:0)+inset,y,n==='1'?2*(w-2*inset):w,h,weight,style);
    }).join('')
  }
  const stack=()=>'<div class="stack-type"></div><small data-period></small>';
  function pair(art,h,m,period){
    const el=art.querySelector('.stack-type');
    el.innerHTML=svg(`<defs>
      <linearGradient id="stack-h" gradientUnits="userSpaceOnUse" x2="135" y2="227"><stop stop-color="var(--top)"/><stop offset="1" stop-color="var(--mid)"/></linearGradient>
      <linearGradient id="stack-m" gradientUnits="userSpaceOnUse" x1="245" y1="250" x2="312" y2="455"><stop stop-color="var(--mid)"/><stop offset="1" stop-color="var(--end)"/></linearGradient></defs>
      <g stroke="url(#stack-h)">${row(h,51,151,51,430,25,'')}</g>
      <g stroke="url(#stack-m)">${row(m,278,151,51,430,25,'')}</g>`);
    art.querySelector('[data-period]').textContent=period;
  }
  const ticks=repeat(60,i=>`<i style="--a:${6*i}deg" class="${i%5?'':'big'}"></i>`);
  function prism(){
    return `<div class="lenses"><div></div><div></div><div></div></div>
       <div class="lens-indices">${ticks}</div>`+date()+hands();
  }
  function gauge(name,icon){
    return `<div class="face-gauge" data-meter="${name}">
      <svg viewBox="0 0 110 110" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
        <g stroke-width="9" transform="rotate(130 55 55)"><circle cx="55" cy="55" r="48" pathLength="360" stroke-dasharray="280 360" opacity=".2"/>
        <circle class="meter" cx="55" cy="55" r="48" pathLength="360"/></g>
        <g transform="translate(40 24) scale(1.25)" stroke-width="2">${icon}</g>
      </svg><span></span></div>`
  }
  function deck(){
    return `<div class="deck-ticks">${repeat(60,()=>'<i></i>')}</div>
      ${date()}<div class="deck-time"></div><small data-period></small>
      <div class="deck-info">
        ${gauge('volume','<path d="M3 9H7L12 5V19L7 15H3Z" fill="currentColor"/><path d="M16 9Q19 12 16 15M19 6Q25 12 19 18"/>')}
        ${gauge('brightness','<circle cx="12" cy="12" r="4.6"/><path d="M12 2V4M12 20V22M2 12H4M20 12H22M5 5L6.4 6.4M17.6 17.6L19 19M19 5L17.6 6.4M6.4 17.6L5 19"/>')}
        ${gauge('battery','<rect x="1" y="6" width="19" height="12" rx="2.8"/><path d="M23 11V13"/><rect x="4" y="9" width="10" height="6" fill="currentColor" stroke="none" rx=".8"/>')}
      </div>`;
  }
  function deckTime(art,h,m,period){
    art.querySelector('.deck-time').innerHTML=svg(`<g stroke="#f6f8fa">${row(h,149,115,30,191,24,'')}${row(m,149,115,30,191,265,'')}</g>
      <circle cx="240" cy="182" r="11" fill="var(--accent)"/><circle cx="240" cy="231" r="11" fill="var(--accent)"/>`);
    art.querySelector('[data-period]').textContent=period;
  }
  function metrics(art,sec){
    art.querySelectorAll('.deck-ticks i').forEach((el,i)=>el.classList.toggle('lit',i<=sec));
    for(const gauge of art.querySelectorAll('[data-meter]')){
      const k=gauge.dataset.meter;
      const value=k==='battery'?state.battery?.level:state[k];
      const label=value==null?'—':Math.round(value)+'%';
      if(gauge.dataset.value===label)continue;
      gauge.dataset.value=label;
      gauge.querySelector('span').textContent=label;
      gauge.querySelector('.meter').setAttribute('stroke-dasharray',value?value*2.8+' 360':'0 360');
      gauge.querySelector('.meter').style.visibility=value?'':'hidden';
    }
  }
  return {perimeter,stack,prism,deck,pair,deckTime,metrics};
})();

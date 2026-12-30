/* <!-- Lucian UX/UI Prompt #463 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#463 --> */
const VolumeDial = (() => {
  const N = 100, STEP = 270 / N, A0 = -135;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const angle = n => A0 + STEP * n;
  const bounded = n => Math.min(N, Math.max(0, Math.round(n)));
  function markup(n, pager) {
    const capRaw = window.BEAST_SKIN?.knobCapMarkup?.();
    const cap = typeof capRaw === 'string' ? capRaw.trim() : '';
    const indRaw = window.BEAST_SKIN?.knobIndicatorMarkup?.();
    const ind = typeof indRaw === 'string' ? indRaw.trim() : '';
    const indClass = ind ? 'u463-ind custom-ind' : 'u463-ind';
    return '<div class="ux u463">' +
      '<button class="full-exit" data-back aria-label="退出全屏">‹</button>' +
      '<div class="u463-dial" role="slider" tabindex="0" aria-label="电脑音量旋钮" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+n+'" aria-valuetext="'+n+'%">' +
      '<i class="u463-well"></i><div class="u463-kb" style="--u463-ang:'+angle(n)+'deg">' +
      '<i class="u463-kn"></i><i class="u463-lt"></i><i class="u463-cap">'+cap+'</i><i class="'+indClass+'">'+ind+'</i></div></div>' +
      (pager || '')+'</div>';
  }

  function attach(root, change) {
    const dial = root.querySelector('.u463-dial'), kb = root.querySelector('.u463-kb');
    let value = Number(dial.getAttribute('aria-valuenow')), ang = angle(value);
    let deferred = null;
    let vel = 0, target = ang, raf = 0, drag = null, lastFrame;
    function detent(raw) {
      const n = Math.round((raw - A0) / STEP), c = A0 + n * STEP, off = (raw - c) / (STEP / 2);
      const m = Math.sign(off) * Math.pow(Math.abs(off), 2.4);
      return { n: n, a: c + m * STEP / 2 };
    }

    function setValue(v, send) {
      const n = bounded(v);
      if (value === n) return;
      value = n;
      dial.setAttribute('aria-valuenow',n);
      dial.setAttribute('aria-valuetext',n+'%');
      if (send) { deferred = null; change(n); }
    }
    function paint() { kb.style.setProperty('--u463-ang',Math.max(A0-7.2,Math.min(-A0+7.2,ang)).toFixed(2)+'deg'); }
    function frame(now) {
      raf = 0;
      if (!root.isConnected) return;
      const k = drag ? 1100 : 340, c = drag ? 60 : 19;
      let dt = Math.min(0.05, (now-lastFrame)/1000);
      lastFrame = now;
      while (dt > 0) {
        const h = Math.min(1/240, dt);
        vel += (k*(target-ang)-c*vel)*h;
        ang += vel*h;
        dt -= h;
      }
      if (motion.matches || (Math.abs(target-ang)<.02 && Math.abs(vel)<.05)) {
        ang = target; vel = 0;
      } else raf = requestAnimationFrame(frame);
      paint();
    }
    function go(t) {
      target = t;
      if (motion.matches) { ang = t; vel = 0; paint(); return; }
      if (!raf) { lastFrame = performance.now(); raf = requestAnimationFrame(frame); }
    }
    function turn(n,send) {
      if (drag && !send) { deferred = n; return; }
      if (drag || !Number.isFinite(n) || bounded(n) === value) return;
      setValue(n,send);
      go(angle(value));
    }
    function angleAt(e) {
      const r = dial.getBoundingClientRect();
      const x = e.clientX-r.left-r.width/2, y = e.clientY-r.top-r.height/2;
      // Passing through the centre should not jump half a turn.
      return Math.hypot(x,y) < r.width*.09 ? null : Math.atan2(x,-y)*180/Math.PI;
    }
    dial.onpointerdown = e => {
      if (e.button !== 0 || drag) return;
      dial.setPointerCapture(e.pointerId);
      drag = {id:e.pointerId,last:angleAt(e),raw:angle(value)};
    };
    dial.onpointermove = e => {
      if (drag?.id !== e.pointerId) return;
      const a = angleAt(e), prev = drag.last;
      drag.last = a;
      if (a === null || prev === null) return;
      const delta = (a-prev+540)%360-180;
      if (Math.abs(delta)>100) return;
      drag.raw = Math.max(A0-24,Math.min(-A0+24,drag.raw+delta));
      const raw = Math.max(A0,Math.min(-A0,drag.raw));
      const dt = detent(raw);
      setValue(dt.n,true);
      go(dt.a+(drag.raw-raw)*.3);
    };
    dial.onpointerup = dial.onpointercancel = dial.onlostpointercapture = e => {
      if (drag?.id !== e.pointerId) return;
      drag = null;
      if (deferred !== null) setValue(deferred,false);
      deferred = null;
      go(angle(value));
    };
    dial.onkeydown = e => {
      const keys = {ArrowUp:1,ArrowRight:1,ArrowDown:-1,ArrowLeft:-1,PageUp:10,PageDown:-10,Home:-N,End:N};
      if (!Object.hasOwn(keys,e.key)) return;
      e.preventDefault();
      turn(value+keys[e.key],true);
    };
    dial.addEventListener('wheel',e=>{
      if (!e.deltaY || e.ctrlKey) return;
      e.preventDefault();
      turn(value-Math.sign(e.deltaY),true);
    },{passive:false});
    return {sync:n=>turn(n,false), destroy:()=>cancelAnimationFrame(raf)};
  }
  let active;
  function mount(root,change) {
    active?.destroy();
    active = root && attach(root,change);
  }
  return {markup,attach,mount,sync:n=>active?.sync(n)};
})();

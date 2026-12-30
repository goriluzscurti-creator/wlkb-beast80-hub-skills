// Split-flap face. Each plate has a 1000-unit square drawing area.
// Filled, condensed figures keep the strokes consistent without a font file.
const FlipFace = (() => {
  const digits = [
    'M1 184Q1 0 180 0T359 184V516Q359 700 180 700T1 516ZM119 161V539Q119 603 180 603T241 539V161Q241 97 180 97T119 161Z',
    'M0 121Q100 94 145 10H224V694H104V186Q59 205 0 216Z',
    'M10 240V189Q10 0 183 0Q356 0 356 172V225C356 321 329 359 246 431C164 501 143 528 133 593H360V694H0V657C0 499 49 450 154 356C216 301 237 276 237 215V157Q237 94 182 94Q123 94 123 160V240Z',
    'M4 213V173Q4 0 179 0Q351 0 351 167V213Q351 308 274 337Q359 362 359 471V526Q359 700 178 700Q1 700 1 531V465H117V544Q117 606 178 606Q240 606 240 537V467Q240 386 168 386H123V291H170Q235 291 235 217V160Q235 94 179 94Q118 94 118 159V213Z',
    'M0 423L167 6H309V428H360V525H309V694H199V525H0ZM94 428H199V161Z',
    'M21 6H337V106H127L120 261Q152 219 217 219Q356 219 356 379V524Q356 700 178 700Q5 700 5 532V470H118V540Q118 605 178 605Q239 605 239 537V378Q239 313 182 313Q126 313 119 368H7Z',
    'M356 207H241V159Q241 94 181 94Q120 94 120 167V294Q156 242 221 242Q358 242 358 404V516Q358 700 180 700Q2 700 2 517V185Q2 0 182 0Q356 0 356 169ZM120 409V539Q120 605 180 605Q240 605 240 539V409Q240 339 180 339Q120 339 120 409Z',
    'M1 6H359V94Q186 356 183 694H61Q67 358 232 109H1Z',
    'M8 175Q8 0 180 0T352 175V211Q352 303 280 336Q359 368 359 474V519Q359 700 180 700T1 519V474Q1 368 80 336Q8 303 8 211ZM123 160V219Q123 290 180 290T237 219V160Q237 93 180 93T123 160ZM119 457V539Q119 607 180 607T241 539V457Q241 383 180 383T119 457Z',
    'M4 493H119V541Q119 606 179 606Q240 606 240 533V406Q204 458 139 458Q2 458 2 296V184Q2 0 180 0Q358 0 358 183V515Q358 700 178 700Q4 700 4 531ZM240 291V161Q240 95 180 95Q120 95 120 161V291Q120 361 180 361Q240 361 240 291Z'
  ];
  const suffix = {
    AM: 'M0 78L13 0H37L49 78H33L31 62H18L16 78ZM20 49H29L25 13Z',
    PM: 'M4 78V0H28Q48 0 48 20V32Q48 50 29 50H20V78ZM20 37H26Q32 37 32 31V19Q32 13 26 13H20Z'
  };
  const M = 'M55 78V0H78L88 53L98 0H120V78H105V23L94 78H81L70 23V78Z';
  function drawing(pair, period) {
    const [a,b] = pair;
    const w = digit => digit === '1' ? 224 : 360;
    const gap = 70 + (a === '1' ? 84 : 0) + (b === '1' ? 42 : 0);
    const x = (1000 - w(a) - gap - w(b)) / 2;
    const label = period ? '<path transform="translate(63 86)" d="'+suffix[period]+M+'"/>' : '';
    return '<svg viewBox="0 0 1000 1000" fill="currentColor" fill-rule="evenodd" aria-hidden="true">' +
      label + '<path transform="translate('+x+' 160)" d="'+digits[a]+'"/>' +
      '<path transform="translate('+(x+w(a)+gap)+' 160)" d="'+digits[b]+'"/></svg>';
  }

  function sheet(side, content) {
    const el = document.createElement('div');
    el.className = 'flip-sheet flip-' + side;
    el.innerHTML = content;
    return el;
  }

  function setPlate(card, pair, period) {
    if (card.dataset.value === pair && card.dataset.period === period) return;
    const previous = card.dataset.value;
    const previousPeriod = card.dataset.period;
    card.dataset.value = pair;
    card.dataset.period = period;
    const next = drawing(pair, period);
    const top = sheet('top', next), bottom = sheet('bottom', next);
    // Rebuild from the last committed value even if a previous turn is in flight.
    for (const motion of card.getAnimations?.({subtree:true}) || []) motion.cancel();
    if (!previous || previous === pair || !card.animate ||
        !card.closest('#live, [data-motion]') || card.closest('.clock-library') ||
        matchMedia('(prefers-reduced-motion: reduce)').matches) {
      card.replaceChildren(top, bottom);
      return;
    }

    // Old upper leaf folds down. The reverse reveals the new lower leaf.
    const old = drawing(previous, previousPeriod);
    const outgoing = sheet('top',old), lower = sheet('bottom',old);
    card.replaceChildren(top, lower, outgoing, bottom);
    const fold = outgoing.animate([
      {transform:'rotateX(0deg)',filter:'brightness(1)'},
      {transform:'rotateX(-90deg)',filter:'brightness(.5)'}
    ],{duration:225,easing:'cubic-bezier(.42,0,1,1)',fill:'forwards'});
    const land = bottom.animate([
      {transform:'rotateX(90deg)',filter:'brightness(.56)'},
      {transform:'rotateX(0deg)',filter:'brightness(1)'}
    ],{delay:225,duration:275,easing:'cubic-bezier(0,0,.24,1)',fill:'both'});
    land.onfinish = () => {
      outgoing.remove();
      lower.remove();
      fold.cancel();
      land.cancel();
    };
  }
  function markup() {
    return '<div class="flip-card" data-flip-hour></div><div class="flip-card" data-flip-minute></div>';
  }
  function update(art,hh,mm,period='') {
    setPlate(art.querySelector('[data-flip-hour]'), hh, period);
    setPlate(art.querySelector('[data-flip-minute]'), mm, '');
  }
  return {markup,update};
})();

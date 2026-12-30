/* Frozen V6.2 volume rocker controls (changes volume in 2-point increments). */
function volumeKeys() {
  function svg(path) {
    return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path + '"/></svg>';
  }
  function key(direction, label) {
    const customSpeaker = window.BEAST_SKIN && typeof window.BEAST_SKIN.icon === 'function'
      ? window.BEAST_SKIN.icon('volume')
      : '';
    const speaker = (typeof customSpeaker === 'string' && customSpeaker.trim())
      ? customSpeaker
      : svg('M3 9h4l6-5v16l-6-5H3Zm14-2c4 3 4 7 0 10');
    const mark = svg('M4 12H20' + (direction > 0 ? 'M12 4V20' : ''));
    return '<button type="button" data-vol-step="' + direction + '" aria-label="' + label + '">' + speaker + mark + '</button>';
  }
  return '<div class="volume-keys" role="group" aria-label="电脑音量">' + key(-1, '降低音量') + key(1, '提高音量') + '</div>';
}

function bindVolumeKeys(root) {
  bindStepKeys(root, '[data-vol-step]', 'media', button => {
    const next = clamp(state.volume + Number(button.dataset.volStep) * 2, 0, 100);
    if (next !== state.volume) setVolume(next);
    toast(tr('电脑音量') + '  ' + state.volume + '%', 800);
    root.querySelector('.toast')?.classList.add('vol-status');
    return next > 0 && next < 100;
  });
}

function bindStepKeys(root, selector, page, adjust) {
  let held = null, repeat = 0, skipClick = null;
  function finish(event) {
    if (!held || (event?.pointerId != null && event.pointerId !== held.id)) return;
    clearTimeout(repeat);
    const button = held.button;
    button.classList.remove('pressed');
    if (held.didRepeat && event?.type === 'pointerup') skipClick = button;
    held = null;
  }
  function tick() {
    if (!held || !held.button.isConnected || document.hidden || state.page !== page) return finish();
    held.didRepeat = true;
    if (adjust(held.button)) repeat = setTimeout(tick, 100);
  }
  root.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    finish();
    skipClick = null;
    const button = event.target.closest(selector);
    if (!button) return;
    held = { id: event.pointerId, button, didRepeat: false };
    button.setPointerCapture(event.pointerId);
    button.classList.add('pressed');
    repeat = setTimeout(tick, 400);
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) root.addEventListener(type, finish);
  window.addEventListener('blur', finish);
  document.addEventListener('visibilitychange', finish);
  root.addEventListener('click', event => {
    const button = event.target.closest(selector);
    if (!button) return;
    if (button !== skipClick || event.detail === 0) adjust(button);
    skipClick = null;
  });
}

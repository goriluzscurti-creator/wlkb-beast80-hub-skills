/* Frozen V6.2 screen accent theme selector (defers to skin/tokens.css in auto mode). */
const SCREEN_THEMES = [
  ['auto', '跟随外观'],
  ['orange', '活力橙'],
  ['ice', '冰川蓝'],
  ['purple', '暮光紫'],
  ['custom', '自定义']
];

function initScreenTheme() {
  const saved = readJSON(themeStorageKey('theme'), {});
  state.screenTheme = SCREEN_THEMES.some(([id]) => id === saved?.id) ? saved.id : 'auto';
  state.themeHue = Number.isFinite(saved?.hue) ? clamp(saved.hue, 0, 359) : 38;
}

function screenAccent(id = state.screenTheme) {
  if (id === 'auto') {
    const cssAccent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
    return cssAccent || (state.finish === 'silver' ? '#38bdf8' : '#f59e0b');
  }
  return ({ orange: '#d97706', ice: '#0284c7', purple: '#9333ea' })[id] || `hsl(${state.themeHue} 72% 52%)`;
}

function applyScreenTheme() {
  document.querySelectorAll('.screen').forEach(el => {
    if (state.screenTheme === 'auto') {
      el.style.removeProperty('--accent');
    } else {
      el.style.setProperty('--accent', screenAccent());
    }
    el.dataset.screenTheme = state.screenTheme;
  });
}

function saveScreenTheme() {
  writeJSON(themeStorageKey('theme'), { id: state.screenTheme, hue: state.themeHue });
}

function screenThemePage() {
  return `${title('屏幕主题', true)}<p class="theme-description">屏幕配色与键盘外观独立选择</p><div class="screen-theme-grid">${SCREEN_THEMES.map(([id, label]) => `<button data-screen-theme="${id}" aria-pressed="${state.screenTheme === id}" style="--sample:${screenAccent(id)}"><i></i><span>${tr(label)}</span><b aria-hidden="true">${state.screenTheme === id ? '✓' : ''}</b></button>`).join('')}</div><div class="theme-custom ${state.screenTheme === 'custom' ? '' : 'theme-hidden'}"><label for="theme-hue">自定义强调色</label><input id="theme-hue" type="range" min="0" max="359" step="1" value="${state.themeHue}" aria-label="自定义强调色"><div class="theme-demo"><span>效果预览</span><i></i><b>✓</b></div></div>`;
}

function handleScreenThemeClick(button) {
  if (!SCREEN_THEMES.some(([id]) => id === button.dataset.screenTheme)) return;
  state.screenTheme = button.dataset.screenTheme;
  saveScreenTheme();
  render();
  renderGallery();
  live.querySelector(`[data-screen-theme="${state.screenTheme}"]`)?.focus({ preventScroll: true });
}

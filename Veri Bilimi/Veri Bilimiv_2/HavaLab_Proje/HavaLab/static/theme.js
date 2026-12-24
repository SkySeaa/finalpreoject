(function () {
  const root = document.documentElement;
  const toggle = document.getElementById('theme-toggle');
  if (!toggle) return;
  const symbol = toggle.querySelector('.theme-symbol');
  function update(theme) {
    root.dataset.theme = theme;
    toggle.setAttribute('aria-checked', String(theme === 'dark'));
    symbol.textContent = theme === 'dark' ? '☀' : '☾';
  }
  update(root.dataset.theme === 'dark' ? 'dark' : 'light');
  toggle.addEventListener('click', function () {
    const theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    update(theme);
    try { localStorage.setItem('havalab-theme', theme); } catch (_) {}
  });
})();

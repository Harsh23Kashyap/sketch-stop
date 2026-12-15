// Presentation preferences never change saved comparison evidence.
(() => {
  const toolbar = document.getElementById('ui-toolbar');
  const makeButton = (name, icon, action) => {
    const button = document.createElement('button'); button.type = 'button';
    button.title = name; button.setAttribute('aria-label', name);
    button.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">${icon}</svg>`;
    button.addEventListener('click', action); toolbar.append(button); return button;
  };
  const preview = mode => {
    document.body.dataset.preview = mode;
    document.body.style.maxWidth = mode === 'phone' ? '390px' : mode === 'tablet' ? '820px' : '';
    document.body.style.margin = mode === 'desktop' ? '' : '0 auto';
    toolbar.querySelectorAll('[data-preview]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.preview === mode)));
  };
  for (const [mode, icon] of [['phone', '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>'],
    ['tablet', '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M11 18h2"/>'],
    ['desktop', '<rect x="2" y="3" width="20" height="14" rx="1"/><path d="M8 21h8M12 17v4"/>']]) {
    const button = makeButton(`${mode[0].toUpperCase() + mode.slice(1)} preview`, icon, () => preview(mode));
    button.dataset.preview = mode; button.setAttribute('aria-pressed', String(mode === 'desktop'));
  }
  const themeButton = makeButton('Switch color theme', '<circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M1 12h2M21 12h2M4 4l2 2M18 18l2 2"/>', () => document.getElementById('theme').click());
  const theme = document.getElementById('theme');
  try { if (localStorage.getItem('sketch-stop/theme') === 'dark') theme.click(); } catch {}
  theme.addEventListener('click', () => {
    const dark = document.body.classList.contains('dark'); themeButton.setAttribute('aria-pressed', String(dark));
    try { localStorage.setItem('sketch-stop/theme', dark ? 'dark' : 'light'); } catch {}
  });
  themeButton.setAttribute('aria-pressed', String(document.body.classList.contains('dark')));
  const grip = document.createElement('span'); grip.className = 'toolbar-grip'; grip.title = 'Drag presentation toolbar';
  grip.innerHTML = '<svg width="14" height="20" viewBox="0 0 14 20" aria-hidden="true" fill="currentColor"><circle cx="4" cy="4" r="1.5"/><circle cx="10" cy="4" r="1.5"/><circle cx="4" cy="10" r="1.5"/><circle cx="10" cy="10" r="1.5"/><circle cx="4" cy="16" r="1.5"/><circle cx="10" cy="16" r="1.5"/></svg>';
  toolbar.append(grip);
  let drag;
  const place = corner => {
    toolbar.style.left = corner.includes('left') ? '16px' : 'auto'; toolbar.style.right = corner.includes('right') ? '16px' : 'auto';
    toolbar.style.top = corner.includes('top') ? '16px' : 'auto'; toolbar.style.bottom = corner.includes('bottom') ? '16px' : 'auto';
    toolbar.style.transform = 'none';
  };
  try { const saved = localStorage.getItem('sketch-stop/toolbar-corner'); if (['top-left','top-right','bottom-left','bottom-right'].includes(saved)) place(saved); } catch {}
  grip.addEventListener('pointerdown', event => {
    const box = toolbar.getBoundingClientRect(); drag = { x: event.clientX - box.left, y: event.clientY - box.top };
    grip.setPointerCapture(event.pointerId); event.preventDefault();
  });
  grip.addEventListener('pointermove', event => {
    if (!drag) return;
    toolbar.style.left = `${Math.max(0, Math.min(innerWidth - toolbar.offsetWidth, event.clientX - drag.x))}px`;
    toolbar.style.top = `${Math.max(0, Math.min(innerHeight - toolbar.offsetHeight, event.clientY - drag.y))}px`;
    toolbar.style.right = 'auto'; toolbar.style.bottom = 'auto';
  });
  const release = () => {
    if (!drag) return; drag = undefined; const box = toolbar.getBoundingClientRect();
    const corner = `${box.top + box.height / 2 < innerHeight / 2 ? 'top' : 'bottom'}-${box.left + box.width / 2 < innerWidth / 2 ? 'left' : 'right'}`;
    place(corner); try { localStorage.setItem('sketch-stop/toolbar-corner', corner); } catch {}
  };
  grip.addEventListener('pointerup', release); grip.addEventListener('pointercancel', release);
  document.addEventListener('keydown', event => {
    const modal = document.getElementById('ui-editor-modal');
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'e') { event.preventDefault(); openEditor(); return; }
    if (modal.style.display !== 'none' && getComputedStyle(modal).display !== 'none') {
      if (event.key === 'Escape') { event.preventDefault(); closeSourceEditor(); return; }
      if (event.key === 'Tab') {
        const controls = [...modal.querySelectorAll('button,textarea,input,select,[tabindex="0"]')].filter(el => !el.disabled);
        if (event.shiftKey && document.activeElement === controls[0]) { event.preventDefault(); controls.at(-1)?.focus(); }
        else if (!event.shiftKey && document.activeElement === controls.at(-1)) { event.preventDefault(); controls[0]?.focus(); }
      }
    }
  });
})();

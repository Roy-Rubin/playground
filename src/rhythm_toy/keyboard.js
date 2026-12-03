(() => {
  // Install only once, even if the page reconnects or rebuilds its head.
  if (window.rhythmToyKeyboardInstalled) return;
  window.rhythmToyKeyboardInstalled = true;

  document.addEventListener('keydown', (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.isComposing) return;
    const target = event.target;
    if (target?.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"]), [role="textbox"], [role="combobox"], [role="slider"], [role="spinbutton"]')) return;

    let action;
    if (event.code === 'Space' || event.key === ' ') {
      // A focused button already handles Space natively. Let its click run once.
      if (target?.closest('button, a[href], [role="button"]')) return;
      event.preventDefault();
      if (event.repeat) return;
      window.rhythmToy?.unlock?.();
      action = 'toggle';
    } else if (event.key === 'ArrowUp' || event.key === 'ArrowRight') {
      action = 'faster';
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowLeft') {
      action = 'slower';
    } else {
      return;
    }
    event.preventDefault();
    emitEvent('rhythm-shortcut', {action});
  });
})();

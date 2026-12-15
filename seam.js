function mountSeam(host, beforeURL, afterURL, lastFrame) {
  const controller = new AbortController();
  const listen = (node, type, fn) =>
    node.addEventListener(type, fn, { signal: controller.signal });

  function add(parent, tag, style) {
    const node = document.createElement(tag);
    node.style.cssText = style;
    parent.appendChild(node);
    return node;
  }

  const fill = 'position:absolute;inset:0;width:100%;height:100%;margin:0;';
  const stage = add(host, 'div', fill + 'overflow:hidden;isolation:isolate;user-select:none;direction:ltr;');
  function frame(url, alt) {
    const img = add(stage, 'img', fill + 'display:block;pointer-events:none;');
    img.alt = alt;
    img.draggable = false;
    img.src = url;
    return img;
  }
  frame(beforeURL, 'End frame ' + lastFrame);
  const start = frame(afterURL, 'Start frame 0');

  const line = add(stage, 'div',
    'position:absolute;top:0;bottom:0;width:2px;transform:translateX(-50%);' +
    'background:#ff8847;box-shadow:0 0 0 1px #1b0c0240;');
  const grip = add(line, 'div',
    'position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);' +
    'display:flex;align-items:center;justify-content:center;gap:7px;' +
    'width:32px;height:26px;border-radius:7px;background:#191918;' +
    'border:1px solid #ff8847;box-shadow:0 2px 8px #0006;');
  for (const angle of [-135, 45]) {
    add(grip, 'span', 'width:5px;height:5px;border:solid #ff995e;' +
      'border-width:1.5px 1.5px 0 0;transform:rotate(' + angle + 'deg);');
  }

  function label(side, title, number) {
    const offset = 'clamp(8px,2%,20px)';
    const badge = add(stage, 'div',
      'position:absolute;top:' + offset + ';' + side + ':' + offset + ';' +
      'display:flex;align-items:center;gap:8px;background:#10100fea;color:#ffac78;' +
      'border:1px solid #ffffff30;border-radius:5px;padding:5px 8px;' +
      'font:600 10px/1 Geist,sans-serif;letter-spacing:.09em;');
    badge.textContent = title;
    add(badge, 'span', 'color:white;font:500 12px/1 Mono,monospace;letter-spacing:0;')
      .textContent = String(number).padStart(4, '0');
  }
  label('left', 'END', lastFrame);
  label('right', 'START', 0);

  const slider = add(stage, 'input', fill +
    'opacity:0;cursor:ew-resize;touch-action:none;padding:0;border:0;');
  slider.type = 'range';
  slider.min = '0';
  slider.max = '100';
  slider.step = 'any';
  slider.defaultValue = '50';
  slider.setAttribute('aria-label', 'End frame visible on the left');

  function paint() {
    const x = slider.value + '%';
    start.style.clipPath = 'inset(0 0 0 ' + x + ')';
    line.style.left = x;
    slider.setAttribute('aria-valuetext', Math.round(slider.valueAsNumber) + '% end frame');
  }
  listen(slider, 'input', paint);
  listen(slider, 'focus', () => {
    if (slider.matches(':focus-visible')) grip.style.outline = '3px solid white';
  });
  listen(slider, 'blur', () => { grip.style.outline = ''; });

  // Map the full image width, independent of the browser's native thumb size.
  function drag(event) {
    if (!slider.hasPointerCapture(event.pointerId)) return;
    const box = stage.getBoundingClientRect();
    slider.value = 100 * (event.clientX - box.left) / box.width;
    paint();
  }
  listen(slider, 'pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    slider.focus({ preventScroll: true });
    slider.setPointerCapture(event.pointerId);
    drag(event);
  });
  listen(slider, 'pointermove', drag);
  listen(slider, 'pointerup', drag);
  listen(host, 'dblclick', () => {
    slider.value = '50';
    paint();
  });
  paint();
  return () => {
    controller.abort();
    stage.remove();
  };
}

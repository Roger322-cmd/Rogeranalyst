(function () {
  'use strict';

  function createParticles(container) {
    // Lightweight SVG particle overlay (DOM only; no canvas).
    const svgNS = 'http://www.w3.org/2000/svg';
    const w = 1000;
    const h = 600;

    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
    svg.setAttribute('preserveAspectRatio', 'none');
    svg.style.width = '100%';
    svg.style.height = '100%';

    const rand = (a, b) => a + Math.random() * (b - a);

    for (let i = 0; i < 42; i++) {
      const c = document.createElementNS(svgNS, 'circle');
      const r = rand(0.6, 2.1);
      const x = rand(0, w);
      const y = rand(0, h);
      const opacity = rand(0.08, 0.22);

      c.setAttribute('cx', x.toFixed(2));
      c.setAttribute('cy', y.toFixed(2));
      c.setAttribute('r', r.toFixed(2));
      c.setAttribute('fill', i % 3 === 0 ? '#39f5ff' : (i % 3 === 1 ? '#4da3ff' : '#7b5cff'));
      c.setAttribute('opacity', opacity.toFixed(2));

      // Subtle floating animation with SMIL fallback-less approach:
      // Use CSS keyframes via inline style with unique delay.
      const dx = rand(-90, 90);
      const dy = rand(-70, 70);
      const dur = rand(4.6, 8.2);
      const delay = rand(0, 2.5);

      c.style.transformOrigin = x + 'px ' + y + 'px';
      c.style.animation = `raParticleFloat_${i} ${dur}s ease-in-out ${delay}s infinite`;

      // Inject keyframes once per particle
      const style = document.getElementById('ra-loader-particle-styles');
      let sheet = style;
      if (!sheet) {
        sheet = document.createElement('style');
        sheet.id = 'ra-loader-particle-styles';
        document.head.appendChild(sheet);
      }
      const rule = `@keyframes raParticleFloat_${i} { 0%,100% { transform: translate(0px,0px); } 50% { transform: translate(${dx.toFixed(2)}px, ${dy.toFixed(2)}px); } }`;
      sheet.appendChild(document.createTextNode(rule));

      svg.appendChild(c);
    }

    container.appendChild(svg);
  }

  function setStepDots(dots, activeIndex) {
    dots.forEach((d, idx) => {
      if (idx === activeIndex) d.classList.add('is-active');
      else d.classList.remove('is-active');
    });
  }

  function activateStage(stageEls, stageIndex) {
    stageEls.forEach((el, idx) => {
      el.classList.toggle('is-active', idx === stageIndex);
    });
  }

  // Profiling cell lighting (DOM-based, cheap)
  function enableProfilingCellLighting(root) {
    const cells = Array.from(root.querySelectorAll('[data-profile-cell]'));
    if (!cells.length) return;

    let t = 0;
    const litEvery = 120; // ms

    function tick() {
      // Turn off all
      for (let i = 0; i < cells.length; i++) cells[i].classList.remove('is-lit');

      // Light a window around a moving index
      const center = Math.floor((t / litEvery) % cells.length);
      const radius = 6;
      for (let k = -radius; k <= radius; k++) {
        const idx = (center + k + cells.length) % cells.length;
        cells[idx].classList.add('is-lit');
      }

      t++;
      requestAnimationFrame(() => {
        // convert raf ticks into throttled time
        // Using performance.now delta avoids drift.
      });
    }

    const start = performance.now();
    function loop(now) {
      const elapsed = now - start;
      t = Math.floor(elapsed / litEvery);
      // apply lighting
      for (let i = 0; i < cells.length; i++) cells[i].classList.remove('is-lit');
      const center = (t % cells.length) | 0;
      const radius = 6;
      for (let k = -radius; k <= radius; k++) {
        const idx = (center + k + cells.length) % cells.length;
        cells[idx].classList.add('is-lit');
      }
      root.__raProfileTimer = requestAnimationFrame(loop);
    }

    root.__raProfileTimer = requestAnimationFrame(loop);

    return function cleanup() {
      if (root.__raProfileTimer) cancelAnimationFrame(root.__raProfileTimer);
      root.__raProfileTimer = null;
      for (let i = 0; i < cells.length; i++) cells[i].classList.remove('is-lit');
    };
  }

  function startLoader(loaderEl) {
    if (!loaderEl) return;

    const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const stageEls = Array.from(loaderEl.querySelectorAll('.ra-stage'));
    const stageLabels = (loaderEl.dataset.stageLabels || '[]').replace(/^\[|\]$/g, '').split(',').map(s => s.trim()).filter(Boolean);

    const dotsWrap = loaderEl.querySelector('.ra-loader-steps');
    const dots = Array.from(loaderEl.querySelectorAll('.ra-step-dot'));

    const stageTextEl = loaderEl.querySelector('[data-stage-text]');

    const particlesWrap = loaderEl.querySelector('.ra-loader-particles');
    if (particlesWrap && !particlesWrap.dataset.inited) {
      particlesWrap.dataset.inited = '1';
      createParticles(particlesWrap);
    }

    let cleanupProfile = null;
    const profilingStage = loaderEl.querySelector('[data-stage="profiling"]');
    if (profilingStage) {
      // Start lighting only when profiling stage becomes active (handled by stage change below)
    }

    // Stage timing
    const stageDur = reduceMotion ? 420 : 1050; // ms per stage
    const fadeTrans = 520; // align to CSS transitions

    const stages = [
      { idx: 0, name: stageLabels[0] || 'Data Cleaning' },
      { idx: 1, name: stageLabels[1] || 'Data Loading' },
      { idx: 2, name: stageLabels[2] || 'Data Profiling' },
      { idx: 3, name: stageLabels[3] || 'Calculations' },
      { idx: 4, name: stageLabels[4] || 'Charts' },
    ];

    let current = 0;

    function goToStage(i) {
      current = i;
      setStepDots(dots, i);
      activateStage(stageEls, i);
      if (stageTextEl) stageTextEl.textContent = stages[i] ? stages[i].name : '';

      // Profile lighting only during stage 3
      if (profilingStage) {
        if (i === 2) {
          if (!cleanupProfile) cleanupProfile = enableProfilingCellLighting(profilingStage);
        } else {
          if (cleanupProfile) {
            cleanupProfile();
            cleanupProfile = null;
          }
        }
      }
    }

    // Activate immediately
    goToStage(0);

    let timer = null;
    let loopIndex = 1;
    function scheduleNext() {
      if (timer) clearTimeout(timer);
      if (loopIndex >= stages.length) {
        // Final stage hold a bit to feel complete
        timer = setTimeout(() => {
          // keep visible; page will transition away
        }, 450);
        return;
      }

      timer = setTimeout(() => {
        goToStage(loopIndex);
        loopIndex++;
        scheduleNext();
      }, stageDur - Math.min(220, fadeTrans / 3));
    }

    scheduleNext();

    loaderEl.__raStop = function stop() {
      if (timer) clearTimeout(timer);
      if (cleanupProfile) cleanupProfile();
      cleanupProfile = null;
    };
  }

  function bindUploadLoader() {
    const form = document.getElementById('ra-upload-form');
    const overlay = document.getElementById('ra-data-loader');
    if (!form || !overlay) return;

    form.addEventListener('submit', (e) => {
      const btn = form.querySelector('button[type="submit"], input[type="submit"]');
      if (btn) {
        btn.disabled = true;
        btn.classList.add('disabled');
      }

      overlay.classList.add('is-active');
      startLoader(overlay);

      // Keep overlay visible slightly longer than the staged sequence,
      // but not so long that it feels disconnected from the page load speed.
      overlay.dataset.holdUntil = String(Date.now() + 6500);




      // If browser is super fast, still ensures the overlay is visible before navigation.
      // Let the form submit proceed naturally.
    });
  }

  document.addEventListener('DOMContentLoaded', bindUploadLoader);
})();


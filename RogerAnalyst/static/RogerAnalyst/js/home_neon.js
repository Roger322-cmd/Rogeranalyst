(function () {
  'use strict';

  const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduceMotion) return;

  const canvas = document.querySelector('.ra-home-neon-canvas');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  const getParent = () => canvas.parentElement;

  function resize() {
    const parent = getParent();
    const w = parent ? parent.clientWidth : window.innerWidth;
    const h = Math.min(520, Math.max(260, parent ? parent.clientHeight : 420));
    canvas.width = Math.floor(w * devicePixelRatio);
    canvas.height = Math.floor(h * devicePixelRatio);
    canvas.style.width = w + 'px';
    canvas.style.height = h + 'px';
    ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
  }

  function rand(a, b) { return a + Math.random() * (b - a); }

  const particles = Array.from({ length: 70 }).map(() => ({
    x: rand(0, 1),
    y: rand(0, 1),
    r: rand(0.5, 1.6),
    s: rand(0.08, 0.28),
    hue: [200, 270, 330, 55][Math.floor(Math.random() * 4)],
    a: rand(0.12, 0.26)
  }));

  let t0 = performance.now();

  function drawGrid(w, h, t) {
    ctx.clearRect(0, 0, w, h);

    // Base glow wash
    const g = ctx.createRadialGradient(w * 0.5, h * 0.25, 20, w * 0.5, h * 0.25, Math.max(w, h));
    g.addColorStop(0, 'rgba(57,245,255,0.18)');
    g.addColorStop(0.45, 'rgba(123,92,255,0.10)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    // Subtle grid lines
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 1;
    const stepX = Math.max(42, Math.floor(w / 16));
    const stepY = Math.max(34, Math.floor(h / 10));

    for (let x = 0; x <= w; x += stepX) {
      const pulse = 0.55 + 0.45 * Math.sin(t * 0.001 + x * 0.01);
      ctx.strokeStyle = `rgba(77,163,255,${0.06 * pulse})`;
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }

    for (let y = 0; y <= h; y += stepY) {
      const pulse = 0.55 + 0.45 * Math.cos(t * 0.0012 + y * 0.01);
      ctx.strokeStyle = `rgba(57,245,255,${0.05 * pulse})`;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    ctx.globalAlpha = 1;
  }

  function drawCharts(w, h, t) {
    const cx = w * 0.5;
    const cy = h * 0.55;

    // Shared neon trace
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';

    // Vertical bar chart (left)
    const bars = 14;
    const barAreaW = w * 0.32;
    const barAreaX = cx - barAreaW * 0.95;
    const baseY = cy + h * 0.09;

    for (let i = 0; i < bars; i++) {
      const p = i / (bars - 1);
      const amp = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * 0.002 + i * 0.8));
      const barH = (h * 0.25) * amp;
      const x = barAreaX + p * (barAreaW * 0.9);
      const y = baseY - barH;
      const glow = 0.45 + 0.55 * amp;

      ctx.fillStyle = `rgba(77,163,255,${0.12 + 0.22 * glow})`;
      ctx.fillRect(x, y, Math.max(6, barAreaW / bars * 0.45), barH);
      ctx.strokeStyle = `rgba(57,245,255,${0.25 + 0.45 * glow})`;
      ctx.lineWidth = 1;
      ctx.strokeRect(x, y, Math.max(6, barAreaW / bars * 0.45), barH);
    }

    // Line chart (top center)
    const lineX0 = cx - w * 0.2;
    const lineY0 = cy - h * 0.22;
    const lineW = w * 0.4;
    const points = 18;

    ctx.beginPath();
    for (let i = 0; i < points; i++) {
      const p = i / (points - 1);
      const x = lineX0 + p * lineW;
      const y = lineY0 + (h * 0.12) * (0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * 0.0025 + i * 0.55)));
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }

    ctx.strokeStyle = 'rgba(155,92,255,0.35)';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Points pulses
    for (let i = 0; i < points; i++) {
      const p = i / (points - 1);
      const x = lineX0 + p * lineW;
      const y = lineY0 + (h * 0.12) * (0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * 0.0025 + i * 0.55)));
      const pulse = 0.5 + 0.5 * Math.sin(t * 0.003 + i * 0.7);
      const r = 2.5 + 4.5 * pulse;
      const col = pulse > 0.66 ? 'rgba(255,90,150' : (pulse > 0.33 ? 'rgba(57,245,255' : 'rgba(77,163,255');
      ctx.fillStyle = `${col},${0.35 + 0.35 * pulse})`;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();

      // Ripple light
      ctx.strokeStyle = `rgba(57,245,255,${0.12 + 0.18 * pulse})`;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(x, y, r + 6 + 10 * pulse, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Ring chart (right)
    const ringX = cx + w * 0.28;
    const ringY = cy - h * 0.02;
    const ringR = Math.min(140, h * 0.34);

    const ringBars = 24;
    const rot = t * 0.0005;
    for (let i = 0; i < ringBars; i++) {
      const a = (i / ringBars) * Math.PI * 2 + rot;
      const pulse = 0.5 + 0.5 * Math.sin(t * 0.003 + i * 0.55);
      const barLen = ringR * (0.25 + 0.65 * pulse);
      const x1 = ringX + Math.cos(a) * (ringR - barLen * 0.2);
      const y1 = ringY + Math.sin(a) * (ringR - barLen * 0.2);
      const x2 = ringX + Math.cos(a) * (ringR - barLen);
      const y2 = ringY + Math.sin(a) * (ringR - barLen);

      ctx.strokeStyle = `rgba(57,245,255,${0.10 + 0.35 * pulse})`;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    }

    // Pie chart (under center)
    const pieX = cx + w * 0.18;
    const pieY = cy + h * 0.08;
    const pieR = Math.min(100, h * 0.22);

    const segs = 5;
    const base = t * 0.0009;
    for (let i = 0; i < segs; i++) {
      const start = base + (i / segs) * Math.PI * 2;
      const end = base + ((i + 1) / segs) * Math.PI * 2;
      const breathe = 0.90 + 0.15 * Math.sin(t * 0.003 + i);
      const rr = pieR * breathe;

      ctx.beginPath();
      ctx.moveTo(pieX, pieY);
      ctx.arc(pieX, pieY, rr, start, end);
      ctx.closePath();

      const alpha = 0.08 + 0.22 * (0.5 + 0.5 * Math.sin(t * 0.003 + i));
      const strokeAlpha = 0.18 + 0.4 * alpha;
      const color = i % 2 === 0 ? [123,92,255] : [57,245,255];
      ctx.fillStyle = `rgba(${color[0]},${color[1]},${color[2]},${alpha})`;
      ctx.fill();
      ctx.strokeStyle = `rgba(57,245,255,${strokeAlpha})`;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }

    ctx.restore();
  }

  function loop(now) {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    const t = now - t0;
    drawGrid(w, h, t);
    drawCharts(w, h, t);

    // Particles
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    for (const p of particles) {
      p.y += p.s / 50000;
      if (p.y > 1.1) { p.y = -0.1; }
      const x = p.x * w;
      const y = p.y * h;
      const flick = 0.7 + 0.3 * Math.sin(t * 0.003 + p.x * 10);
      ctx.fillStyle = `hsla(${p.hue}, 95%, 70%, ${p.a * flick})`;
      ctx.beginPath();
      ctx.arc(x, y, p.r * flick, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    requestAnimationFrame(loop);
  }

  resize();
  window.addEventListener('resize', resize);
  requestAnimationFrame(loop);
})();


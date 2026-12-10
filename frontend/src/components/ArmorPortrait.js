import React, { useEffect, useRef } from 'react';
import armorPortraitImg from '../assets/armor-portrait.png';
import ARMOR_PORTRAIT_PATHS from './armorPortraitPaths';
import './ArmorPortrait.css';

const DURATION_SECONDS = 8;
const GLOW_PERCENT = 30;
const IGNITION_POINT = { x: 158, y: 132 };

function ArmorPortrait() {
  const stageRef = useRef(null);
  const drawingRef = useRef(null);
  const portraitRef = useRef(null);

  useEffect(() => {
    const stage = stageRef.current;
    const drawing = drawingRef.current;
    const portrait = portraitRef.current;
    if (!stage || !drawing || !portrait) return;

    let cancelled = false;
    const timers = [];
    const frames = [];

    stage.style.setProperty('--glow', String(GLOW_PERCENT));
    stage.classList.remove('done');
    portrait.style.opacity = '';
    drawing.querySelectorAll('.tip-glow').forEach((n) => n.remove());

    const paths = Array.from(drawing.querySelectorAll('.trace'));
    const totalMs = DURATION_SECONDS * 1000;
    const usableMs = totalMs * 0.94;
    const power = GLOW_PERCENT / 100;

    // Build one continuous fire route: each stroke begins at the endpoint
    // nearest to the previous stroke's endpoint.
    const entries = paths.map((p, index) => {
      p.classList.remove('active');
      p.style.transition = 'none';
      p.style.opacity = '0';
      const len = p.getTotalLength();
      p.style.strokeDasharray = String(len);
      p.style.strokeDashoffset = String(len);
      const a = p.getPointAtLength(0);
      const b = p.getPointAtLength(len);
      return { p, len, index, a, b, originalD: p.getAttribute('d') };
    });

    let current = { x: IGNITION_POINT.x, y: IGNITION_POINT.y };
    const ordered = [];

    // Draw the face/head region first, beginning nearest the facial ignition
    // point. Only after the face is traced does the fire spread to the body.
    const faceEntries = entries.filter((e) => {
      const pts = [
        e.a,
        e.b,
        e.p.getPointAtLength(e.len * 0.25),
        e.p.getPointAtLength(e.len * 0.5),
        e.p.getPointAtLength(e.len * 0.75),
      ];
      const cx = pts.reduce((sum, pt) => sum + pt.x, 0) / pts.length;
      const cy = pts.reduce((sum, pt) => sum + pt.y, 0) / pts.length;
      return cx >= 95 && cx <= 215 && cy >= 75 && cy <= 205;
    });
    const faceSet = new Set(faceEntries);
    const routePool = [...faceEntries, ...entries.filter((e) => !faceSet.has(e))];

    while (routePool.length) {
      let bestIndex = 0;
      let reverse = false;
      let bestDistance = Infinity;
      for (let i = 0; i < routePool.length; i++) {
        const entry = routePool[i];
        const da = Math.hypot(entry.a.x - current.x, entry.a.y - current.y);
        const db = Math.hypot(entry.b.x - current.x, entry.b.y - current.y);
        if (da < bestDistance) {
          bestDistance = da;
          bestIndex = i;
          reverse = false;
        }
        if (db < bestDistance) {
          bestDistance = db;
          bestIndex = i;
          reverse = true;
        }
      }
      const e = routePool.splice(bestIndex, 1)[0];
      if (reverse) {
        // Reverse the actual stroke direction while preserving its visible shape.
        const pts = [];
        const steps = Math.max(2, Math.ceil(e.len / 2));
        for (let j = steps; j >= 0; j--) {
          pts.push(e.p.getPointAtLength((e.len * j) / steps));
        }
        e.p.setAttribute(
          'd',
          pts.map((pt, i) => (i ? 'L' : 'M') + pt.x.toFixed(2) + ' ' + pt.y.toFixed(2)).join(' ')
        );
        const oldA = e.a;
        e.a = e.b;
        e.b = oldA;
      }
      e.gap = Math.hypot(e.a.x - current.x, e.a.y - current.y);
      ordered.push(e);
      current = { x: e.b.x, y: e.b.y };
    }

    const routeDistance = ordered.reduce((sum, e) => sum + e.len + e.gap, 0);
    const pixelsPerMs = routeDistance / usableMs;
    let elapsedDistance = 0;

    ordered.forEach((e, idx) => {
      e.start = elapsedDistance / pixelsPerMs;
      e.duration = e.len / pixelsPerMs;
      e.gapDuration = e.gap / pixelsPerMs;
      elapsedDistance += e.gap + e.len;

      const timer = setTimeout(() => {
        if (cancelled) return;
        e.p.style.opacity = '1';
        e.p.classList.add('active');
        e.p.style.transition = `stroke-dashoffset ${e.duration}ms linear, opacity 30ms linear`;
        e.p.style.strokeDashoffset = '0';

        const tip = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        tip.setAttribute('class', 'tip-glow');
        const halo = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        halo.setAttribute('r', String(2 + power * 4.5));
        halo.setAttribute('fill', '#65ffe9');
        halo.setAttribute('opacity', '.42');
        const core = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        core.setAttribute('r', '1.35');
        core.setAttribute('fill', '#effffb');
        tip.append(halo, core);
        tip.style.opacity = String(power);
        drawing.appendChild(tip);

        const started = performance.now();
        const moveTip = (now) => {
          if (cancelled) {
            tip.remove();
            return;
          }
          const progress = Math.min(1, (now - started) / Math.max(1, e.duration));
          const point = e.p.getPointAtLength(e.len * progress);
          tip.setAttribute('transform', `translate(${point.x} ${point.y})`);

          if (progress < 1) {
            frames.push(requestAnimationFrame(moveTip));
          } else {
            const next = ordered[idx + 1];
            if (next && next.gap > 0.5) {
              const gapStart = performance.now();
              const from = e.b;
              const to = next.a;
              const moveAcross = (t) => {
                if (cancelled) {
                  tip.remove();
                  return;
                }
                const q = Math.min(1, (t - gapStart) / Math.max(1, e.gapDuration));
                const x = from.x + (to.x - from.x) * q;
                const y = from.y + (to.y - from.y) * q;
                tip.setAttribute('transform', `translate(${x} ${y})`);
                if (q < 1) {
                  frames.push(requestAnimationFrame(moveAcross));
                } else {
                  timers.push(setTimeout(() => tip.remove(), 35));
                }
              };
              frames.push(requestAnimationFrame(moveAcross));
            } else {
              timers.push(setTimeout(() => tip.remove(), 35));
            }
            const glowOff = setTimeout(() => e.p.classList.remove('active'), 90);
            timers.push(glowOff);
          }
        };
        frames.push(requestAnimationFrame(moveTip));
      }, e.start);
      timers.push(timer);
    });

    timers.push(
      setTimeout(() => {
        if (cancelled) return;
        stage.classList.add('done');
        ordered.forEach((e) => e.p.setAttribute('d', e.originalD));
      }, totalMs + 120)
    );

    return () => {
      cancelled = true;
      timers.forEach(clearTimeout);
      frames.forEach(cancelAnimationFrame);
      drawing.querySelectorAll('.tip-glow').forEach((n) => n.remove());
      ordered.forEach((e) => e.p.setAttribute('d', e.originalD));
    };
  }, []);

  return (
    <div className="armor-stage" ref={stageRef} aria-hidden="true">
      <img className="portrait" ref={portraitRef} src={armorPortraitImg} alt="" />
      <svg ref={drawingRef} viewBox="0 0 315 467" preserveAspectRatio="none">
        {ARMOR_PORTRAIT_PATHS.map((d, i) => (
          <path key={i} className="trace" d={d} />
        ))}
      </svg>
    </div>
  );
}

export default ArmorPortrait;

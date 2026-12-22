// Keeps the site smooth on slow computers, by itself. It times the page's frames, and when they come slowly it turns
// down what costs the most, a step at a time: first the see-through blurs, big shadows and mouse lights (the page
// looks almost the same), then the moving background and decorations. Text, pictures, buttons and the demos stay.
// The step is kept while the tab is open, so the next page starts right. ?perf=0, 1 or 2 sets it by hand.
(function () {
  'use strict';
  const root = document.documentElement, KEY = 'aether-perf';
  const SLOW = 24;    // ms a frame (under about 42 a second)
  const LOOK = 60;    // frames looked at before deciding
  let level = 0, fixed = false, before = 0, gave = false;

  const set = (n, why) => {
    level = n;
    root.classList.toggle('lite', n >= 1);
    root.classList.toggle('lite-2', n >= 2);
    try { sessionStorage.setItem(KEY, n); } catch { /* only this page, then */ }
    dispatchEvent(new CustomEvent('aether-perf', { detail: { level: n, why } }));
  };

  // the middle frame time, and how many frames were much later than it (a screen that simply runs at 30 has none)
  const judge = (times) => {
    const s = [...times].sort((a, b) => a - b), mid = s[s.length >> 1];
    return { mid, late: times.filter((t) => t > mid * 1.5 + 4).length / times.length };
  };

  const asked = new URLSearchParams(location.search).get('perf');
  let kept = null; try { kept = sessionStorage.getItem(KEY); } catch { /* none */ }
  if (/^[012]$/.test(asked || '')) { set(+asked, 'asked'); fixed = true; }
  else if (/^[12]$/.test(kept || '')) set(+kept, 'kept');
  // a small computer, or a visitor saving data: start with the first step
  else if ((navigator.hardwareConcurrency || 8) <= 2 || (navigator.deviceMemory || 8) <= 2 || (navigator.connection && navigator.connection.saveData)) set(1, 'small computer');
  if (fixed) return;

  let times = [], last = 0, on = false, wait = 0;
  const tick = (now) => {
    if (!on) return;
    const d = now - last; last = now;
    // (a very long gap is a tab coming back, not a slow frame)
    if (now > wait && d > 0 && d < 400) times.push(d);
    if (times.length >= LOOK) {
      const r = judge(times); times = [];
      if (level === 2) {
        // it did not help and the frames are even: the screen itself is slow, so give the moving things back
        if (!gave && before && r.mid > before * .9 && r.late < .1) { gave = true; set(1, 'no gain'); }
        return stop();
      }
      if (gave) return stop();
      if (r.mid > SLOW || r.late > .25) { before = before || r.mid; set(level + 1, `${r.mid.toFixed(0)} ms a frame`); wait = now + 700; }
      else wait = now + 4000; // smooth now: look again in a while (another page part may be heavier)
    }
    requestAnimationFrame(tick);
  };
  const start = () => { if (on || document.hidden) return; on = true; times = []; last = performance.now(); wait = last + 300; requestAnimationFrame(tick); };
  const stop = () => { on = false; };
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); else if (level < 2 && !gave) start(); });
  // not while the page is still loading: that is always slow
  const ready = () => setTimeout(start, 1200);
  if (document.readyState === 'complete') ready(); else addEventListener('load', ready);
})();

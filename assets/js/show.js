// The home page's headline: each word is an app, and its picture shows under it. The words change by themselves while
// they are on screen, and stop when somebody points at one.
(function () {
  'use strict';
  const words = [...document.querySelectorAll('.say a')], pics = [...document.querySelectorAll('.swap-pics a')], says = [...document.querySelectorAll('.swap-say p')];
  if (!words.length) return;
  let at = 0, held = false, seen = true;
  const show = (n) => {
    at = n;
    [words, pics, says].forEach((l) => l.forEach((e, i) => e.classList.toggle('on', i === n)));
  };
  words.forEach((w, i) => ['pointerenter', 'focus'].forEach((ev) => w.addEventListener(ev, () => { held = true; show(i); })));
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  new IntersectionObserver((e) => { seen = e[0].isIntersecting; }).observe(document.querySelector('.swap'));
  setInterval(() => { if (!held && seen && !document.hidden) show((at + 1) % words.length); }, 4200);
})();

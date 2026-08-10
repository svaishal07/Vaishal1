const heroArt = document.querySelector('#hero-art');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

if (heroArt && !reducedMotion && window.matchMedia('(pointer: fine)').matches) {
  heroArt.addEventListener('pointermove', (event) => {
    const bounds = heroArt.getBoundingClientRect();
    const x = (event.clientX - bounds.left) / bounds.width - 0.5;
    const y = (event.clientY - bounds.top) / bounds.height - 0.5;
    heroArt.style.setProperty('--pointer-x', `${x * 12}deg`);
    heroArt.style.setProperty('--pointer-y', `${y * -10}deg`);
  });
  heroArt.addEventListener('pointerleave', () => {
    heroArt.style.setProperty('--pointer-x', '0deg');
    heroArt.style.setProperty('--pointer-y', '0deg');
  });
}

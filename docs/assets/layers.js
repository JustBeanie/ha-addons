// Moves the banner's layers at different speeds, so the aurora sets behind the cabin as the page scrolls.
// The app pictures below it drift a little in their frames too.
const scene = document.querySelector(".scene");
const planes = [...scene.querySelectorAll("img")];
const windows = [...document.querySelectorAll(".shelf .window")];
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const mobile = matchMedia("(max-width: 800px)");
let pending = false;
function paint() {
  pending = false;
  const start = mobile.matches ? scene.offsetTop * 0.82 : 0;
  const distance = Math.max(0, Math.min(scene.clientHeight, scrollY - start));
  const rates = mobile.matches ? [0.52, 0.31, 0.15, 0.03] : [0.7, 0.4, 0.21, 0.06];
  planes.forEach((plane, i) => {
    plane.style.transform = reduced.matches ? "" : `translate3d(0,${distance * rates[i]}px,0)`;
  });
  // 0 when a picture enters at the bottom of the screen, 1 when it leaves at the top.
  const boxes = windows.map((frame) => frame.getBoundingClientRect());
  windows.forEach((frame, i) => {
    const passed = (innerHeight - boxes[i].top) / (innerHeight + boxes[i].height);
    frame.style.setProperty("--drift", Math.max(0, Math.min(1, passed)).toFixed(3));
  });
}
function schedule() {
  if (!pending) requestAnimationFrame(paint);
  pending = true;
}
addEventListener("scroll", schedule, { passive: true });
new ResizeObserver(schedule).observe(scene);
reduced.addEventListener("change", schedule);
paint();

// Shows a check mark on a copy button for a moment, once its text is copied.
const timers = new WeakMap();
let pressed = null;
addEventListener("click", (event) => {
  pressed = event.target.closest?.('.md-code__button[data-md-type="copy"]') ?? null;
  setTimeout(() => { pressed = null; });
}, true);
// The theme copies while it handles the click, so this runs in between.
addEventListener("copy", () => {
  const button = pressed;
  if (!button) return;
  clearTimeout(timers.get(button));
  button.classList.add("copied");
  timers.set(button, setTimeout(() => button.classList.remove("copied"), 1600));
}, true);

// Light/dark toggle. The inline script in <head> applies a stored choice
// before first paint; this file wires up the button.
(function () {
  var root = document.documentElement;
  var button = document.querySelector(".theme-toggle");
  if (!button) return;
  var media = window.matchMedia("(prefers-color-scheme: dark)");

  function stored() {
    try {
      var t = localStorage.getItem("theme");
      return t === "light" || t === "dark" ? t : null;
    } catch (e) {
      return null;
    }
  }

  function current() {
    return root.dataset.theme || (media.matches ? "dark" : "light");
  }

  function render() {
    var now = current();
    button.dataset.current = now;
    button.setAttribute("aria-label", "Switch to " + (now === "dark" ? "light" : "dark") + " theme");
  }

  button.addEventListener("click", function () {
    var next = current() === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try {
      localStorage.setItem("theme", next);
    } catch (e) {}
    render();
  });

  media.addEventListener("change", function () {
    if (!stored()) {
      delete root.dataset.theme;
      render();
    }
  });

  button.hidden = false;
  render();
})();

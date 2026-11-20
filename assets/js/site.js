// The site's only script: the light/dark toggle and copy buttons on code
// blocks. Both are enhancements; without JavaScript neither button appears.

// Light/dark toggle. The inline script in <head> applies a stored choice
// before first paint; this wires up the button.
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

// Copy buttons on code blocks.
(function () {
  if (!navigator.clipboard) return;
  var blocks = document.querySelectorAll(".code");
  Array.prototype.forEach.call(blocks, function (block) {
    var code = block.querySelector("pre code") || block.querySelector("pre");
    if (!code) return;
    var head = block.querySelector(".code-head");
    if (!head) {
      head = document.createElement("div");
      head.className = "code-head";
      block.insertBefore(head, block.firstChild);
    }
    var title = head.querySelector(".code-title");
    var lang = head.querySelector(".code-lang");
    var button = document.createElement("button");
    button.type = "button";
    button.className = "code-copy";
    button.textContent = "Copy";
    var name = title ? title.textContent : lang ? lang.textContent + " code" : "code";
    button.setAttribute("aria-label", "Copy " + name);
    var status = document.createElement("span");
    status.className = "visually-hidden";
    status.setAttribute("role", "status");
    var timer;
    button.addEventListener("click", function () {
      navigator.clipboard.writeText(code.textContent.replace(/\n$/, "")).then(
        function () {
          button.textContent = "Copied";
          status.textContent = "Code copied to clipboard";
        },
        function () {
          button.textContent = "Copy failed";
          status.textContent = "Could not copy the code";
        }
      );
      clearTimeout(timer);
      timer = setTimeout(function () {
        button.textContent = "Copy";
        status.textContent = "";
      }, 2000);
    });
    head.appendChild(button);
    head.appendChild(status);
  });
})();

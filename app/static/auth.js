(function () {
  document.addEventListener("click", function (event) {
    var target = event.target;
    var btn = target && target.closest ? target.closest(".pw-toggle") : null;
    if (!btn) {
      return;
    }
    var input = document.getElementById(btn.getAttribute("data-pw"));
    if (!input) {
      return;
    }
    var showing = input.type === "password";
    input.type = showing ? "text" : "password";
    var eye = btn.querySelector("svg");
    var eyeOff = btn.querySelector(".eye-off");
    if (showing) {
      eye.setAttribute("hidden", "");
      eyeOff.removeAttribute("hidden");
    } else {
      eye.removeAttribute("hidden");
      eyeOff.setAttribute("hidden", "");
    }
    btn.setAttribute("aria-pressed", showing ? "true" : "false");
    btn.setAttribute("aria-label", showing ? "パスワードを隠す" : "パスワードを表示");
  });

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form || form.tagName !== "FORM") {
      return;
    }
    var submitBtn = event.submitter || form.querySelector('button[type="submit"]');
    if (!submitBtn || submitBtn.disabled) {
      return;
    }
    if (!submitBtn.querySelector(".btn-spinner")) {
      var spinner = document.createElement("span");
      spinner.className = "btn-spinner";
      spinner.setAttribute("aria-hidden", "true");
      submitBtn.append(" ", spinner);
    }
    submitBtn.disabled = true;
  });

  window.addEventListener("pageshow", function (event) {
    if (!event.persisted) {
      return;
    }
    var buttons = document.querySelectorAll('form button[type="submit"]');
    for (var i = 0; i < buttons.length; i++) {
      var btn = buttons[i];
      var spinner = btn.querySelector(".btn-spinner");
      if (spinner) {
        if (spinner.previousSibling && spinner.previousSibling.nodeType === 3 && spinner.previousSibling.nodeValue === " ") {
          spinner.previousSibling.remove();
        }
        spinner.remove();
      }
      btn.disabled = false;
    }
  });
})();

/* eSIM.win /embed/ page: colour choice for the snippet and the Copy button.
   Runs in the browser only. */
(function () {
  "use strict";
  var code = document.getElementById("snippet"), copy = document.getElementById("copy"),
    done = document.getElementById("copied"), demo = document.getElementById("demo");
  if (!code || !copy) return;
  /* The page prints the snippet; a colour choice only changes its src. */
  var base = code.getAttribute("data-base"), original = code.textContent;
  function snippet(theme) {
    return original.replace('src="' + base + '"', 'src="' + base + (theme ? "?theme=" + theme : "") + '"');
  }
  function apply(theme) {
    code.textContent = snippet(theme);
    if (demo) demo.src = demo.getAttribute("src").split("?")[0] + (theme ? "?theme=" + theme : "");
    done.textContent = "";
  }
  document.querySelectorAll('input[name="theme"]').forEach(function (r) {
    r.addEventListener("change", function () { apply(r.value); });
  });
  var kept = document.querySelector('input[name="theme"]:checked');  /* a browser may restore the choice on reload */
  if (kept && kept.value) apply(kept.value);
  function selectCode() {
    var range = document.createRange();
    range.selectNodeContents(code);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }
  copy.addEventListener("click", function () {
    var text = code.textContent;
    var ok = function () { done.textContent = "Copied. Paste it into your page."; };
    var manual = function () { selectCode(); done.textContent = "Selected: press Ctrl+C (Cmd+C on a Mac) to copy."; };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(ok, manual);
    else manual();
  });
})();

/* eSIM.win embeddable checker: optional ?theme=light or ?theme=dark pins the
   frame's colours to the host page. Runs before the page paints; nothing else. */
(function () {
  "use strict";
  var t = (location.search.match(/[?&]theme=(light|dark)(?:&|$)/) || [])[1];
  if (t) document.documentElement.setAttribute("data-theme", t);
})();

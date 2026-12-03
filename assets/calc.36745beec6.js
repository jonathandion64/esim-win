/* eSIM.win data calculator. Rates are published figures (sources on the page);
   1 GB = 1000 MB. Runs in the browser only. */
(function () {
  "use strict";
  var f = document.getElementById("calc");
  if (!f) return;
  function num(id) { var v = parseFloat(document.getElementById(id).value); return isFinite(v) && v > 0 ? v : 0; }
  function show(id, txt) { var o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = txt; }
  function up(x) { return Math.ceil(x * 10) / 10; }
  function calc() {
    var days = Math.max(1, Math.round(num("days")) || 1);
    var web = num("web"), vcall = num("vcall"), call = num("call"), video = num("video"), photos = num("photos"), mails = num("mails");
    var q = parseFloat(document.getElementById("quality").value) || 0;
    show("web", web + " h"); show("vcall", vcall + " h"); show("call", call + " h"); show("video", video + " h");
    show("photos", photos); show("mails", mails);
    var mb = web * 15 + vcall * 540 + call * 72 + video * q * 1000 + photos * 5 + mails * 0.3;
    var perDay = mb / 1000, total = up(perDay * days);
    document.getElementById("perday").textContent = up(perDay).toFixed(1) + " GB a day";
    document.getElementById("total").textContent = total.toFixed(1) + " GB";
    document.getElementById("summary").textContent = days + (days === 1 ? " day" : " days") + ", about " + total.toFixed(1) + " GB";
  }
  f.addEventListener("input", calc);
  calc();
})();

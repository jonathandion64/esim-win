/* eSIM.win phone checker. Runs in the browser; nothing typed is sent anywhere.
   Matching rules ported from the eSIM Genius phone matcher; verdicts come from
   data/phones.json (injected by build.py). */
(function () {
  "use strict";
  var D = {"lines":[{"line":"Galaxy A54 / A55 / A56","verdict":"maybe","name":"Galaxy A54, A55 and A56","url":"/phones/galaxy-a54-a55-a56/"},{"line":"iPhone SE (2020 or 2022)","verdict":"yes","name":"iPhone SE (2020 or 2022)","url":"/phones/iphone-se/"},{"line":"iPhone XS / XS Max / XR","verdict":"yes","name":"iPhone XR, XS and XS Max","url":"/phones/iphone-xr-xs/"},{"line":"Galaxy S20 FE / S21 FE","verdict":"maybe","name":"Galaxy S20 FE and S21 FE","url":"/phones/galaxy-s20-fe-s21-fe/"},{"line":"iPhone 11 / 11 Pro","verdict":"yes","name":"iPhone 11","url":"/phones/iphone-11/"},{"line":"iPhone 12 / 12 mini / 12 Pro","verdict":"yes","name":"iPhone 12","url":"/phones/iphone-12/"},{"line":"iPhone 13 / 13 mini / 13 Pro","verdict":"yes","name":"iPhone 13","url":"/phones/iphone-13/"},{"line":"Other Galaxy A / M series","verdict":"maybe","name":"other Galaxy A and M phones","url":"/phones/galaxy-a-m-series/"},{"line":"iPhone bought in mainland China","verdict":"maybe","name":"an iPhone bought in mainland China","url":"/phones/iphone-mainland-china/"},{"line":"Pixel 6 / 7 series","verdict":"yes","name":"Pixel 6 and Pixel 7","url":"/phones/pixel-6-7/"},{"line":"iPhone X / 8 or older","verdict":"no","name":"iPhone X, iPhone 8 and older","url":"/phones/iphone-x-8-older/"},{"line":"Galaxy S20 series / Note20","verdict":"yes","name":"Galaxy S20 and Note20","url":"/phones/galaxy-s20-note20/"},{"line":"Galaxy S21 series","verdict":"yes","name":"Galaxy S21","url":"/phones/galaxy-s21/"},{"line":"Pixel 3 / 3a series","verdict":"yes","name":"Pixel 3 and 3a","url":"/phones/pixel-3-3a/"},{"line":"Pixel 4 / 5 series","verdict":"yes","name":"Pixel 4 and 5","url":"/phones/pixel-4-5/"},{"line":"Galaxy S10 or older","verdict":"no","name":"Galaxy S10 and older","url":"/phones/galaxy-s10-older/"},{"line":"iPhone 14 / 14 Pro","verdict":"yes","name":"iPhone 14","url":"/phones/iphone-14/"},{"line":"Galaxy S22 series","verdict":"yes","name":"Galaxy S22","url":"/phones/galaxy-s22/"},{"line":"Galaxy Z Flip / Z Fold (any)","verdict":"yes","name":"Galaxy Z Flip and Z Fold","url":"/phones/galaxy-z-flip-fold/"},{"line":"Pixel 8 / 8 Pro / 8a","verdict":"yes","name":"Pixel 8","url":"/phones/pixel-8/"},{"line":"iPhone 15 / 15 Pro","verdict":"yes","name":"iPhone 15","url":"/phones/iphone-15/"},{"line":"Galaxy S23 series","verdict":"yes","name":"Galaxy S23","url":"/phones/galaxy-s23/"},{"line":"Pixel 2 or older","verdict":"no","name":"Pixel 2 and older","url":null},{"line":"iPhone 16 / 16 Pro / 16e","verdict":"yes","name":"iPhone 16","url":"/phones/iphone-16/"},{"line":"Galaxy S24 series","verdict":"yes","name":"Galaxy S24","url":"/phones/galaxy-s24/"},{"line":"Pixel 9 / 9 Pro / 9a","verdict":"yes","name":"Pixel 9","url":"/phones/pixel-9/"},{"line":"Xiaomi 13T / 14 / 15 series (or newer)","verdict":"maybe","name":"Xiaomi phones","url":null},{"line":"OnePlus 11 or newer","verdict":"maybe","name":"OnePlus phones","url":null},{"line":"iPhone 17 / 17 Pro / iPhone Air / 17e","verdict":"yes","name":"iPhone 17 and iPhone Air","url":"/phones/iphone-17/"},{"line":"Galaxy S25 series / S25 Edge","verdict":"yes","name":"Galaxy S25","url":"/phones/galaxy-s25/"},{"line":"Pixel 10 series (or newer)","verdict":"yes","name":"Pixel 10 and newer","url":"/phones/pixel-10/"},{"line":"Motorola Razr / Edge (2022+)","verdict":"maybe","name":"Motorola Razr and Edge","url":null},{"line":"Oppo Find X3 or newer","verdict":"maybe","name":"Oppo Find X","url":null},{"line":"Nothing Phone (2) or newer","verdict":"maybe","name":"Nothing Phone","url":null},{"line":"Honor Magic5 / 90 or newer","verdict":"maybe","name":"Honor phones","url":null},{"line":"Sony Xperia 1 IV or newer","verdict":"maybe","name":"Sony Xperia","url":null},{"line":"Vivo X90 or newer","verdict":"maybe","name":"Vivo X phones","url":null},{"line":"Huawei P40 or newer","verdict":"maybe","name":"Huawei phones","url":null},{"line":"iPhone 18 Pro / 18 Pro Max / iPhone Duo (or newer)","verdict":"yes","name":"iPhone 18 Pro and iPhone Duo","url":"/phones/iphone-18/"},{"line":"Galaxy S26 series (or newer)","verdict":"yes","name":"Galaxy S26","url":"/phones/galaxy-s26/"},{"line":"Another recent phone (2021+)","verdict":"maybe","name":"another recent phone","url":null},{"line":"A phone from 2018 or earlier","verdict":"no","name":"a phone from 2018 or earlier","url":null}],"reason":{"yes":"This model line supports eSIM in essentially all retail versions. Make sure it is carrier-unlocked.","maybe":"eSIM depends on the exact version of this phone, for example where it was sold. The steps below tell you for sure.","no":"This model line has no eSIM hardware. You'd need a physical SIM instead.","brand":"Some models of this brand have eSIM and some don't, depending on the model and where it was sold. The steps below tell you for sure.","se":"The first iPhone SE (2016) has no eSIM. The 2020 and 2022 models do. Add the year, for example “iPhone SE 2022”.","unknown":"We can't place this model on our list, so we won't guess. The steps below tell you for sure."},"checked":"3 Dec 2026","steps":{"apple":"<ol class=\"steps\"><li>Open <span class=\"path\">Settings → General → About</span> and scroll down. If an <b>EID</b> is listed, the phone has eSIM.</li><li>No EID? Look for the eSIM option in Settings: <span class=\"path\">Settings → Cellular</span>, then Add eSIM (Apple also names this step “Set Up Cellular or Add eSIM”).</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>","samsung":"<ol class=\"steps\"><li>Open <span class=\"path\">Settings → About phone → Status</span>. If an <b>EID</b> is listed, the phone has eSIM.</li><li>No EID? Look for the eSIM option in Settings: <span class=\"path\">Settings → Connections → SIM manager → Add eSIM</span>.</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>","google":"<ol class=\"steps\"><li>Open <span class=\"path\">Settings → About phone → SIM status</span>. If an <b>EID</b> is listed, the phone has eSIM.</li><li>No EID? Look for the eSIM option in Settings: <span class=\"path\">Settings → Network &amp; internet → SIMs → Add SIM → Set up an eSIM</span>.</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>","other":"<ol class=\"steps\"><li>Look for an <b>EID</b> in Settings: on iPhone <span class=\"path\">Settings → General → About</span>, on Samsung <span class=\"path\">Settings → About phone → Status</span>, on Pixel <span class=\"path\">Settings → About phone → SIM status</span>. If an EID is listed, the phone has eSIM. <a href=\"/guides/find-eid/\">Where to find the EID</a>.</li><li>No EID? Open Settings and look for an option to add an eSIM in the SIM or mobile network section. If there is one, the phone has eSIM.</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>"}};
  var byLine = {};
  D.lines.forEach(function (l) { byLine[l.line] = l; });

  function norm(s) {
    return s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase()
      .replace(/[_+]/g, " ").replace(/\s+/g, " ").trim();
  }
  function family(t) {
    if (/\biphone\b|\bapple\b/.test(t)) return "apple";
    if (/\bsamsung\b|\bgalaxy\b/.test(t)) return "samsung";
    if (/\bpixel\b|\bgoogle\b/.test(t)) return "google";
    return "other";
  }
  function iphone(t) {
    if (/\bchina\b|\bchinese\b|\bmainland\b/.test(t)) return "iPhone bought in mainland China";
    if (/\bduo\b|\bfold\b/.test(t)) return "iPhone 18 Pro / 18 Pro Max / iPhone Duo (or newer)";
    if (/\bair\b/.test(t)) return "iPhone 17 / 17 Pro / iPhone Air / 17e";
    if (/\bse\b/.test(t)) {
      if (/2016|\b1st\b|\bfirst\b/.test(t)) return "iPhone X / 8 or older";
      if (/2020|2022|\b2nd\b|\b3rd\b|\bsecond\b|\bthird\b/.test(t)) return "iPhone SE (2020 or 2022)";
      return null;
    }
    if (/\bxs\b|\bxs ?max\b|\bxr\b/.test(t)) return "iPhone XS / XS Max / XR";
    var m = t.match(/iphone ?(\d{1,2})(?!\d)/) || t.match(/^(?:apple )?(\d{1,2})(?!\d)/);
    if (!m) return /iphone ?x\b/.test(t) ? "iPhone X / 8 or older" : null;
    var v = +m[1];
    if (v >= 18) return "iPhone 18 Pro / 18 Pro Max / iPhone Duo (or newer)";
    var L = {17: "iPhone 17 / 17 Pro / iPhone Air / 17e", 16: "iPhone 16 / 16 Pro / 16e", 15: "iPhone 15 / 15 Pro",
      14: "iPhone 14 / 14 Pro", 13: "iPhone 13 / 13 mini / 13 Pro", 12: "iPhone 12 / 12 mini / 12 Pro", 11: "iPhone 11 / 11 Pro"};
    if (L[v]) return L[v];
    if (v >= 2 && v <= 8) return "iPhone X / 8 or older";
    return null;
  }
  function galaxy(t) {
    if (/\bz ?flip|\bz ?fold|\bflip ?\d|\bfold ?\d|\bflip\b|\bfold\b/.test(t)) return "Galaxy Z Flip / Z Fold (any)";
    var note = t.match(/\bnote ?(\d{1,2})\b/);
    if (note) return +note[1] === 20 ? "Galaxy S20 series / Note20" : null;
    var s = t.match(/(?:^|[\s-])s ?(\d{1,2})(?:\s|$|[a-z+-])/);
    if (s) {
      var v = +s[1];
      if (/\bfe\b/.test(t)) return v === 20 || v === 21 ? "Galaxy S20 FE / S21 FE" : null;
      if (v >= 26) return "Galaxy S26 series (or newer)";
      var L = {25: "Galaxy S25 series / S25 Edge", 24: "Galaxy S24 series", 23: "Galaxy S23 series",
        22: "Galaxy S22 series", 21: "Galaxy S21 series", 20: "Galaxy S20 series / Note20"};
      if (L[v]) return L[v];
      if (v >= 2 && v <= 10) return "Galaxy S10 or older";
      return null;
    }
    var a = t.match(/(?:^|[\s-])a ?(\d{2})\b/);
    if (a) return ["54", "55", "56"].indexOf(a[1]) >= 0 ? "Galaxy A54 / A55 / A56" : "Other Galaxy A / M series";
    if (/(?:^|[\s-])m ?\d{2}\b/.test(t)) return "Other Galaxy A / M series";
    return null;
  }
  function pixel(t) {
    var m = t.match(/pixel ?(\d{1,2})/);
    if (!m) return null;
    var v = +m[1];
    if (v >= 10) return "Pixel 10 series (or newer)";
    var L = {9: "Pixel 9 / 9 Pro / 9a", 8: "Pixel 8 / 8 Pro / 8a", 7: "Pixel 6 / 7 series", 6: "Pixel 6 / 7 series",
      5: "Pixel 4 / 5 series", 4: "Pixel 4 / 5 series", 3: "Pixel 3 / 3a series", 2: "Pixel 2 or older", 1: "Pixel 2 or older"};
    return L[v] || null;
  }
  /* Other brands: the list has one "check your variant" line per brand. We only
     use it to point at the brand page; the verdict stays "check". */
  var OTHER = [[/xiaomi|redmi|poco/, "Xiaomi 13T / 14 / 15 series (or newer)"], [/oneplus|one plus/, "OnePlus 11 or newer"],
    [/\boppo\b/, "Oppo Find X3 or newer"], [/motorola|\bmoto\b|\brazr\b/, "Motorola Razr / Edge (2022+)"],
    [/\bnothing\b/, "Nothing Phone (2) or newer"], [/\bhonor\b/, "Honor Magic5 / 90 or newer"],
    [/xperia|\bsony\b/, "Sony Xperia 1 IV or newer"], [/\bvivo\b/, "Vivo X90 or newer"], [/huawei/, "Huawei P40 or newer"]];

  function match(input) {
    var t = norm(input), f = family(t), line = null, brandLine = null;
    if (f === "apple") line = iphone(t);
    else if (f === "samsung") line = galaxy(t);
    else if (f === "google") line = pixel(t);
    else OTHER.some(function (o) { if (o[0].test(t)) { brandLine = o[1]; return true; } return false; });
    var l = line ? byLine[line] : null;
    return {family: f, line: l, brand: brandLine ? byLine[brandLine] : null, verdict: l ? l.verdict : "maybe"};
  }

  var $ = function (id) { return document.getElementById(id); };
  var input = $("phone"), out = $("verdict"), steps = $("steps");
  if (!input || !out) return;
  var WORD = {yes: "Yes", maybe: "Check", no: "No"};
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]; }); }

  function render() {
    var q = input.value.trim();
    if (q.length < 2) {
      out.className = "sim idle"; out.removeAttribute("data-v");
      out.innerHTML = '<span class="word">Type a phone</span><p class="meta">The answer shows here as you type.</p>';
      steps.innerHTML = D.steps.other; return;
    }
    var m = match(q), html;
    if (m.line) {
      html = '<span class="word">' + WORD[m.verdict] + '</span><p class="line">Matched: ' + esc(m.line.line) + '</p><p>' + D.reason[m.verdict] + '</p>';
      if (m.line.url) html += '<p><a class="more" href="' + m.line.url + '">Full answer for ' + esc(m.line.name) + '</a></p>';
    } else if (m.brand) {
      html = '<span class="word">Check</span><p class="line">' + esc(m.brand.name) + '</p><p>' + D.reason.brand + '</p>';
      if (m.brand.url) html += '<p><a class="more" href="' + m.brand.url + '">More on ' + esc(m.brand.name) + '</a></p>';
    } else if (m.family === "apple" && /\bse\b/.test(norm(q))) {
      html = '<span class="word">Check</span><p class="line">iPhone SE: which year?</p><p>' + D.reason.se + '</p>';
    } else {
      html = '<span class="word">Check</span><p class="line">Not on our list: “' + esc(q) + '”</p><p>' + D.reason.unknown + '</p>';
    }
    html += '<p class="meta">List checked ' + D.checked + '. <a href="/phones/">See every model</a></p>';
    out.className = "sim pop"; out.setAttribute("data-v", m.verdict); out.innerHTML = html;
    steps.innerHTML = D.steps[m.family] || D.steps.other;
  }
  var timer;
  input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(render, 120); });
  document.querySelectorAll("[data-try]").forEach(function (b) {
    b.addEventListener("click", function () { input.value = b.getAttribute("data-try"); render(); input.focus(); });
  });
  var u = new URLSearchParams(location.search).get("phone");
  if (u) input.value = u.slice(0, 60);
  render();
})();

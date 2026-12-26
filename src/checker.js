/* eSIM.win phone checker. Runs in the browser; nothing typed is sent anywhere.
   Matching rules ported from the eSIM Genius phone matcher; verdicts come from
   data/phones.json (injected by build.py). The same file runs the home page
   and the embeddable checker (/embed/checker). "Check this phone" (home page
   only) reads the model the browser itself reports; it sends nothing. */
(function () {
  "use strict";
  var D = /*DATA*/null;
  var byLine = {};
  D.lines.forEach(function (l) { byLine[l.line] = l; });

  function norm(s) {
    return String(s).normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase()
      .replace(/[_+]/g, " ").replace(/\s+/g, " ").trim();
  }
  /* Exact model names from the maker tables on the phone pages (models[] in
     data/phones.json). "Galaxy S23 FE" sits in the Galaxy S23 series line
     there, so it resolves to that line. A name without "5G" also matches with
     it ("Galaxy A54" = "Galaxy A54 5G"); a name with "5G" matches only with it. */
  function mkey(s) {
    /* Nothing writes "Phone (4b)", people write "nothing 4b": brackets and the word "phone" don't count */
    return norm(String(s).replace(/\+/g, " plus ").replace(/[()]/g, " ")).replace(/^(samsung|google|apple) /, "").replace(/^galaxy /, "")
      .replace(/^cmf by nothing /, "cmf ").replace(/^(nothing|cmf) phone /, "$1 ")
      .replace(/^honor magic (?=\d)/, "honor magic"); /* Honor writes "Magic7 Pro", people write "magic 7 pro" */
  }
  var byModel = {};
  (D.models || []).forEach(function (m) {
    var rec = {name: m[0], line: D.lines[m[1]], note: D.notes[m[2]], url: m[3] || "", verdict: m[4] || ""}, k = mkey(m[0]);
    if (!byModel[k]) byModel[k] = rec;
    if (!/ 5g$/.test(k) && !byModel[k + " 5g"]) byModel[k + " 5g"] = rec;
  });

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
    /* A and M models, with or without a letter after the number (A05s, A52s, M17e) */
    var a = t.match(/(?:^|[\s-])a ?(\d{2})[a-z]?\b/);
    if (a) return ["54", "55", "56"].indexOf(a[1]) >= 0 ? "Galaxy A54 / A55 / A56" : "Other Galaxy A / M series";
    if (/(?:^|[\s-])m ?\d{2}[a-z]?\b/.test(t)) return "Other Galaxy A / M series";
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
    /* A Samsung model number, typed or reported by the browser: SM-A546B → Galaxy A54 5G */
    var sm = t.match(/^(?:samsung )?sm[- ]?([a-z])(\d{3})/);
    if (sm) {
      var stem = sm[1].toUpperCase() + sm[2], nm = D.codes && D.codes[stem];
      if (!nm) return {family: "samsung", line: null, model: null, brand: null, verdict: "maybe"};
      var r = match(nm);
      r.code = "SM-" + stem;
      r.codeName = nm;
      return r;
    }
    var exact = byModel[mkey(input)];
    if (exact) {
      f = family(norm(exact.line.line));
      return {family: f, line: exact.line, model: exact, brand: null, verdict: exact.verdict || exact.line.verdict};
    }
    if (f === "apple") line = iphone(t);
    else if (f === "samsung") line = galaxy(t);
    else if (f === "google") line = pixel(t);
    else OTHER.some(function (o) { if (o[0].test(t)) { brandLine = o[1]; return true; } return false; });
    var l = line ? byLine[line] : null;
    return {family: f, line: l, model: null, brand: brandLine ? byLine[brandLine] : null, verdict: l ? l.verdict : "maybe"};
  }

  /* ---- "Check this phone": what the browser itself reports ------------- */
  var QUIET = {"": 1, k: 1, mobile: 1, tablet: 1, wv: 1, linux: 1, u: 1};
  /* Model token in an Android User-Agent: "(Linux; Android 13; SM-A546B Build/…)".
     Chrome and most Android browsers now send "K" there instead of the model. */
  function uaModel(ua) {
    var p = String(ua).match(/\(([^)]*)\)/);
    if (!p) return "";
    var parts = p[1].split(/;\s*/), i;
    for (i = 0; i < parts.length; i++) {
      if (/^android\b/i.test(parts[i])) {
        var m = (parts[i + 1] || "").replace(/\s+build\/.*$/i, "").trim();
        if (/^[a-z]{2}[-_][a-z]{2}$/i.test(m)) m = (parts[i + 2] || "").replace(/\s+build\/.*$/i, "").trim();
        return QUIET[m.toLowerCase()] ? "" : m;
      }
    }
    return "";
  }
  /* What to offer for a reported model. Samsung reports a model number
     (SM-A546B); Samsung's own shop pages pair the part after "SM-" with the
     phone's name (D.codes, sources on /methodology/). Pixels report their name. */
  function readModel(model) {
    var m = String(model || "").trim().replace(/^samsung[ -]/i, "").slice(0, 40);
    if (!m) return {kind: "none"};
    var sm = m.match(/^SM-([A-Z])(\d{3})/i);
    if (sm) {
      var stem = sm[1].toUpperCase() + sm[2], nm = D.codes[stem];
      return nm ? {kind: "match", code: m.toUpperCase(), name: nm, family: "samsung", via: "samsung"}
        : {kind: "unknown", code: m.toUpperCase(), family: "samsung"};
    }
    var r = match(m);
    if (r.line || r.brand) return {kind: "match", code: m, name: m, family: r.family, via: "name"};
    return {kind: "unknown", code: m, family: r.family};
  }
  function device(nav) {
    nav = nav || {};
    var ua = nav.userAgent || "", uad = nav.userAgentData;
    if (/\biPhone\b|\biPod\b/.test(ua)) return Promise.resolve({os: "ios"});
    var android = /\bAndroid\b/i.test(ua) || (uad && uad.platform === "Android");
    if (!android) return Promise.resolve({os: "other"});
    var fallback = {os: "android", model: uaModel(ua)};
    if (!uad || typeof uad.getHighEntropyValues !== "function") return Promise.resolve(fallback);
    return uad.getHighEntropyValues(["model"]).then(function (v) {
      var m = v && typeof v.model === "string" ? v.model.trim() : "";
      return m ? {os: "android", model: m} : fallback;
    }, function () { return fallback; });
  }

  if (typeof module === "object" && module.exports) {
    module.exports = {match: match, uaModel: uaModel, readModel: readModel, device: device, data: D};
    return;
  }

  /* ---- Page wiring ------------------------------------------------------- */
  var $ = function (id) { return document.getElementById(id); };
  var input = $("phone"), out = $("verdict"), steps = $("steps"), here = $("thisphone");
  if (!input || !out) return;
  var WORD = {yes: "Yes", maybe: "Check", no: "No"};
  var home = "other";  /* whose 30-second test to show before anything is typed */
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]; }); }
  function stop(s) { s = String(s).trim(); return /[.?]$/.test(s) ? s : s + "."; }

  function render() {
    var q = input.value.trim();
    if (q.length < 2) {
      out.className = "sim idle"; out.removeAttribute("data-v");
      out.innerHTML = '<span class="word">Type a phone</span><p class="meta">The answer shows here as you type.</p>';
      steps.innerHTML = D.steps[home] || D.steps.other; return;
    }
    var m = match(q), html;
    if (m.line) {
      html = '<span class="word">' + WORD[m.verdict] + '</span><p class="line">Matched: ' +
        (m.code ? esc(m.codeName) + " (" + m.code + "…), " : "") + esc(m.model && m.model.verdict ? m.model.name : m.line.line) + '</p><p>' +
        (m.model && m.model.verdict ? D.reason["model_" + m.verdict] : m.line.reason ? esc(m.line.reason) : D.reason[m.verdict]) + '</p>';
      if (m.model && m.model.note) html += '<p class="mnote">' + esc(m.model.name) + ": " + esc(stop(m.model.note)) + "</p>";
      /* An exact model with its own page links that page; otherwise the line's page */
      if (m.model && m.model.url) html += '<p><a class="more" href="' + m.model.url + '">Full answer for ' + esc(m.model.name) + '</a></p>';
      else if (m.line.url) html += '<p><a class="more" href="' + m.line.url + '">Full answer for ' + esc(m.line.name) + '</a></p>';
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
  if (input.form) input.form.addEventListener("submit", function (ev) { ev.preventDefault(); clearTimeout(timer); render(); });
  document.querySelectorAll("[data-try]").forEach(function (b) {
    b.addEventListener("click", function () { input.value = b.getAttribute("data-try"); render(); input.focus(); });
  });
  var u = new URLSearchParams(location.search).get("phone");
  if (u) input.value = u.slice(0, 60);
  render();

  /* "Check this phone" panel, home page only */
  if (!here) return;
  function show(eyebrow, body, button) {
    here.innerHTML = '<div class="tp-t"><p class="tp-eye">' + eyebrow + '</p>' + body + '</div>' + (button || "");
    here.hidden = false;
  }
  var motion = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) ? "smooth" : "auto";
  function toTest() {
    var h = $("test");
    if (h && h.scrollIntoView) h.scrollIntoView({behavior: motion, block: "start"});
  }
  device(navigator).then(function (d) {
    if (d.os === "ios") {
      home = "apple";
      if (input.value.trim().length < 2) render();
      show("On an iPhone", '<p class="tp-txt">iPhones don’t tell websites which model they are, so the test below is the quickest way: <span class="path">Settings → General → About</span>, then look for <b>EID</b>.</p>',
        '<button type="button" class="tp-btn" data-tp="test">Show the iPhone test</button>');
    } else if (d.os === "android") {
      var r = readModel(d.model);
      if (r.family && r.family !== "other") home = r.family;
      if (input.value.trim().length < 2) render();
      if (r.kind === "match") {
        show("This phone", '<p class="tp-name">' + esc(r.name) + '</p><p class="tp-code">' +
          (r.via === "samsung" ? 'Model number <code>' + esc(r.code) + '</code> · <a href="' + D.how + '">how we read it</a>' : "As your browser reports it") + '</p>',
          '<button type="button" class="tp-btn" data-tp="check">Check this phone</button>');
      } else {
        show("On Android", '<p class="tp-txt">' + (r.kind === "unknown"
          ? 'Your browser reports model <code>' + esc(r.code) + '</code>, which isn’t on our list by that name. Type the phone’s name in the box below, or do the 30-second test.'
          : 'Your browser doesn’t share this phone’s model. Type its name in the box below, or do the 30-second test.') + '</p>',
          '<button type="button" class="tp-btn alt" data-tp="test">Show the 30-second test</button>');
      }
      var b = here.querySelector('[data-tp="check"]');
      if (b) b.addEventListener("click", function () { input.value = r.name; render(); if (out.scrollIntoView) out.scrollIntoView({behavior: motion, block: "nearest"}); });
    }
    var t = here.querySelector('[data-tp="test"]');
    if (t) t.addEventListener("click", toTest);
  });
})();

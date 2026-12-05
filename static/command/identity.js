/* Quantum Aether identity: bidi isolation for mixed Arabic/Latin fragments (2026-12-05).
   Wraps Latin/number runs of the sidebar, brand and breadcrumb in <bdi dir="ltr"> so they keep their own order,
   and splits the brand into a deliberate two-line lockup. Never removes or replaces a node React owns:
   the original text node is kept (shortened to its leading text) and the new nodes are inserted after it. */
(function () {
  "use strict";
  var AR = /[\u0600-\u06FF]/;
  var RUN = /[A-Za-z0-9\u20AC$][A-Za-z0-9\u20AC$ .\/()\-+%:_]*/g;
  var TARGETS = [
    "aside nav a", "aside nav button:not(.nav-group-toggle)", "aside .nav-group-toggle span",
    "aside .sidefoot a", "aside .sidefoot span", "header .crumb", ".service-content"
  ].join(",");
  var SKIP_TAGS = { BDI: 1, SVG: 1, SCRIPT: 1, STYLE: 1, PRE: 1, CODE: 1, KBD: 1, SAMP: 1, TEXTAREA: 1, SELECT: 1, OPTION: 1, NOSCRIPT: 1, TITLE: 1 };
  var PRICE = /^\s*\d[\d.,]*\s*\u20AC\s*$|^\s*\u20AC\s*\d[\d.,]*\s*$/;

  function skip(node) {
    for (var p = node.parentNode; p; p = p.parentNode) {
      if (p.nodeType !== 1) continue;
      var t = p.tagName;
      if (SKIP_TAGS[t] || (t === "BUTTON" && p.classList.contains("hamb"))) return true;
      if (p.hasAttribute && p.hasAttribute("dir") && p.getAttribute("dir") === "ltr") return true;
      if (p.id === "command-sidebar" || t === "HEADER" || p.classList.contains("service-content")) break;
    }
    return false;
  }
  function wrapRuns(textNode) {
    var text = textNode.nodeValue;
    if (!AR.test(text) || skip(textNode)) return;
    var parts = [], last = 0, m;
    RUN.lastIndex = 0;
    while ((m = RUN.exec(text))) {
      var run = m[0].replace(/[\s.:_\-+\/]+$/, ""), start = m.index;
      if (!run) continue;
      /* keep brackets balanced inside one isolate: "(Quantum Aether)" must not be split across two directions */
      var o = (run.match(/\(/g) || []).length, c = (run.match(/\)/g) || []).length;
      if (c > o && start > last && text.charAt(start - 1) === "(") { run = "(" + run; start -= 1; o += 1; }
      while (c > o && run.charAt(run.length - 1) === ")") { run = run.slice(0, -1).replace(/\s+$/, ""); c -= 1; }
      if (o > c && text.charAt(start + run.length) === ")") { run += ")"; c += 1; }
      if (o > c) { var ix = run.lastIndexOf("("); if (ix > 0) run = run.slice(0, ix).replace(/[\s.:_\-+\/]+$/, ""); }
      parts.push({ pre: text.slice(last, start), run: run });
      last = start + run.length;
      RUN.lastIndex = last;
    }
    if (!parts.length) return;
    var parent = textNode.parentNode, ref = textNode.nextSibling;
    /* flex/grid parents would turn every fragment into its own item: keep the text in ONE inline wrapper (server-rendered pages only) */
    var disp = parent.nodeType === 1 ? getComputedStyle(parent).display : "";
    if (/flex|grid/.test(disp)) {
      if (parent.closest && parent.closest("#command-root")) return;
      var wrap = document.createElement("span");
      wrap.className = "qa-bidi-wrap";
      parent.insertBefore(wrap, textNode);
      wrap.appendChild(textNode);
      parent = wrap; ref = null;
    }
    textNode.nodeValue = parts[0].pre;
    parts.forEach(function (p, i) {
      if (i > 0) parent.insertBefore(document.createTextNode(p.pre), ref);
      var b = document.createElement("bdi");
      b.setAttribute("dir", "ltr");
      b.className = "qa-bdi" + (PRICE.test(p.run) ? " qa-price" : "");
      b.textContent = p.run;
      parent.insertBefore(b, ref);
    });
    var tail = text.slice(last);
    if (tail) parent.insertBefore(document.createTextNode(tail), ref);
  }
  function walk(el) {
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null), n, list = [];
    while ((n = w.nextNode())) list.push(n);
    list.forEach(wrapRuns);
  }
  /* "الأثير الكمومي · Quantum Aether" -> two deliberate lines (Arabic name / Latin name) */
  function brand() {
    document.querySelectorAll(".brand>span").forEach(function (span) {
      if (span.querySelector(".qa-brand-ar")) return;
      var tn = null;
      for (var c = span.firstChild; c; c = c.nextSibling) if (c.nodeType === 3 && c.nodeValue.trim()) { tn = c; break; }
      if (!tn) return;
      var t = tn.nodeValue, i = t.indexOf("\u00B7");
      if (i < 0 || !AR.test(t.slice(0, i)) || !/[A-Za-z]/.test(t.slice(i))) return;
      var ref = tn.nextSibling, ar = t.slice(0, i).trim(), en = t.slice(i + 1).trim();
      tn.nodeValue = "";
      var a = document.createElement("bdi"); a.className = "qa-brand-ar"; a.textContent = ar;
      var s = document.createElement("span"); s.className = "qa-brand-sep"; s.setAttribute("aria-hidden", "true"); s.textContent = " \u00B7 ";
      var e = document.createElement("bdi"); e.className = "qa-brand-en"; e.setAttribute("dir", "ltr"); e.textContent = en;
      span.insertBefore(a, ref); span.insertBefore(s, ref); span.insertBefore(e, ref);
    });
  }
  function run() {
    brand();
    document.querySelectorAll(TARGETS).forEach(walk);
  }
  var queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    (window.requestAnimationFrame || setTimeout)(function () { queued = false; run(); });
  }
  function boot() {
    run();
    var root = document.getElementById("command-root") || document.body;
    new MutationObserver(schedule).observe(root, { childList: true, subtree: true });
    new MutationObserver(schedule).observe(document.documentElement, { attributes: true, attributeFilter: ["dir", "lang"] });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();

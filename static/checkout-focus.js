// Checkout focus (2026-12-05): while the subscribe/checkout block or the scan-result CTAs are on screen, the floating
// Madar orb and the sticky "Ask agent" pill step aside so they never cover the consent box, the CTA or PayPal buttons.
// Pure presentation: the voice call (if any) keeps running; a docked (user-moved) orb is left alone.
(function () {
  if (!("IntersectionObserver" in window)) return;
  var css = "html.qa-checkout-focus #qav-fab:not([data-docked]){opacity:0!important;pointer-events:none!important;" +
    "transform:translateY(28px)!important;transition:opacity .2s,transform .2s}" +
    "html.qa-checkout-focus #ask-agent.qa-agent-search{position:static!important}";
  var st = document.createElement("style");
  st.textContent = css;
  document.head.appendChild(st);
  var targets = document.querySelectorAll("#subscribe .company-form, #subscribe .sub-pay-box, .scan-conv-banner, .scan-next-actions");
  if (!targets.length) return;
  var visible = new Set();
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) visible.add(e.target); else visible.delete(e.target); });
    document.documentElement.classList.toggle("qa-checkout-focus", visible.size > 0);
  }, { threshold: 0.01 });
  Array.prototype.forEach.call(targets, function (t) { io.observe(t); });
})();

/* Crypto check home banner (crypto-check branch, private copy): show the banner matching <html lang>. No layout writes elsewhere. */
(function () {
  function sync() {
    var cur = document.documentElement.lang === "ar" ? "ar" : "en";
    document.querySelectorAll("[data-qa-crypto-banner]").forEach(function (b) { b.hidden = b.getAttribute("data-lang") !== cur; });
  }
  new MutationObserver(sync).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  sync();
})();

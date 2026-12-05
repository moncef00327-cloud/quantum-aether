// Subdomain teaser on the free result page (2026-12-05): starts automatically (async), shows COUNTS only, never names.
// A cached result (last 24 h) appears immediately; otherwise the server runs one capped CT discovery (max 200 names,
// TLS handshake on port 443 only) and the line is filled in when it is ready.
(function () {
  var box = document.getElementById("discovery");
  if (!box) return;
  var api = box.dataset.api, msg = JSON.parse(box.dataset.msg), cta = box.dataset.cta || "";
  var grade = box.dataset.grade || "", mainPq = box.dataset.mainPq === "1", max = box.dataset.max || "200";
  var retry = box.querySelector(".disc-start"), teaser = box.querySelector(".disc-teaser");
  var request = box.querySelector(".disc-request"), tries = 0;
  function fill(text, d) {
    return text.replace(/\{(\w+)\}/g, function (_, k) { return d[k] === undefined || d[k] === null ? "" : d[k]; });
  }
  function say(text, link) {
    teaser.textContent = text;
    if (link && cta) {
      var a = document.createElement("a");
      a.href = cta; a.textContent = link; a.setAttribute("data-ev", "monitoring_cta");
      teaser.appendChild(document.createTextNode(" ")); teaser.appendChild(a);
    }
  }
  function teaserText(d) {
    var data = { grade: grade, responding: d.responding, not_pq: d.not_pq, pq: d.pq, unknown: d.unknown, base: d.base, max: max };
    var text;
    if (!d.not_pq) text = fill(msg.clean, data);
    else if (grade === "?") text = fill(msg.plain, data);
    else text = fill(mainPq ? msg.but : msg.and, data);
    if (d.names && d.names > Number(max)) text += fill(msg.capped, data);
    return text;
  }
  function show(d) {
    if (d.status === "EXCLUDED") { box.hidden = true; return; }
    if (d.state === "rate_limited" || d.state === "busy") { say(msg[d.state]); retry.hidden = false; return; }
    if (d.status === "RUNNING") {
      say(msg.running); retry.hidden = true;
      if (++tries < 40) setTimeout(poll, 3000); else { say(msg.failed); retry.hidden = false; }
      return;
    }
    if (d.status === "FAILED") { say(msg.failed); retry.hidden = false; return; }
    if (d.status === "DONE") {
      retry.hidden = true;
      if (!d.responding) { say(fill(msg.none, d)); return; }
      say(teaserText(d));  // no inline monitoring link: one top + one bottom CTA on the page
      request.hidden = false;
    }
  }
  function fail() { say(msg.failed); retry.hidden = false; }
  function poll() {
    fetch(api, { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(show).catch(fail);
  }
  function start() {
    retry.hidden = true; tries = 0; say(msg.running);
    fetch(api, { method: "POST", credentials: "same-origin" }).then(function (r) { return r.json(); }).then(show).catch(fail);
  }
  retry.addEventListener("click", start);
  // First look: a fresh cached result is shown at once; a missing or stale one starts automatically.
  // A recent FAILED run is not retried automatically (the button does that).
  fetch(api, { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (d) {
    if (d.status === "DONE" && d.fresh) return show(d);
    if (d.status === "RUNNING" || d.status === "EXCLUDED" || d.status === "FAILED") return show(d);
    start();
  }).catch(fail);
})();

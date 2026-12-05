/* Floating crypto-coin bubbles for the home crypto banner (crypto-check branch, private copy).
   Vanilla JS, DOM + transforms, no libraries. Lives only inside .qa-crypto-banner__chamber (a fixed-size box in the
   banner), so it never covers the scan box, protocol chips, text or buttons and causes no layout shift.
   Capped at 12 bubbles (8 on screens under 600px). Pauses when the tab is hidden or the banner is off-screen.
   prefers-reduced-motion: keeps the static coin row and does nothing. */
(function () {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "ltc"];
  var SVGNS = "http://www.w3.org/2000/svg";

  function Chamber(el) {
    this.el = el; this.bubbles = []; this.running = false; this.visible = false; this.last = 0; this.t = 0;
    this.measure();
    var n = window.innerWidth < 600 ? 8 : 12;
    for (var i = 0; i < n; i++) this.bubbles.push(this.make(COINS[i % COINS.length], true));
    el.classList.add("is-live");
    var self = this;
    this.tick = function (ts) { self.step(ts); };
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (es) { self.visible = es[0].isIntersecting; self.update(); }).observe(el);
    } else { this.visible = true; }
    document.addEventListener("visibilitychange", function () { self.update(); });
    window.addEventListener("resize", function () { self.measure(); });
    this.update();
  }
  Chamber.prototype.measure = function () { this.w = this.el.clientWidth || 300; this.h = this.el.clientHeight || 120; };
  Chamber.prototype.make = function (coin, initial) {
    var d = document.createElement("span"); d.className = "qa-crypto-bubble";
    var s = document.createElementNS(SVGNS, "svg"); s.setAttribute("viewBox", "0 0 32 32");
    var u = document.createElementNS(SVGNS, "use"); u.setAttribute("href", "#qa-coin-" + coin); s.appendChild(u); d.appendChild(s);
    var b = { el: d, r: 0, x: 0, y: 0, vx: 0, vy: 0, speed: 0, phase: Math.random() * 6.28, freq: .6 + Math.random() * .7, wob: 0, popped: false };
    this.spawn(b, initial);
    var self = this;
    d.addEventListener("pointerenter", function (e) { self.nudge(b, e); });
    d.addEventListener("pointerdown", function (e) { e.preventDefault(); self.pop(b); });
    this.el.appendChild(d);
    return b;
  };
  Chamber.prototype.spawn = function (b, initial) {
    b.r = (this.w < 360 ? 13 : 15) + Math.random() * (this.w < 360 ? 7 : 10);
    b.el.style.width = b.el.style.height = (2 * b.r) + "px";
    b.x = b.r + Math.random() * Math.max(1, this.w - 2 * b.r);
    b.y = initial ? b.r + Math.random() * (this.h + 2 * b.r) : this.h + b.r + Math.random() * 30;
    b.speed = 16 + Math.random() * 22; b.vx = 0; b.vy = -b.speed; b.wob = 0; b.popped = false;
    b.el.classList.remove("is-popped");
  };
  Chamber.prototype.nudge = function (b, e) {
    var rect = this.el.getBoundingClientRect();
    var dx = b.x - (e.clientX - rect.left), dy = b.y - (e.clientY - rect.top), m = Math.sqrt(dx * dx + dy * dy) || 1;
    b.vx += dx / m * 45; b.vy += dy / m * 30; b.wob = 1;
  };
  Chamber.prototype.pop = function (b) {
    if (b.popped) return;
    b.popped = true; b.el.classList.add("is-popped");
    for (var i = 0; i < 8; i++) {
      var a = i / 8 * 6.283, sp = document.createElement("span"); sp.className = "qa-crypto-spark";
      sp.style.setProperty("--x0", (b.x - 3) + "px"); sp.style.setProperty("--y0", (b.y - 3) + "px");
      sp.style.setProperty("--x1", (b.x - 3 + Math.cos(a) * (b.r + 14)) + "px"); sp.style.setProperty("--y1", (b.y - 3 + Math.sin(a) * (b.r + 14)) + "px");
      this.el.appendChild(sp);
      setTimeout(function (n) { return function () { n.remove(); }; }(sp), 600);
    }
    var self = this; setTimeout(function () { self.spawn(b, false); }, 700);
  };
  Chamber.prototype.update = function () {
    var on = this.visible && !document.hidden;
    if (on && !this.running) { this.running = true; this.last = 0; requestAnimationFrame(this.tick); }
    else if (!on) { this.running = false; }
  };
  Chamber.prototype.step = function (ts) {
    if (!this.running) return;
    var dt = this.last ? Math.min(.05, (ts - this.last) / 1000) : 0; this.last = ts; this.t += dt;
    var bs = this.bubbles, i, j, b, c;
    for (i = 0; i < bs.length; i++) {
      b = bs[i]; if (b.popped) continue;
      b.vx += Math.sin(this.t * b.freq + b.phase) * 14 * dt;      /* side-to-side drift */
      b.vy += (-b.speed - b.vy) * 1.6 * dt;                         /* buoyancy toward terminal rise speed */
      b.vx *= (1 - 1.2 * dt);                                       /* water drag */
      b.x += b.vx * dt; b.y += b.vy * dt;
      if (b.x < b.r) { b.x = b.r; b.vx = Math.abs(b.vx) * .5; }
      if (b.x > this.w - b.r) { b.x = this.w - b.r; b.vx = -Math.abs(b.vx) * .5; }
      if (b.y < -b.r) this.spawn(b, false);
      b.wob = Math.max(0, b.wob - dt * 1.6);
    }
    for (i = 0; i < bs.length; i++) for (j = i + 1; j < bs.length; j++) {   /* soft collisions */
      b = bs[i]; c = bs[j]; if (b.popped || c.popped) continue;
      var dx = c.x - b.x, dy = c.y - b.y, min = b.r + c.r, d2 = dx * dx + dy * dy;
      if (d2 < min * min && d2 > .01) {
        var d = Math.sqrt(d2), nx = dx / d, ny = dy / d, push = (min - d) * .5;
        b.x -= nx * push; b.y -= ny * push; c.x += nx * push; c.y += ny * push;
        var rv = (c.vx - b.vx) * nx + (c.vy - b.vy) * ny;
        if (rv < 0) { var k = rv * .6; b.vx += nx * k; b.vy += ny * k; c.vx -= nx * k; c.vy -= ny * k; }
      }
    }
    for (i = 0; i < bs.length; i++) {
      b = bs[i]; if (b.popped) continue;
      var s = 1 + Math.sin(this.t * 18) * .08 * b.wob;
      b.el.style.transform = "translate(" + (b.x - b.r).toFixed(1) + "px," + (b.y - b.r).toFixed(1) + "px) scale(" + s.toFixed(3) + "," + (2 - s).toFixed(3) + ")";
    }
    requestAnimationFrame(this.tick);
  };

  function init() {
    document.querySelectorAll("[data-qa-crypto-bubbles]").forEach(function (el) {
      if (el.__qaBubbles) return;
      if (el.offsetParent === null) {            /* hidden language copy: start when it becomes visible */
        var mo = new MutationObserver(function () { if (el.offsetParent !== null) { mo.disconnect(); el.__qaBubbles = new Chamber(el); } });
        mo.observe(el.closest("[data-qa-crypto-banner]"), { attributes: true, attributeFilter: ["hidden"] });
        var host = el.closest("[data-qa-command-compliance]"); if (host) mo.observe(host, { attributes: true, attributeFilter: ["hidden"] });
        return;
      }
      el.__qaBubbles = new Chamber(el);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

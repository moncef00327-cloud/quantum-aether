(function () {
  var commandSearch = document.querySelector("[data-qa-command-search]");
  var commandCompliance = document.querySelector("[data-qa-command-compliance]");
  var commandFooter = document.querySelector("[data-qa-command-footer]");
  var advisoryDismissKey = "qa_adv_p256_2027_dismissed";
  var advisoryDismissed = false;
  try {
    advisoryDismissed = window.sessionStorage && window.sessionStorage.getItem(advisoryDismissKey) === "1";
  } catch (e) {}
  if (commandSearch || commandCompliance || commandFooter) {
    var commandRoot = document.getElementById("command-root");
    var syncCommandSearch = function () {
      var curLang = document.documentElement.lang === "ar" ? "ar" : "en";
      var target = (commandRoot && commandRoot.querySelector("#workspace-content > .content")) || document.querySelector("#workspace-content > .content");
      var hero = target && target.querySelector(":scope > .qa-hero-modular-glass");
      var onOverview = Boolean(hero);
      if (commandSearch) {
        if (target && target.firstElementChild !== commandSearch) {
          target.prepend(commandSearch);
        }
        /* Advisory bar + Ask-agent pill stay on every home-app route (overview, scanner, monitoring, ...). */
        commandSearch.hidden = !target;
        commandSearch.querySelectorAll("[data-qa-advisory-bar]").forEach(function (adv) {
          adv.hidden = advisoryDismissed || adv.getAttribute("data-lang") !== curLang;
        });
        commandSearch.querySelectorAll("[data-qa-agent-bar]").forEach(function (bar) {
          bar.hidden = bar.getAttribute("data-lang") !== curLang;
        });
      }
      if (commandCompliance) {
        if (hero && commandCompliance.previousElementSibling !== hero) {
          hero.insertAdjacentElement("afterend", commandCompliance);
        }
        commandCompliance.hidden = !onOverview;
        commandCompliance.querySelectorAll("[data-qa-compliance-lang]").forEach(function (el) {
          el.hidden = el.getAttribute("data-qa-compliance-lang") !== curLang;
        });
        commandCompliance.querySelectorAll("[data-qa-home-trial]").forEach(function (el) {
          el.hidden = el.getAttribute("data-qa-home-trial") !== curLang;
        });
      }
      if (commandFooter) {
        if (target && commandFooter.parentNode !== target) {
          target.appendChild(commandFooter);
        }
        commandFooter.querySelectorAll("[data-qa-footer-bar]").forEach(function (ft) {
          ft.hidden = ft.getAttribute("data-lang") !== curLang;
        });
      }
    };
    document.querySelectorAll("[data-qa-advisory-close]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        advisoryDismissed = true;
        try {
          if (window.sessionStorage) window.sessionStorage.setItem(advisoryDismissKey, "1");
        } catch (e) {}
        document.querySelectorAll("[data-qa-advisory-bar]").forEach(function (adv) {
          adv.hidden = true;
        });
      });
    });
    var observer = new MutationObserver(syncCommandSearch);
    if (commandRoot) observer.observe(commandRoot, { childList: true, subtree: true });
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
    syncCommandSearch();
  }

  document.querySelectorAll("[data-qa-agent-bar]").forEach(initSearch);

  function initSearch(bar) {
    var disclosure = bar.querySelector("[data-qa-agent-disclosure]");
    var form = bar.querySelector("[data-qa-agent-form]");
    var input = bar.querySelector("[data-qa-input]");
    if (!form || !input) return;
    var submitBtn = bar.querySelector("[data-qa-submit]");
    var suggestions = bar.querySelector("[data-qa-suggestions]");
    var panel = bar.querySelector("[data-qa-panel]");
    var answerEl = bar.querySelector("[data-qa-answer]");
    var pointsEl = bar.querySelector("[data-qa-points]");
    var codeWrap = bar.querySelector("[data-qa-code-wrap]");
    var codeLabel = bar.querySelector("[data-qa-code-label]");
    var codeEl = bar.querySelector("[data-qa-code]");
    var copyBtn = bar.querySelector("[data-qa-copy]");
    var actionsEl = bar.querySelector("[data-qa-actions]");
    var metaEl = bar.querySelector("[data-qa-meta]");
    var closeBtn = bar.querySelector("[data-qa-close]");

    var lang = bar.getAttribute("data-lang") || "en";
    var endpoint = bar.getAttribute("data-endpoint") || "/a2a";
    var contactHref = bar.getAttribute("data-contact") || "mailto:info@ather-quantum.com";
    var activeRequest = null;
    var reqSeq = 0;

    var L = {
      ar: {
        thinking: "جارٍ البحث والاستعلام من وكيل A2A...",
        scanning: "جارٍ فحص النطاق مباشرة (قد يستغرق بضع ثوانٍ)...",
        error: "تعذّر الاتصال بوكيل A2A حالياً. حاول مرة أخرى بعد لحظة.",
        copied: "تم النسخ ✓",
        copy: "نسخ",
        scanNow: "فحص مباشر الآن",
        contact: "إرسال استفسار مباشر للفريق",
        ask: "اسأل",
        metaPrefix: "A2A 0.3.0 · معرّف الرد",
      },
      de: {
        thinking: "A2A-Assistent sucht die Antwort...",
        scanning: "Live-TLS-Prüfung läuft (einige Sekunden)...",
        error: "Verbindung zum A2A-Assistenten fehlgeschlagen. Bitte erneut versuchen.",
        copied: "Kopiert ✓",
        copy: "Kopieren",
        scanNow: "Jetzt live prüfen",
        contact: "Direkt an das Team schreiben",
        ask: "Fragen",
        metaPrefix: "A2A 0.3.0 · Antwort-ID",
      },
      en: {
        thinking: "Querying the Quantum Aether A2A agent...",
        scanning: "Running live TLS scan (a few seconds)...",
        error: "Could not reach the A2A agent right now. Please try again.",
        copied: "Copied ✓",
        copy: "Copy",
        scanNow: "Run live scan now",
        contact: "Email our team",
        ask: "Ask",
        metaPrefix: "A2A 0.3.0 · Reply ID",
      },
    }[lang] || {
      thinking: "Querying the Quantum Aether A2A agent...",
      scanning: "Running live TLS scan (a few seconds)...",
      error: "Could not reach the A2A agent right now. Please try again.",
      copied: "Copied ✓",
      copy: "Copy",
      scanNow: "Run live scan now",
      contact: "Email our team",
      ask: "Ask",
      metaPrefix: "A2A 0.3.0 · Reply ID",
    };

    function clearEl(el) {
      while (el.firstChild) el.removeChild(el.firstChild);
    }

    function showLoading(isScan) {
      panel.hidden = false;
      answerEl.textContent = isScan ? L.scanning : L.thinking;
      pointsEl.hidden = true;
      clearEl(pointsEl);
      codeWrap.hidden = true;
      actionsEl.hidden = true;
      clearEl(actionsEl);
      metaEl.textContent = "";
    }

    function addActionLink(label, url, primary) {
      if (!url || (!url.startsWith("/") && !url.startsWith("https://") && !url.startsWith("http://") && !url.startsWith("mailto:"))) {
        return;
      }
      var a = document.createElement("a");
      a.className = "qa-agent-action" + (primary ? " is-primary" : "");
      a.href = url;
      a.textContent = label;
      actionsEl.appendChild(a);
    }

    function addActionButton(label, onClick, primary) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "qa-agent-action" + (primary ? " is-primary" : "");
      btn.textContent = label;
      btn.addEventListener("click", onClick);
      actionsEl.appendChild(btn);
    }

    function renderReply(result, askedText) {
      var parts = (result && Array.isArray(result.parts)) ? result.parts : [];
      var textPart = parts.find(function (p) { return p && p.kind === "text"; });
      var dataPart = parts.find(function (p) { return p && p.kind === "data"; });
      var data = (dataPart && dataPart.data && typeof dataPart.data === "object") ? dataPart.data : {};

      answerEl.textContent = (textPart && textPart.text) ? textPart.text : L.error;

      clearEl(pointsEl);
      if (Array.isArray(data.points) && data.points.length) {
        data.points.forEach(function (pt) {
          var li = document.createElement("li");
          li.textContent = String(pt);
          pointsEl.appendChild(li);
        });
        pointsEl.hidden = false;
      } else {
        pointsEl.hidden = true;
      }

      if (data.code && typeof data.code === "string") {
        codeLabel.textContent = data.code_label || "TLS Config";
        codeEl.textContent = data.code;
        copyBtn.textContent = L.copy;
        codeWrap.hidden = false;
      } else {
        codeWrap.hidden = true;
      }

      clearEl(actionsEl);
      var actions = Array.isArray(data.actions) ? data.actions : [];
      actions.forEach(function (act, idx) {
        if (!act || !act.label) return;
        if (act.scan_domain) {
          addActionButton(act.label, function () {
            queryAgent("scan " + act.scan_domain, { skill: "tls-scan", domain: act.scan_domain, lang: lang, ui: "top-search" }, true);
          }, idx === 0);
        } else if (act.prompt) {
          addActionButton(act.label, function () {
            input.value = act.prompt;
            queryAgent(act.prompt, { lang: lang, ui: "top-search" }, false);
          }, false);
        } else if (act.url) {
          addActionLink(act.label, act.url, idx === 0);
        }
      });

      if (data.state === "not_scanned" && data.domain && !actions.some(function (a) { return a && a.scan_domain; })) {
        addActionButton(L.scanNow + " (" + data.domain + ")", function () {
          queryAgent("scan " + data.domain, { skill: "tls-scan", domain: data.domain, lang: lang, ui: "top-search" }, true);
        }, true);
      }

      if (data.scan_id && !actions.some(function (a) { return a && a.url && a.url.indexOf("/scan/") !== -1; })) {
        addActionLink(lang === "ar" ? "فتح تقرير الفحص ↗" : (lang === "de" ? "Prüfbericht öffnen ↗" : "Open scan report ↗"), "/scan/" + encodeURIComponent(data.scan_id) + "?lang=" + encodeURIComponent(lang), true);
      } else if (data.verification_url && !actions.length) {
        addActionLink(lang === "ar" ? "صفحة التحقق ↗" : (lang === "de" ? "Verifizierungsseite ↗" : "Verification page ↗"), data.verification_url, true);
      }

      if (data.allow_contact) {
        var subj = encodeURIComponent("Quantum Aether Inquiry: " + (askedText || "").slice(0, 80));
        addActionLink(L.contact, contactHref + "?subject=" + subj, false);
      }

      actionsEl.hidden = actionsEl.childNodes.length === 0;

      var tid = result && result.messageId ? String(result.messageId).slice(0, 12) : "";
      metaEl.textContent = L.metaPrefix + (tid ? " · " + tid : "");
    }

    function queryAgent(text, extraData, isScan) {
      var clean = String(text || "").trim();
      if (!clean || activeRequest) return;
      var controller = new AbortController();
      activeRequest = controller;
      var timeout = setTimeout(function () { controller.abort(); }, 55000);
      reqSeq += 1;
      submitBtn.disabled = true;
      showLoading(Boolean(isScan));

      var payloadData = Object.assign({ lang: lang, ui: "top-search" }, extraData || {});
      var body = {
        jsonrpc: "2.0",
        id: "web-" + reqSeq,
        method: "message/send",
        params: {
          message: {
            role: "user",
            messageId: "ui-" + Date.now() + "-" + reqSeq,
            parts: [
              { kind: "text", text: clean },
              { kind: "data", data: payloadData },
            ],
          },
        },
      };

      fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(body),
        signal: controller.signal,
      })
        .then(function (r) {
          if (!r.ok) throw new Error("Search HTTP " + r.status);
          return r.json();
        })
        .then(function (json) {
          if (activeRequest !== controller) return;
          if (json && json.result) {
            renderReply(json.result, clean);
          } else {
            answerEl.textContent = L.error;
          }
        })
        .catch(function () {
          if (activeRequest === controller) answerEl.textContent = L.error;
        })
        .finally(function () {
          clearTimeout(timeout);
          if (activeRequest !== controller) return;
          activeRequest = null;
          submitBtn.disabled = false;
        });
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      queryAgent(input.value, null, false);
    });

    bar.querySelectorAll("[data-qa-prompt]").forEach(function (chip) {
      chip.addEventListener("click", function () {
        if (activeRequest) return;
        var prompt = chip.getAttribute("data-qa-prompt") || "";
        input.value = prompt;
        suggestions.open = false;
        input.focus({ preventScroll: true });
        queryAgent(prompt, null, false);
      });
    });

    function closePanel() {
      if (activeRequest) {
        activeRequest.abort();
        activeRequest = null;
        submitBtn.disabled = false;
      }
      panel.hidden = true;
      input.focus();
    }

    closeBtn.addEventListener("click", closePanel);

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        if (!navigator.clipboard || !codeEl.textContent) return;
        navigator.clipboard.writeText(codeEl.textContent).then(function () {
          copyBtn.textContent = L.copied;
          setTimeout(function () { copyBtn.textContent = L.copy; }, 1600);
        }).catch(function () {});
      });
    }

    if (disclosure) {
      disclosure.addEventListener("toggle", function () {
        if (disclosure.open) {
          setTimeout(function () { input.focus({ preventScroll: true }); }, 20);
        }
      });
    }

    document.addEventListener("keydown", function (e) {
      if (e.defaultPrevented || bar.closest("[hidden], [inert]")) return;
      if (e.key === "Escape" && bar.contains(document.activeElement)) {
        if (!panel.hidden) {
          closePanel();
        } else if (disclosure && disclosure.open) {
          disclosure.open = false;
        }
      } else if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey) && !e.altKey && !e.shiftKey) {
        /* Cmd/Ctrl+K opens the Ask-agent field from anywhere (same as "/") */
        e.preventDefault();
        if (disclosure && !disclosure.open) disclosure.open = true;
        input.focus();
        try { bar.scrollIntoView({ block: "nearest" }); } catch (err) {}
      } else if (e.key === "/" && !e.ctrlKey && !e.metaKey && !e.altKey) {
        var tag = (document.activeElement && document.activeElement.tagName || "").toLowerCase();
        if (tag !== "input" && tag !== "textarea" && tag !== "select" && !(document.activeElement && document.activeElement.isContentEditable)) {
          e.preventDefault();
          if (disclosure && !disclosure.open) disclosure.open = true;
          input.focus();
        }
      }
    });
  }

  /* Sidebar "Ask agent / A2A" item: one click = one state change, on every page that has the pill. */
  (function () {
    var ID = "ask-agent";
    var SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9L12 3z"></path></svg>';
    function label() { return document.documentElement.lang === "ar" ? "اسأل الوكيل" : "Ask agent"; }
    function ensureItem() {
      var nav = document.getElementById("workspace-nav");
      if (!nav || nav.querySelector("[data-qa-ask-agent-nav]")) return;
      var a = document.createElement("a");
      a.setAttribute("data-qa-ask-agent-nav", "");
      a.className = "qa-ask-agent-nav";
      a.href = "#" + ID;
      a.innerHTML = SVG + label() + ' <span dir="ltr">A2A</span>';
      var chrome = nav.querySelector(".nav-chrome-p256");
      if (chrome) chrome.parentNode.insertBefore(a, chrome);
      else nav.appendChild(a);
    }
    var internal = false;
    function openAgent() {
      var sec = document.getElementById(ID);
      if (!sec) return;
      sec.classList.add("is-opened-from-nav");
      var d = sec.querySelector("details");
      if (d && !d.open) d.open = true;
      var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      try { sec.scrollIntoView({ block: "nearest", behavior: reduce ? "auto" : "smooth" }); } catch (e) {}
      var input = sec.querySelector("input,textarea");
      if (input) try { input.focus({ preventScroll: true }); } catch (e) {}
      var close = document.querySelector("aside .close");
      if (close && window.innerWidth <= 850) close.click();
    }
    function closeAgent() {
      var sec = document.getElementById(ID);
      if (!sec) return;
      var d = sec.querySelector("details");
      if (d && d.open) d.open = false;
      sec.classList.remove("is-opened-from-nav");
      var close = document.querySelector("aside .close");
      if (close && window.innerWidth <= 850) close.click();
    }
    function isOpen() {
      var sec = document.getElementById(ID), d = sec && sec.querySelector("details");
      return !!(d && d.open);
    }
    function boot() {
      ensureItem();
      if (location.hash === "#" + ID) openAgent();
    }
    document.addEventListener("click", function (e) {
      var a = e.target.closest("[data-qa-ask-agent-nav]");
      if (!a || !document.getElementById(ID)) return;
      e.preventDefault();
      internal = true;
      if (isOpen()) closeAgent();
      else {
        if (history.replaceState) history.replaceState(null, "", "#" + ID);
        openAgent();
      }
      setTimeout(function () { internal = false; }, 0);
    });
    window.addEventListener("hashchange", function () {
      if (!internal && location.hash === "#" + ID && !isOpen()) openAgent();
    });
    boot();
    document.addEventListener("DOMContentLoaded", boot);
    var root = document.getElementById("command-root") || document.body;
    new MutationObserver(ensureItem).observe(root, { childList: true, subtree: true });
  })();
})();

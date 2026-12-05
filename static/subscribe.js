// Monitoring subscription: unified plan selector + company billing form + PayPal subscribe button for the chosen plan.
// On /monitoring, [data-plan-choice] selects one active plan and only displays that plan's checkout button once billing
// is complete; it also keeps the SEPA/invoice mailto link prefilled with the selected plan, price and domain.
// On the trial dashboard (data-token, no [data-plan-choice]), existing multi-button behavior is preserved.
(function () {
  var form = document.getElementById("sub-company-form");
  var message = document.getElementById("sub-message");
  var subSection = document.getElementById("subscribe");
  var token = subSection ? (subSection.dataset.token || "") : "";
  var variant = subSection ? (subSection.dataset.variant || "") : "";
  var choices = subSection ? Array.prototype.slice.call(subSection.querySelectorAll("[data-plan-choice]")) : [];
  var hasPlanSelector = choices.length > 0;
  var summaryEl = document.getElementById("sub-selected-summary");
  var lockedHint = document.getElementById("sub-pay-locked");
  var selectedPlan = "starter";
  var formReady = false;

  if (hasPlanSelector) {
    choices.forEach(function (btn) {
      if (btn.getAttribute("aria-checked") === "true") {
        selectedPlan = btn.getAttribute("data-plan-choice") || selectedPlan;
      }
    });
  }

  function currentChoice() {
    for (var i = 0; i < choices.length; i++) {
      if (choices[i].getAttribute("data-plan-choice") === selectedPlan) return choices[i];
    }
    return choices[0] || null;
  }

  function fieldVal(name) {
    if (!form) return "";
    var el = form.querySelector('[name="' + name + '"]');
    return el ? String(el.value || "").trim() : "";
  }

  function syncPlanUI() {
    if (!hasPlanSelector) return;
    var activeBtn = currentChoice();
    var planName = activeBtn ? (activeBtn.getAttribute("data-plan-name") || selectedPlan) : selectedPlan;
    var price = activeBtn ? (activeBtn.getAttribute("data-price") || "") : "";
    var domains = activeBtn ? (activeBtn.getAttribute("data-domains") || "") : "";
    var dom = fieldVal("domain") || (subSection ? (subSection.dataset.domain || "") : "");
    var org = fieldVal("org");
    var email = fieldVal("email");

    choices.forEach(function (btn) {
      var active = btn.getAttribute("data-plan-choice") === selectedPlan;
      btn.classList.toggle("is-plan-selected", active);
      btn.setAttribute("aria-checked", active ? "true" : "false");
    });

    if (summaryEl) {
      var prefix = summaryEl.getAttribute("data-prefix") || "Selected plan:";
      var perMonth = summaryEl.getAttribute("data-per-month") || "";
      var domLabel = summaryEl.getAttribute("data-domain-label") || "Domain:";
      summaryEl.textContent = "";
      var strong = document.createElement("strong");
      strong.textContent = prefix + " ";
      summaryEl.appendChild(strong);
      var meta = planName + " (" + price + (perMonth ? " " + perMonth : "") + (domains ? " · " + domains : "") + ")";
      summaryEl.appendChild(document.createTextNode(meta));
      var intro = activeBtn ? (activeBtn.getAttribute("data-intro") || "") : "";
      if (intro) summaryEl.appendChild(document.createTextNode(" — " + intro));
      var introLine = document.querySelector(".sub-intro-line");
      if (introLine && intro) introLine.textContent = intro;
      if (dom) {
        summaryEl.appendChild(document.createTextNode(" — " + domLabel + " "));
        var code = document.createElement("code");
        code.setAttribute("dir", "ltr");
        code.textContent = dom;
        summaryEl.appendChild(code);
      }
    }

    if (subSection) {
      subSection.querySelectorAll("a[data-sepa-mailto]").forEach(function (a) {
        var addr = a.getAttribute("data-base-email") || "sales@ather-quantum.com";
        var subj = "Invoice request — Monitoring " + planName + " (" + price + "/mo)" + (dom ? " — " + dom : "");
        var lines = [
          "Plan: " + planName + " (" + price + "/mo, up to " + domains + " hosts)",
          "Domain: " + (dom || "<your-domain>"),
        ];
        if (org) lines.push("Company: " + org);
        if (email) lines.push("Billing email: " + email);
        a.href = "mailto:" + addr + "?subject=" + encodeURIComponent(subj) + "&body=" + encodeURIComponent(lines.join("\n"));
      });
    }

    syncPayBoxes();
  }

  function syncPayBoxes() {
    document.querySelectorAll(".paypal-sub").forEach(function (box) {
      if (!formReady) {
        box.hidden = true;
      } else if (hasPlanSelector) {
        box.hidden = box.dataset.plan !== selectedPlan;
      } else {
        box.hidden = false;
      }
    });
    if (lockedHint) lockedHint.hidden = formReady;
  }

  if (hasPlanSelector) {
    choices.forEach(function (btn) {
      function pick() {
        var next = btn.getAttribute("data-plan-choice");
        if (!next) return;
        selectedPlan = next;
        syncPlanUI();
      }
      btn.addEventListener("click", pick);
      btn.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); }
      });
    });
    if (form) {
      ["domain", "org", "email"].forEach(function (n) {
        var el = form.querySelector('[name="' + n + '"]');
        if (el) el.addEventListener("input", syncPlanUI);
      });
    }
    syncPlanUI();
  }

  if (!window.paypal || !message || !form || !window.CompanyForm) return;
  var lang = form.dataset.lang || document.documentElement.lang || "en";
  var mounted = false, company;

  function fail(text) { message.textContent = text || message.dataset.msgError; }

  function post(url, body) {
    return fetch(url + "?lang=" + encodeURIComponent(lang), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
    }).then(function (r) {
      return r.json().then(function (d) {
        if (!r.ok) { var text = company.serverMessage(d.error); if (text) fail(text); throw new Error(d.error || "failed"); }
        return d;
      });
    });
  }

  function track(name) { if (window.qaTrackEvent) window.qaTrackEvent(name); }

  function mount() {
    if (mounted) return;
    mounted = true;
    document.querySelectorAll(".paypal-sub").forEach(function (box) {
      var accountId = null;
      var buttons = window.paypal.Buttons({
        // The box sits on a light panel (see .sub-pay-box .paypal-sub) so the black card button stays visible.
        style: { layout: "vertical", color: "gold", shape: "rect", label: "subscribe", tagline: false },
        onClick: function (_data, actions) {
          message.textContent = "";
          if (company.problem()) { company.touch(); return actions.reject(); }
          track("paypal_click");
          track("checkout_started");
          return actions.resolve();
        },
        createSubscription: function (_data, actions) {
          var body = company.payload();
          body.plan = box.dataset.plan;
          body.variant = variant;
          var start = token ? post("/api/monitor/upgrade", Object.assign(body, { token: token }))
                            : post("/api/monitor/signup", body);
          return start.then(function (d) {
            accountId = d.account_id;
            box.dataset.planId = d.plan_id || "";
            return actions.subscription.create({ plan_id: d.plan_id, custom_id: d.account_id });
          });
        },
        onApprove: function (data) {
          track("paypal_approve");
          var body = { account_id: accountId, subscription_id: data.subscriptionID };
          if (token) body.token = token;
          return post("/api/monitor/activate", body)
            .then(function (d) { company.disable(); window.location.assign(d.dashboard_url); })
            .catch(function () { fail(); });
        },
        onCancel: function () { track("paypal_cancel"); },
        onError: function () { track("paypal_error"); if (!message.textContent) fail(); }
      });
      buttons.render(box).then(function () { track("paypal_render"); }, function () { track("paypal_error"); });
    });
  }

  company = window.CompanyForm(form, function (ok) {
    formReady = !!ok;
    if (ok) {
      if (!token && window.qaTrackEvent) window.qaTrackEvent("monitor_billing_ready");
      mount();
    }
    syncPayBoxes();
  });
})();

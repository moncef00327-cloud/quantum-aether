(() => {
  const panels = document.getElementById("crypto-panels");
  if (!panels) return;

  const countdown = document.getElementById("crypto-countdown");
  const refreshButton = document.getElementById("crypto-refresh");
  const toggleButton = document.getElementById("crypto-toggle");
  const status = document.getElementById("crypto-refresh-status");
  const dot = document.getElementById("crypto-live-dot");
  const interval = 15000;
  let nextRefresh = Date.now() + interval;
  let paused = false;
  let updating = false;

  function updateControls() {
    dot.classList.toggle("is-paused", paused || !status.hidden);
    countdown.textContent = updating ? "جارٍ التحديث…" : paused ? "التحديث متوقف مؤقتًا" :
      `تحديث خلال ${Math.max(0, Math.ceil((nextRefresh - Date.now()) / 1000))}ث`;
    toggleButton.textContent = paused ? "استئناف التحديث" : "إيقاف التحديث";
    toggleButton.setAttribute("aria-pressed", String(paused));
    refreshButton.disabled = updating;
  }

  function showCopyButtons(root) {
    if (!navigator.clipboard) return;
    for (const button of root.querySelectorAll("[data-copy-draft]")) button.hidden = false;
  }

  function updatePanels(html) {
    const incoming = new DOMParser().parseFromString(html, "text/html");
    for (const current of panels.children) {
      const replacement = incoming.getElementById(current.id);
      if (!replacement || replacement.innerHTML === current.innerHTML) continue;
      const detailsState = new Map(Array.from(current.querySelectorAll("details[data-refresh-key]"),
        details => [details.dataset.refreshKey, details.open]));
      for (const details of replacement.querySelectorAll("details[data-refresh-key]")) {
        details.open = detailsState.get(details.dataset.refreshKey) || false;
      }
      showCopyButtons(replacement);
      if (!current.contains(document.activeElement) && replacement.innerHTML !== current.innerHTML) {
        current.replaceChildren(...replacement.childNodes);
      }
    }
  }

  async function refresh() {
    if (updating) return;
    updating = true;
    updateControls();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(panels.dataset.feed, {
        credentials: "same-origin", cache: "no-store", signal: controller.signal,
      });
      if (response.status === 401 || response.status === 403) {
        paused = true;
        status.textContent = "انتهت صلاحية الوصول. أعد فتح اللوحة لتسجيل الدخول.";
        status.hidden = false;
        return;
      }
      if (!response.ok) throw new Error("Refresh failed");
      updatePanels(await response.text());
      status.hidden = true;
    } catch (error) {
      status.textContent = "تعذّر تحديث اللوحة. تُعرض آخر بيانات مستلمة.";
      status.hidden = false;
    } finally {
      clearTimeout(timeout);
      updating = false;
      nextRefresh = Date.now() + interval;
      updateControls();
    }
  }

  refreshButton.hidden = toggleButton.hidden = countdown.hidden = false;
  showCopyButtons(panels);
  panels.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy-draft]");
    if (!button || !navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(button.dataset.copyDraft);
      button.textContent = "تم النسخ";
    } catch (error) {
      button.textContent = "تعذّر النسخ";
    }
    setTimeout(() => { button.textContent = "نسخ المسودة"; }, 2000);
  });
  refreshButton.addEventListener("click", refresh);
  toggleButton.addEventListener("click", () => {
    paused = !paused;
    updateControls();
    if (!paused) refresh();
  });
  setInterval(() => {
    if (!paused && !document.hidden && Date.now() >= nextRefresh) refresh();
    else updateControls();
  }, 1000);
  updateControls();
})();

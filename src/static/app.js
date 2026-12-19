(() => {
  "use strict";

  // Uniform Lucide-style SVG icons (stroke-width: 1.75)
  const ICONS = {
    "layout-dashboard": `<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>`,
    "list": `<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>`,
    "compass": `<circle cx="12" cy="12" r="9"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>`,
    "sliders": `<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="2" y1="14" x2="6" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/><line x1="18" y1="16" x2="22" y2="16"/>`,
    "plus": `<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>`,
    "x": `<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>`,
    "chevron-left": `<polyline points="15 18 9 12 15 6"/>`,
    "chevron-right": `<polyline points="9 18 15 12 9 6"/>`,
    "eye": `<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>`,
    "eye-off": `<path d="M17.94 17.94A10.94 10.94 0 0 1 12 19c-6.5 0-10-7-10-7a18.5 18.5 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c6.5 0 10 7 10 7a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/>`,
    "moon": `<path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79Z"/>`,
    "sun": `<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/>`,
    "search": `<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>`,
    "download": `<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>`,
    "trash-2": `<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>`,
    "pencil": `<path d="M17 3a2.83 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/>`,
    "target": `<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>`,
    "shopping-basket": `<path d="M5 11l4-7"/><path d="M19 11l-4-7"/><path d="M2 11h20"/><path d="M3.5 11l1.6 7.4a2 2 0 0 0 2 1.6h9.8a2 2 0 0 0 2-1.6l1.7-7.4"/>`,
    "coffee": `<path d="M17 8h1a4 4 0 1 1 0 8h-1"/><path d="M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Z"/><line x1="6" y1="2" x2="6" y2="4"/><line x1="10" y1="2" x2="10" y2="4"/><line x1="14" y1="2" x2="14" y2="4"/>`,
    "car": `<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9L18 10l-2.3-4.6A2 2 0 0 0 13.9 4H10a2 2 0 0 0-1.8 1.1L6 10l-2.5 1.1C2.7 11.3 2 12.1 2 13v3c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/><path d="M9 17h6"/>`,
    "home": `<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/>`,
    "repeat": `<polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>`,
    "shopping-bag": `<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/>`,
    "heart-pulse": `<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/>`,
    "ticket": `<path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M13 5v2m0 10v2m0-8v2"/>`,
    "plane": `<path d="M17.8 19.2L16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>`,
    "tag": `<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r="1"/>`,
    "briefcase": `<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/>`,
    "laptop": `<rect x="3" y="4" width="18" height="12" rx="2"/><line x1="2" y1="20" x2="22" y2="20"/>`,
    "sparkles": `<path d="M12 3l1.9 5.8L20 10.7l-6.1 1.9L12 18.4l-1.9-5.8L4 10.7l6.1-1.9L12 3z"/>`,
  };

  const CURRENCY_SYM = { RUB: "₽", USD: "$", EUR: "€", KZT: "₸", USDT: "USDT" };
  const MONTH_GEN = ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"];
  const TAB_TITLES = { overview: "Обзор", transactions: "История трат", advice: "Советы", budget: "Бюджет" };

  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;

  const state = {
    tab: "overview",
    month: "",
    availableMonths: [],
    user: null,
    isDemo: true,
    botConfigured: false,
    onboardingRequired: false,
    categories: [],
    analytics: null,
    advice: null,
    dreams: { items: [], active_count: 0, total_monthly_needed: 0, primary: null },
    transactions: [],
    rulesCount: 0,
    privacy: localStorage.getItem("traty_privacy") === "1",
    themeMode: localStorage.getItem("traty_theme") || "auto",
    filters: { q: "", type: "all", category: "all" },
    addMode: "quick",
    manualType: "expense",
    manualCategory: "food",
    editType: "expense",
    editCategory: "food",
    selectedChartDay: null,
    confirmDeleteId: null,
    confirmDeleteTimer: null,
    obStep: 1,
    obCurrency: "RUB",
    obShownOnce: false,
  };

  function svgIcon(name, strokeWidth = 1.75) {
    const body = ICONS[name] || ICONS.tag;
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${strokeWidth}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
  }

  function hydrateIcons(root = document) {
    root.querySelectorAll("[data-icon]").forEach((el) => {
      el.innerHTML = svgIcon(el.getAttribute("data-icon"));
    });
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function haptic(kind = "light") {
    try {
      if (!tg || !tg.HapticFeedback) return;
      if (kind === "success" || kind === "error") tg.HapticFeedback.notificationOccurred(kind);
      else tg.HapticFeedback.impactOccurred(kind);
    } catch (_) {}
  }

  function pluralRu(n, f1, f2, f5) {
    const a = Math.abs(Math.trunc(n)) % 100;
    const d = a % 10;
    if (a >= 11 && a <= 19) return f5;
    if (d === 1) return f1;
    if (d >= 2 && d <= 4) return f2;
    return f5;
  }

  function fmtMoney(value, currency = (state.user && state.user.currency) || "RUB", showSign = false, roundWhole = false) {
    const sym = CURRENCY_SYM[(currency || "RUB").toUpperCase()] || "₽";
    const num = roundWhole ? Math.round(Number(value || 0)) : Number(value || 0);
    const abs = Math.abs(num);
    const isWhole = roundWhole || Math.abs(abs - Math.round(abs)) < 0.005;
    const formatted = abs.toLocaleString("ru-RU", {
      minimumFractionDigits: isWhole ? 0 : 2,
      maximumFractionDigits: isWhole ? 0 : 2,
    });
    let sign = "";
    if (num < -0.004) sign = "−";
    else if (showSign && num > 0.004) sign = "+";
    if (sym === "$" || sym === "€") return `${sign}${sym}${formatted}`;
    return `${sign}${formatted}\u00a0${sym}`;
  }

  function fmtRound(value, currency = (state.user && state.user.currency) || "RUB", showSign = false) {
    return fmtMoney(value, currency, showSign, true);
  }

  function parseNumInput(val) {
    const cleaned = String(val || "").replace(/\s+/g, "").replace(",", ".");
    const n = Number(cleaned);
    return Number.isFinite(n) ? n : 0;
  }

  function hexAlpha(hex, alpha = 0.14) {
    const clean = (hex || "#7C828D").replace("#", "");
    if (clean.length !== 6) return "rgba(124,130,141,0.14)";
    const r = parseInt(clean.slice(0, 2), 16);
    const g = parseInt(clean.slice(2, 4), 16);
    const b = parseInt(clean.slice(4, 6), 16);
    return `rgba(${r},${g},${b},${alpha})`;
  }

  function todayIso() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  function addMonthsIso(months) {
    const d = new Date();
    const t = new Date(d.getFullYear(), d.getMonth() + Number(months || 6), 1);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-01`;
  }

  function calcMonthlyForDream(target, saved, deadlineIso) {
    const rem = Math.max(0, Number(target || 0) - Number(saved || 0));
    if (rem <= 0) return { monthly: 0, monthsLeft: 0 };
    const now = new Date();
    let dl = new Date(now.getFullYear(), now.getMonth() + 6, 1);
    if (deadlineIso && /^\d{4}-\d{2}-\d{2}$/.test(deadlineIso)) {
      const [y, m, d] = deadlineIso.split("-").map(Number);
      dl = new Date(y, m - 1, d);
    }
    const monthsLeft = Math.max(
      1,
      (dl.getFullYear() - now.getFullYear()) * 12 + (dl.getMonth() - now.getMonth()) + (dl.getDate() > now.getDate() ? 1 : 0)
    );
    return { monthly: Math.ceil(rem / monthsLeft), monthsLeft };
  }

  function formatDateHeading(iso) {
    const today = todayIso();
    const [y, m, d] = iso.split("-").map(Number);
    const dt = new Date(y, m - 1, d);
    const tDate = new Date();
    const diffDays = Math.round((new Date(tDate.getFullYear(), tDate.getMonth(), tDate.getDate()) - dt) / 86400000);
    if (iso === today || diffDays === 0) return "Сегодня";
    if (diffDays === 1) return "Вчера";
    return `${d} ${MONTH_GEN[m - 1] || ""}`;
  }

  function formatShortDate(iso) {
    const [, m, d] = iso.split("-").map(Number);
    return `${d} ${MONTH_GEN[m - 1] || ""}`;
  }

  function formatDeadlineLabel(iso) {
    if (!iso) return "";
    const [y, m] = iso.split("-").map(Number);
    const names = ["янв","фев","мар","апр","май","июн","июл","авг","сен","окт","ноя","дек"];
    return `${names[(m - 1) || 0]} ${y}`;
  }

  function resolveEffectiveTheme() {
    if (state.themeMode === "light" || state.themeMode === "dark") return state.themeMode;
    if (tg && tg.colorScheme) return tg.colorScheme === "dark" ? "dark" : "light";
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function applyTheme() {
    const eff = resolveEffectiveTheme();
    document.documentElement.setAttribute("data-theme", eff);
    const iconName = eff === "dark" ? "sun" : "moon";
    ["themeBtn", "sidebarThemeBtn"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.innerHTML = `<span class="icon">${svgIcon(iconName)}</span>`;
    });
    if (tg) {
      try {
        tg.setHeaderColor(eff === "dark" ? "#0F1114" : "#F4F4F1");
        tg.setBackgroundColor(eff === "dark" ? "#0F1114" : "#F4F4F1");
      } catch (_) {}
    }
  }

  function applyPrivacy() {
    document.body.classList.toggle("privacy-on", state.privacy);
    const iconName = state.privacy ? "eye-off" : "eye";
    ["privacyBtn", "sidebarPrivacyBtn"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.classList.toggle("active", state.privacy);
        el.innerHTML = `<span class="icon">${svgIcon(iconName)}</span>`;
      }
    });
  }

  function showToast(text, kind = "info") {
    const container = document.getElementById("toastContainer");
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    el.textContent = text;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.2s ease";
      setTimeout(() => el.remove(), 220);
    }, 2600);
  }

  async function api(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (tg && tg.initData) headers["X-Telegram-Init-Data"] = tg.initData;
    if (options.body && typeof options.body === "object" && !(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(options.body);
    }
    const resp = await fetch(path, { ...options, headers });
    let data = {};
    try { data = await resp.json(); } catch (_) {}
    if (!resp.ok || data.ok === false) {
      throw new Error(data.error || "Ошибка запроса");
    }
    return data;
  }

  function applyStatePayload(data) {
    if (data.user) state.user = data.user;
    if (typeof data.is_demo === "boolean") state.isDemo = data.is_demo;
    if (typeof data.bot_configured === "boolean") state.botConfigured = data.bot_configured;
    if (typeof data.onboarding_required === "boolean") state.onboardingRequired = data.onboarding_required;
    if (data.categories) state.categories = data.categories;
    if (data.month) state.month = data.month;
    if (data.available_months) state.availableMonths = data.available_months;
    if (data.analytics) state.analytics = data.analytics;
    if (data.advice) state.advice = data.advice;
    if (data.dreams) state.dreams = data.dreams;
    if (data.transactions) state.transactions = data.transactions;
    if (typeof data.rules_count === "number") state.rulesCount = data.rules_count;
    renderAll();

    if (state.onboardingRequired && !state.obShownOnce) {
      state.obShownOnce = true;
      openOnboarding(1);
    }
  }

  async function loadBootstrap(monthKey = "") {
    const qs = monthKey ? `?month=${encodeURIComponent(monthKey)}` : "";
    const data = await api(`/api/bootstrap${qs}`);
    applyStatePayload(data);
  }

  // Dream Spotlight Card
  function buildDreamCard() {
    const primary = state.dreams && state.dreams.primary;
    const totalCount = (state.dreams && state.dreams.items && state.dreams.items.length) || 0;
    if (!primary) {
      return `
        <div class="card dream-card ov-dream">
          <div class="dream-head">
            <div class="dream-head-left">
              <span class="dream-icon">${svgIcon("target")}</span>
              <div class="dream-copy">
                <span class="dream-kicker">Мечта</span>
                <h2 class="dream-title">Поставьте цель накопления</h2>
              </div>
            </div>
          </div>
          <p class="spotlight-body">Напишите мечту, нужную сумму и срок — я посчитаю, сколько откладывать каждый месяц, чтобы успеть.</p>
          <div class="dream-actions">
            <button type="button" class="btn-primary" id="dreamEmptyAddBtn">
              <span class="icon" style="width:15px;height:15px">${svgIcon("plus")}</span>
              <span>Задать мечту</span>
            </button>
          </div>
        </div>
      `;
    }

    const pct = Math.min(100, Math.max(0, primary.progress_pct || 0));
    const deadlineText = primary.is_overdue
      ? "срок прошёл"
      : `до ${formatDeadlineLabel(primary.deadline)} · ${primary.months_left} мес.`;
    const planHtml = primary.month_plan_done
      ? `<div class="dream-plan-strip done">
          <span>План месяца выполнен</span>
          <strong class="num money-blur">+${fmtRound(primary.saved_this_month)}</strong>
        </div>`
      : `<div class="dream-plan-strip">
          <span>Отложить в этом мес. (~${fmtRound(primary.weekly_needed)}/нед)</span>
          <strong class="num money-blur">${fmtRound(primary.left_this_month)}</strong>
        </div>`;

    return `
      <div class="card dream-card ov-dream">
        <div class="dream-head">
          <div class="dream-head-left">
            <span class="dream-icon">${svgIcon("target")}</span>
            <div class="dream-copy">
              <span class="dream-kicker">Мечта · ${esc(deadlineText)}</span>
              <h2 class="dream-title">${esc(primary.title)}</h2>
            </div>
          </div>
          <span class="pill pill-ok mono">${Math.round(pct)}%</span>
        </div>
        <div class="dream-amounts">
          <span><strong class="num money-blur">${fmtRound(primary.saved_amount)}</strong> из <span class="money-blur">${fmtRound(primary.target_amount)}</span></span>
          <span class="mono money-blur">ост. ${fmtRound(primary.remaining)}</span>
        </div>
        <div class="progress-track" style="margin-bottom:0">
          <div class="progress-fill" style="width:${pct}%"></div>
        </div>
        ${planHtml}
        <div class="dream-actions">
          <button type="button" class="btn-primary flex-1" id="dreamQuickContributeBtn" data-dream-id="${primary.id}">
            <span class="icon" style="width:15px;height:15px">${svgIcon("plus")}</span>
            <span>Отложить</span>
          </button>
          <button type="button" class="btn-secondary" id="dreamManageBtn">
            <span>${totalCount > 1 ? `Все (${totalCount})` : "Изменить"}</span>
          </button>
        </div>
      </div>
    `;
  }

  // Build SVG Daily Spending Bar Chart
  function buildDailyChart(analytics) {
    const series = analytics.daily_series || [];
    if (!series.length) return `<div class="empty-state"><p>Нет данных за месяц</p></div>`;
    const maxAmt = Math.max(
      analytics.planned_daily * 1.15 || 0,
      ...series.map((d) => d.amount),
      1000
    );
    const W = 420;
    const H = 136;
    const padTop = 10;
    const padBottom = 22;
    const chartH = H - padTop - padBottom;
    const n = series.length;
    const slot = W / n;
    const barW = Math.max(4, Math.min(11, slot * 0.66));

    const planY = analytics.planned_daily > 0
      ? padTop + chartH - (Math.min(analytics.planned_daily, maxAmt) / maxAmt) * chartH
      : null;

    const barsSvg = series.map((d, idx) => {
      const cx = idx * slot + slot / 2;
      const x = cx - barW / 2;
      let h = d.amount > 0 ? Math.max(4, (d.amount / maxAmt) * chartH) : 2.5;
      const y = padTop + chartH - h;
      let fill = "var(--bar-idle)";
      if (d.is_future) fill = "var(--surface-2)";
      else if (d.is_spike) fill = "var(--bar-spike)";
      else if (d.amount > 0) fill = "var(--bar-active)";
      const isSelected = state.selectedChartDay === d.day;
      const opacity = isSelected ? "1" : (d.is_future ? "0.65" : "0.92");
      return `
        <g class="chart-bar-hit" data-day="${d.day}" data-date="${d.date}" data-amt="${d.amount}">
          <rect x="${idx * slot}" y="0" width="${slot}" height="${H - padBottom}" fill="transparent"/>
          <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${fill}" opacity="${opacity}"/>
          ${isSelected ? `<circle cx="${cx.toFixed(1)}" cy="${(y - 5).toFixed(1)}" r="2.5" fill="var(--ink)"/>` : ""}
        </g>
      `;
    }).join("");

    const labelDays = new Set([1, 10, 20, n]);
    const labelsSvg = series.filter((d) => labelDays.has(d.day)).map((d) => {
      const idx = d.day - 1;
      const cx = idx * slot + slot / 2;
      return `<text x="${cx.toFixed(1)}" y="${H - 4}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10.5" fill="var(--muted)">${d.day}</text>`;
    }).join("");

    const planLineSvg = planY !== null
      ? `<line x1="0" y1="${planY.toFixed(1)}" x2="${W}" y2="${planY.toFixed(1)}" stroke="var(--muted)" stroke-width="1" stroke-dasharray="4 4" opacity="0.65"/>`
      : "";

    let tooltipHtml = "";
    if (state.selectedChartDay) {
      const item = series.find((d) => d.day === state.selectedChartDay);
      if (item) {
        const pctLeft = Math.max(14, Math.min(86, ((item.day - 0.5) / n) * 100));
        tooltipHtml = `<div class="chart-tooltip money-blur" style="left:${pctLeft}%">${formatShortDate(item.date)} · ${fmtMoney(item.amount)}</div>`;
      }
    }

    return `
      <div class="chart-wrap">
        ${tooltipHtml}
        <svg class="daily-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Расходы по дням месяца">
          ${planLineSvg}
          ${barsSvg}
          ${labelsSvg}
        </svg>
        <div class="chart-legend">
          <div class="legend-items">
            <span class="legend-item"><span class="legend-swatch" style="background:var(--bar-active)"></span>Траты</span>
            <span class="legend-item"><span class="legend-swatch" style="background:var(--bar-spike)"></span>Всплеск</span>
            ${analytics.planned_daily > 0 ? `<span class="legend-item"><span class="legend-line"></span>План ${fmtRound(analytics.planned_daily)}/д</span>` : ""}
          </div>
          <span>Нажмите на столбик</span>
        </div>
      </div>
    `;
  }

  function renderTxRow(tx, showDate = false, withInlineDelete = false) {
    const isIncome = tx.type === "income";
    const bg = isIncome ? "var(--accent-soft)" : hexAlpha(tx.category_color, 0.13);
    const fg = isIncome ? "var(--accent)" : tx.category_color;
    const subParts = [tx.category_name];
    if (showDate) subParts.push(formatShortDate(tx.occurred_at));
    if (tx.note) subParts.push(tx.note);

    const rowBtn = `
      <button type="button" class="tx-row" data-edit-tx="${tx.id}">
        <span class="cat-icon" style="background:${bg};color:${fg}">
          <span class="icon">${svgIcon(tx.category_icon)}</span>
        </span>
        <span class="tx-info">
          <span class="tx-merchant">
            ${esc(tx.merchant)}
            ${tx.is_recurring ? `<span class="tx-rec-icon" title="Регулярная">${svgIcon("repeat", 2)}</span>` : ""}
          </span>
          <span class="tx-sub">${esc(subParts.join(" · "))}</span>
        </span>
        <span class="tx-amount num money-blur ${isIncome ? "income" : ""}">${fmtMoney(isIncome ? tx.amount : -tx.amount, tx.currency, isIncome)}</span>
      </button>
    `;

    if (!withInlineDelete) return rowBtn;
    const isConfirming = state.confirmDeleteId === tx.id;
    return `
      <div class="tx-item-wrap">
        ${rowBtn}
        <button type="button" class="tx-inline-del ${isConfirming ? "confirm" : ""}" data-inline-del="${tx.id}" aria-label="Удалить операцию">
          ${isConfirming ? "Удалить?" : `<span class="icon">${svgIcon("trash-2")}</span>`}
        </button>
      </div>
    `;
  }

  function renderOverview() {
    const a = state.analytics;
    const adv = state.advice;
    const el = document.getElementById("view-overview");
    if (!a || !adv) return;

    const pct = Math.min(100, Math.max(0, a.budget_pct || 0));
    const pacePill = a.pace_status === "over"
      ? `<span class="pill pill-over">Выше плана</span>`
      : a.pace_status === "warn"
      ? `<span class="pill pill-warn">Вплотную к лимиту</span>`
      : `<span class="pill pill-ok">В темпе</span>`;

    const fillCls = a.pace_status === "over" ? "over" : (a.pace_status === "warn" ? "warn" : "");
    const remainingText = a.monthly_budget > 0
      ? (a.remaining_budget >= 0
          ? `Осталось <strong class="money-blur">${fmtMoney(a.remaining_budget)}</strong>`
          : `Перерасход <strong style="color:var(--danger)" class="money-blur">${fmtMoney(Math.abs(a.remaining_budget))}</strong>`)
      : `Бюджет не задан`;

    const momHtml = a.mom_delta_pct !== null
      ? (a.mom_delta_pct > 0
          ? `<span class="kpi-sub bad">+${Math.round(a.mom_delta_pct)}% к прошлому мес.</span>`
          : `<span class="kpi-sub good">${Math.round(a.mom_delta_pct)}% к прошлому мес.</span>`)
      : `<span class="kpi-sub">${a.expense_count} ${pluralRu(a.expense_count, "трата", "траты", "трат")}</span>`;

    const topCats = a.categories.filter((c) => c.spent > 0).slice(0, 5);
    const catsHtml = topCats.length
      ? `<div class="cat-list">
          ${topCats.map((c) => {
            const barPct = c.limit > 0 ? Math.min(100, c.limit_pct) : Math.min(100, c.share_pct);
            const barColor = c.status === "over" ? "var(--danger)" : (c.status === "warn" ? "var(--warn)" : c.color);
            const metaRight = c.limit > 0
              ? (c.status === "over"
                  ? `<span class="over-text money-blur">лимит ${fmtMoney(c.limit)} · ${Math.round(c.limit_pct)}%</span>`
                  : `<span class="${c.status === "warn" ? "warn-text" : ""} money-blur">лимит ${fmtMoney(c.limit)} · ${Math.round(c.limit_pct)}%</span>`)
              : `<span>${c.tx_count} ${pluralRu(c.tx_count, "операция", "операции", "операций")}</span>`;
            return `
              <button type="button" class="cat-row" data-jump-cat="${c.slug}">
                <span class="cat-icon" style="background:${hexAlpha(c.color, 0.13)};color:${c.color}">
                  <span class="icon">${svgIcon(c.icon)}</span>
                </span>
                <span class="cat-body">
                  <span class="cat-top">
                    <span class="cat-name">${esc(c.name)}</span>
                    <span class="cat-right">
                      <span class="cat-sum num money-blur">${fmtMoney(c.spent)}</span>
                      <span class="cat-share mono">${Math.round(c.share_pct)}%</span>
                    </span>
                  </span>
                  <span class="cat-bar-track"><span class="cat-bar-fill" style="width:${barPct}%;background:${barColor}"></span></span>
                  <span class="cat-meta-line">
                    <span>Сред. день: ${fmtRound(a.days_elapsed ? c.spent / a.days_elapsed : 0)}</span>
                    ${metaRight}
                  </span>
                </span>
              </button>
            `;
          }).join("")}
        </div>`
      : `<div class="empty-state"><strong>Пока нет расходов</strong><p>Введите первую трату выше — например, «кофе 350».</p></div>`;

    const topRec = adv.recommendations && adv.recommendations[0];
    const spotlightHtml = topRec ? `
      <div class="card spotlight-card sev-${topRec.severity} ov-spotlight">
        <div class="spotlight-meta">
          <span class="hero-caption">Главный совет</span>
          ${topRec.impact_amount > 0 ? `<span class="pill ${topRec.severity === "high" ? "pill-over" : "pill-warn"} money-blur">до ${fmtRound(topRec.impact_amount)}</span>` : `<span class="pill pill-ok">Норма</span>`}
        </div>
        <h3 class="spotlight-title">${esc(topRec.title)}</h3>
        <p class="spotlight-body">${esc(topRec.body)}</p>
        <div style="margin-top:12px">
          <button type="button" class="card-link" data-jump-tab="advice">
            <span>Все советы (${adv.recommendations.length})</span>
            <span class="icon">${svgIcon("chevron-right")}</span>
          </button>
        </div>
      </div>
    ` : "";

    const recent = state.transactions.slice(0, 5);
    const recentHtml = recent.length
      ? `<div class="tx-list">${recent.map((t) => renderTxRow(t, true, false)).join("")}</div>`
      : `<div class="empty-state"><strong>Операций пока нет</strong><p>Добавьте расход или доход кнопкой «+».</p></div>`;

    el.innerHTML = `
      <div class="overview-grid">
        <div class="overview-col">
          <div class="card hero-card ov-hero">
            <div class="hero-top">
              <span class="hero-caption">Потрачено за месяц</span>
              ${pacePill}
            </div>
            <div class="hero-amount num money-blur">${fmtMoney(a.spent)}</div>
            <div class="progress-track">
              <div class="progress-fill ${fillCls}" style="width:${pct}%"></div>
            </div>
            <div class="hero-meta">
              <span>${remainingText}</span>
              <span class="mono">${a.monthly_budget > 0 ? `${Math.round(a.budget_pct)}% из ${fmtMoney(a.monthly_budget)}` : ""}</span>
            </div>
            <div class="hero-income-strip">
              <div class="income-pair">
                <span class="income-dot"></span>
                <span>Доход</span>
                <strong class="num money-blur">${fmtMoney(a.income)}</strong>
              </div>
              <div class="income-pair">
                <span>Баланс</span>
                <strong class="num money-blur" style="color:${a.net >= 0 ? "var(--accent)" : "var(--danger)"}">${fmtMoney(a.net, a.currency, true)}</strong>
              </div>
            </div>
          </div>

          <div class="kpi-row ov-kpi">
            <div class="kpi-card">
              <span class="kpi-label">${a.is_current_month && a.days_left > 0 ? `Можно в день (${a.days_left} дн.)` : "Среднее в день"}</span>
              <span class="kpi-value num money-blur">${fmtRound(a.is_current_month && a.days_left > 0 ? a.safe_to_spend_daily : a.daily_avg)}</span>
              <span class="kpi-sub">Сегодня: <span class="money-blur">${fmtMoney(a.today_spent)}</span></span>
            </div>
            <div class="kpi-card">
              <span class="kpi-label">${a.is_current_month ? "Прогноз месяца" : "Итог месяца"}</span>
              <span class="kpi-value num money-blur">${fmtRound(a.projected_month_spend)}</span>
              ${momHtml}
            </div>
          </div>

          <div class="card ov-chart">
            <div class="card-head">
              <h2 class="card-title">Траты по дням</h2>
              <span class="hero-caption mono">~${fmtRound(a.daily_avg)}/день</span>
            </div>
            ${buildDailyChart(a)}
          </div>

          <div class="card ov-cats">
            <div class="card-head">
              <h2 class="card-title">Категории</h2>
              <button type="button" class="card-link" data-jump-tab="budget">
                <span>Лимиты</span>
                <span class="icon">${svgIcon("chevron-right")}</span>
              </button>
            </div>
            ${catsHtml}
          </div>
        </div>

        <div class="overview-col">
          <div class="card quick-card ov-quick">
            <form class="quick-form" id="inlineQuickForm">
              <input type="text" class="quick-input" id="inlineQuickInput" placeholder="кофе 350, такси 680..." autocomplete="off" />
              <button type="submit" class="quick-submit">Добавить</button>
            </form>
            <p class="quick-hint">Локальный разбор без платных API · «+50000 аванс», «вчера аптека 1.2к»</p>
          </div>

          ${buildDreamCard()}

          ${spotlightHtml}

          <div class="card ov-recent">
            <div class="card-head">
              <h2 class="card-title">Последние операции</h2>
              <button type="button" class="card-link" data-jump-tab="transactions">
                <span>История</span>
                <span class="icon">${svgIcon("chevron-right")}</span>
              </button>
            </div>
            ${recentHtml}
          </div>
        </div>
      </div>
    `;

    const inlineForm = document.getElementById("inlineQuickForm");
    if (inlineForm) {
      inlineForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const inp = document.getElementById("inlineQuickInput");
        const val = inp.value.trim();
        if (!val) return;
        await submitQuickText(val, inp);
      });
    }

    const contribBtn = document.getElementById("dreamQuickContributeBtn");
    if (contribBtn) {
      contribBtn.addEventListener("click", () => openContributeSheet(Number(contribBtn.getAttribute("data-dream-id"))));
    }
    const manageBtn = document.getElementById("dreamManageBtn");
    if (manageBtn) manageBtn.addEventListener("click", () => openDreamsSheet());
    const emptyDreamBtn = document.getElementById("dreamEmptyAddBtn");
    if (emptyDreamBtn) emptyDreamBtn.addEventListener("click", () => openDreamsSheet());

    el.querySelectorAll(".chart-bar-hit").forEach((bar) => {
      bar.addEventListener("click", () => {
        const day = Number(bar.getAttribute("data-day"));
        state.selectedChartDay = state.selectedChartDay === day ? null : day;
        haptic("light");
        renderOverview();
      });
    });

    el.querySelectorAll("[data-jump-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.getAttribute("data-jump-tab")));
    });

    el.querySelectorAll("[data-jump-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.filters.category = btn.getAttribute("data-jump-cat");
        state.filters.type = "expense";
        switchTab("transactions");
      });
    });

    wireTxRows(el);
  }

  function renderTransactions() {
    const el = document.getElementById("view-transactions");
    const q = state.filters.q.trim().toLowerCase();
    const filtered = state.transactions.filter((t) => {
      if (state.filters.type !== "all" && t.type !== state.filters.type) return false;
      if (state.filters.category !== "all" && t.category !== state.filters.category) return false;
      if (q && !t.merchant.toLowerCase().includes(q) && !(t.note || "").toLowerCase().includes(q) && !t.category_name.toLowerCase().includes(q)) return false;
      return true;
    });

    const groups = new Map();
    filtered.forEach((t) => {
      if (!groups.has(t.occurred_at)) groups.set(t.occurred_at, []);
      groups.get(t.occurred_at).push(t);
    });

    const catPills = [
      { slug: "all", name: "Все" },
      ...state.categories.filter((c) => state.filters.type === "all" || c.type === state.filters.type),
    ];

    const groupsHtml = groups.size
      ? Array.from(groups.entries()).map(([iso, list]) => {
          const daySpent = list.filter((t) => t.type === "expense").reduce((s, t) => s + t.amount, 0);
          return `
            <div>
              <div class="day-group-head">
                <span>${formatDateHeading(iso)}</span>
                <span class="mono money-blur">${daySpent > 0 ? fmtMoney(-daySpent) : ""}</span>
              </div>
              <div class="card day-group-card">
                <div class="tx-list">${list.map((t) => renderTxRow(t, false, true)).join("")}</div>
              </div>
            </div>
          `;
        }).join("")
      : `<div class="card empty-state"><strong>Ничего не найдено</strong><p>Попробуйте сбросить поиск или фильтры.</p></div>`;

    el.innerHTML = `
      <div class="card filters-card">
        <div class="search-row">
          <div class="search-box">
            <span class="icon">${svgIcon("search")}</span>
            <input type="text" id="txSearchInput" placeholder="Поиск по месту или заметке..." value="${esc(state.filters.q)}" />
          </div>
          <button type="button" class="btn-secondary" id="txExportBtn" title="Скачать CSV">
            <span class="icon" style="width:15px;height:15px">${svgIcon("download")}</span>
            <span>CSV</span>
          </button>
        </div>

        <div class="segmented compact" id="txTypeFilter">
          <button type="button" class="seg-btn ${state.filters.type === "all" ? "active" : ""}" data-type="all">Все</button>
          <button type="button" class="seg-btn ${state.filters.type === "expense" ? "active" : ""}" data-type="expense">Расходы</button>
          <button type="button" class="seg-btn ${state.filters.type === "income" ? "active" : ""}" data-type="income">Доходы</button>
        </div>

        <div class="pills-scroll">
          ${catPills.map((c) => `
            <button type="button" class="filter-pill ${state.filters.category === c.slug ? "active" : ""}" data-cat="${c.slug}">${esc(c.name)}</button>
          `).join("")}
        </div>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;padding:0 2px;font-size:12.5px;color:var(--muted)">
        <span>Показано: ${filtered.length} ${pluralRu(filtered.length, "операция", "операции", "операций")} · нажмите корзину для удаления</span>
        ${state.filters.category !== "all" || state.filters.type !== "all" || q
          ? `<button type="button" id="resetFiltersBtn" style="color:var(--accent);font-weight:600">Сбросить</button>`
          : ""}
      </div>

      <div>${groupsHtml}</div>
    `;

    const searchInp = document.getElementById("txSearchInput");
    searchInp.addEventListener("input", () => {
      state.filters.q = searchInp.value;
      renderTransactions();
      const refocused = document.getElementById("txSearchInput");
      if (refocused) {
        refocused.focus();
        refocused.setSelectionRange(refocused.value.length, refocused.value.length);
      }
    });

    el.querySelectorAll("#txTypeFilter .seg-btn").forEach((b) => {
      b.addEventListener("click", () => {
        state.filters.type = b.getAttribute("data-type");
        state.filters.category = "all";
        renderTransactions();
      });
    });

    el.querySelectorAll(".filter-pill").forEach((b) => {
      b.addEventListener("click", () => {
        state.filters.category = b.getAttribute("data-cat");
        renderTransactions();
      });
    });

    const resetBtn = document.getElementById("resetFiltersBtn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.filters = { q: "", type: "all", category: "all" };
        renderTransactions();
      });
    }

    document.getElementById("txExportBtn").addEventListener("click", downloadCsv);
    wireTxRows(el);
    wireInlineDeletes(el);
  }

  function wireInlineDeletes(root) {
    root.querySelectorAll("[data-inline-del]").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const txId = Number(btn.getAttribute("data-inline-del"));
        if (state.confirmDeleteId !== txId) {
          state.confirmDeleteId = txId;
          clearTimeout(state.confirmDeleteTimer);
          state.confirmDeleteTimer = setTimeout(() => {
            state.confirmDeleteId = null;
            if (state.tab === "transactions") renderTransactions();
          }, 3500);
          haptic("light");
          renderTransactions();
          return;
        }
        clearTimeout(state.confirmDeleteTimer);
        state.confirmDeleteId = null;
        try {
          const res = await api(`/api/transactions/${txId}?month=${encodeURIComponent(state.month)}`, {
            method: "DELETE",
          });
          applyStatePayload(res);
          haptic("success");
          showToast("Трата удалена из истории", "info");
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  function renderAdvice() {
    const el = document.getElementById("view-advice");
    const adv = state.advice;
    const a = state.analytics;
    if (!adv || !a) return;

    const rec = adv.recurring || { items: [], monthly_total: 0, yearly_total: 0, subs_monthly_total: 0, subs_yearly_total: 0 };

    const recCardsHtml = (adv.recommendations || []).map((r) => {
      const badgeCls = r.severity === "high" ? "pill-over" : (r.severity === "medium" ? "pill-warn" : "pill-ok");
      const badgeTxt = r.impact_amount > 0 ? `≈ ${fmtRound(r.impact_amount)}/мес` : (r.severity === "good" ? "В порядке" : "Факт");
      const actionBtn = r.action_label
        ? `<button type="button" class="rec-action" data-action="${r.action_type}" data-cat="${r.category || ""}">${esc(r.action_label)}</button>`
        : "";
      return `
        <article class="rec-card sev-${r.severity}">
          <div class="rec-top">
            <h3 class="rec-title">${esc(r.title)}</h3>
            <span class="pill ${badgeCls} money-blur">${badgeTxt}</span>
          </div>
          <p class="rec-body">${esc(r.body)}</p>
          ${actionBtn}
        </article>
      `;
    }).join("");

    const subsHtml = rec.items.length
      ? `<div class="tx-list">
          ${rec.items.map((item) => `
            <div class="tx-row" style="cursor:default">
              <span class="cat-icon" style="background:${hexAlpha(item.category_color, 0.13)};color:${item.category_color}">
                <span class="icon">${svgIcon(item.category_icon)}</span>
              </span>
              <span class="tx-info">
                <span class="tx-merchant">${esc(item.merchant)}</span>
                <span class="tx-sub">${esc(item.category_name)} · ${fmtRound(item.amount * 12)}/год</span>
              </span>
              <span class="tx-amount num money-blur">${fmtRound(item.amount)}/мес</span>
            </div>
          `).join("")}
        </div>`
      : `<div class="empty-state"><strong>Регулярных платежей нет</strong><p>Отметьте галочку «Регулярный платёж» или напишите «подписка ...».</p></div>`;

    el.innerHTML = `
      <div class="card advice-hero">
        <div class="card-head" style="margin-bottom:0">
          <h2 class="card-title">Финансовый разбор</h2>
          <span class="pill pill-neutral">Оценка ${adv.score}/100</span>
        </div>
        <p class="advice-summary">${esc(adv.summary)}</p>
        <div class="advice-metrics">
          <div class="metric-box">
            <span>Потенциал экономии</span>
            <strong class="num money-blur" style="color:var(--accent)">${fmtRound(adv.potential_monthly_savings)}</strong>
            <small>в месяц (~${fmtRound(adv.potential_monthly_savings * 12)}/год)</small>
          </div>
          <div class="metric-box">
            <span>Регулярные списания</span>
            <strong class="num money-blur">${fmtRound(rec.monthly_total)}</strong>
            <small>подписки: ${fmtRound(rec.subs_monthly_total)}/мес</small>
          </div>
        </div>
      </div>

      <div class="rec-list">${recCardsHtml}</div>

      <div class="card">
        <div class="card-head">
          <h2 class="card-title">Подписки и регулярные</h2>
          <span class="hero-caption mono money-blur">${fmtRound(rec.yearly_total)}/год</span>
        </div>
        ${subsHtml}
      </div>
    `;

    el.querySelectorAll(".rec-action").forEach((btn) => {
      btn.addEventListener("click", () => {
        const type = btn.getAttribute("data-action");
        const cat = btn.getAttribute("data-cat");
        if (type === "open_add") openAddSheet("quick");
        else if (type === "open_budget" || type === "edit_limit") switchTab("budget");
        else if (type === "open_onboarding") openOnboarding(1);
        else if (type === "contribute_dream") {
          const primary = state.dreams && state.dreams.primary;
          if (primary) openContributeSheet(primary.id);
          else openDreamsSheet();
        } else if (type === "open_category") {
          state.filters.category = cat || "all";
          state.filters.type = "expense";
          switchTab("transactions");
        }
      });
    });
  }

  function renderBudget() {
    const el = document.getElementById("view-budget");
    const a = state.analytics;
    const u = state.user;
    if (!a || !u) return;

    const prof = a.profile || {};
    const currencies = ["RUB", "USD", "EUR", "KZT"];
    const catRows = a.categories.map((c) => {
      const barPct = c.limit > 0 ? Math.min(100, c.limit_pct) : 0;
      const barColor = c.status === "over" ? "var(--danger)" : (c.status === "warn" ? "var(--warn)" : "var(--accent)");
      return `
        <div class="limit-item">
          <div class="limit-top">
            <div class="limit-cat">
              <span class="cat-icon" style="background:${hexAlpha(c.color, 0.13)};color:${c.color}">
                <span class="icon">${svgIcon(c.icon)}</span>
              </span>
              <div class="limit-cat-info">
                <strong>${esc(c.name)}</strong>
                <span class="money-blur">Потрачено: ${fmtMoney(c.spent)}${c.limit > 0 ? ` (${Math.round(c.limit_pct)}%)` : ""}</span>
              </div>
            </div>
            <input type="number" min="0" step="100" class="limit-input" data-limit-cat="${c.slug}" value="${c.limit > 0 ? Math.round(c.limit) : ""}" placeholder="0" aria-label="Лимит ${esc(c.name)}" />
          </div>
          ${c.limit > 0 ? `<div class="cat-bar-track"><div class="cat-bar-fill" style="width:${barPct}%;background:${barColor}"></div></div>` : ""}
        </div>
      `;
    }).join("");

    el.innerHTML = `
      <div class="card">
        <div class="card-head">
          <h2 class="card-title">Финансовый профиль</h2>
          <button type="button" class="card-link" id="openOnboardingBtn">Изменить анкету</button>
        </div>
        <div class="profile-grid">
          <div class="metric-box">
            <span>Зарплата / доход</span>
            <strong class="num money-blur">${fmtRound(prof.monthly_income || 0)}</strong>
          </div>
          <div class="metric-box">
            <span>Квартира и ЖКХ</span>
            <strong class="num money-blur">${fmtRound(prof.housing_cost || 0)}</strong>
          </div>
          <div class="metric-box">
            <span>Кредиты</span>
            <strong class="num money-blur">${fmtRound(prof.credits_cost || 0)}</strong>
          </div>
          <div class="metric-box">
            <span>Прочие постоянные</span>
            <strong class="num money-blur">${fmtRound(prof.other_fixed_cost || 0)}</strong>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2 class="card-title">Месячный бюджет</h2>
          <span class="hero-caption">Валюта и общий лимит</span>
        </div>
        <div class="budget-row" style="margin-bottom:12px">
          <input type="number" min="0" step="500" id="totalBudgetInput" class="input num" style="font-weight:700;font-size:17px" value="${Math.round(u.monthly_budget || 0)}" placeholder="85000" />
          <button type="button" class="btn-primary" id="saveTotalBudgetBtn">Сохранить</button>
        </div>
        <div class="segmented compact" id="currencySelector">
          ${currencies.map((code) => `
            <button type="button" class="seg-btn ${u.currency === code ? "active" : ""}" data-currency="${code}">${CURRENCY_SYM[code]} ${code}</button>
          `).join("")}
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2 class="card-title">Лимиты по категориям</h2>
          <button type="button" class="card-link" id="saveCatLimitsBtn">Сохранить всё</button>
        </div>
        <div>${catRows}</div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2 class="card-title">Настройки и данные</h2>
        </div>
        <div class="settings-row">
          <div class="settings-copy">
            <strong>Тема оформления</strong>
            <span>«Авто» повторяет тему Telegram</span>
          </div>
          <div class="segmented compact" style="width:210px" id="themeModeControl">
            <button type="button" class="seg-btn ${state.themeMode === "auto" ? "active" : ""}" data-theme-mode="auto">Авто</button>
            <button type="button" class="seg-btn ${state.themeMode === "light" ? "active" : ""}" data-theme-mode="light">Свет</button>
            <button type="button" class="seg-btn ${state.themeMode === "dark" ? "active" : ""}" data-theme-mode="dark">Тьма</button>
          </div>
        </div>

        <div class="settings-row">
          <div class="settings-copy">
            <strong>Автообучение категорий</strong>
            <span>Запомнено мест: ${state.rulesCount} · работает локально без API</span>
          </div>
          <span class="pill pill-ok">0 ₽/мес</span>
        </div>

        <div class="settings-row">
          <div class="settings-copy">
            <strong>Telegram-бот</strong>
            <span>${state.botConfigured ? "Подключён и работает" : "Добавьте BOT_TOKEN в .env для работы в чате"}</span>
          </div>
          <span class="pill ${state.botConfigured ? "pill-ok" : "pill-neutral"}">${state.botConfigured ? "Активен" : "Демо"}</span>
        </div>

        <div class="settings-row">
          <div class="settings-copy">
            <strong>Выгрузка в Excel</strong>
            <span>CSV в кодировке UTF-8 за ${esc((a.month_label || "").toLowerCase())}</span>
          </div>
          <button type="button" class="btn-secondary" id="budgetExportBtn">
            <span class="icon" style="width:15px;height:15px">${svgIcon("download")}</span>
            <span>Скачать</span>
          </button>
        </div>

        ${state.isDemo ? `
          <div class="settings-row">
            <div class="settings-copy">
              <strong>Демо-данные</strong>
              <span>Вернуть исходный набор операций и мечту</span>
            </div>
            <button type="button" class="btn-secondary" id="budgetResetDemoBtn">Сбросить</button>
          </div>
        ` : ""}
      </div>
    `;

    document.getElementById("openOnboardingBtn").addEventListener("click", () => openOnboarding(1));

    document.getElementById("saveTotalBudgetBtn").addEventListener("click", async () => {
      const val = Number(document.getElementById("totalBudgetInput").value || 0);
      try {
        const res = await api("/api/budget", { method: "PUT", body: { monthly_budget: val, month: state.month } });
        applyStatePayload(res);
        haptic("success");
        showToast("Бюджет сохранён", "success");
      } catch (e) {
        showToast(e.message, "error");
      }
    });

    el.querySelectorAll("#currencySelector .seg-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        const currency = b.getAttribute("data-currency");
        try {
          const res = await api("/api/budget", { method: "PUT", body: { currency, month: state.month } });
          applyStatePayload(res);
          haptic("success");
          showToast(`Валюта изменена на ${currency}`, "success");
        } catch (e) {
          showToast(e.message, "error");
        }
      });
    });

    document.getElementById("saveCatLimitsBtn").addEventListener("click", async () => {
      const category_limits = {};
      el.querySelectorAll("[data-limit-cat]").forEach((inp) => {
        category_limits[inp.getAttribute("data-limit-cat")] = Number(inp.value || 0);
      });
      try {
        const res = await api("/api/budget", { method: "PUT", body: { category_limits, month: state.month } });
        applyStatePayload(res);
        haptic("success");
        showToast("Лимиты категорий обновлены", "success");
      } catch (e) {
        showToast(e.message, "error");
      }
    });

    el.querySelectorAll("#themeModeControl .seg-btn").forEach((b) => {
      b.addEventListener("click", () => {
        state.themeMode = b.getAttribute("data-theme-mode");
        localStorage.setItem("traty_theme", state.themeMode);
        applyTheme();
        renderBudget();
      });
    });

    document.getElementById("budgetExportBtn").addEventListener("click", downloadCsv);
    const resetBtn = document.getElementById("budgetResetDemoBtn");
    if (resetBtn) resetBtn.addEventListener("click", resetDemo);
  }

  function renderHeaderAndBadges() {
    document.getElementById("pageTitle").textContent = TAB_TITLES[state.tab] || "Обзор";
    document.getElementById("monthLabel").textContent = state.analytics ? state.analytics.month_label : state.month;
    document.getElementById("demoBanner").hidden = !state.isDemo;

    const idx = state.availableMonths.indexOf(state.month);
    document.getElementById("monthNextBtn").disabled = idx <= 0;
    document.getElementById("monthPrevBtn").disabled = idx === -1 || idx >= state.availableMonths.length - 1;

    const highCount = state.advice && state.advice.recommendations
      ? state.advice.recommendations.filter((r) => r.severity === "high").length
      : 0;
    const badge = document.getElementById("sideAdviceBadge");
    const dot = document.getElementById("mobileAdviceDot");
    if (badge) {
      badge.hidden = highCount === 0;
      badge.textContent = String(highCount);
    }
    if (dot) dot.hidden = highCount === 0;

    const statusText = document.getElementById("sidebarStatus");
    if (statusText) {
      statusText.innerHTML = `<span class="status-dot"></span><span>${state.botConfigured ? "Бот активен · 0 ₽" : "Локально · 0 ₽"}</span>`;
    }
  }

  function renderAll() {
    renderHeaderAndBadges();
    renderOverview();
    renderTransactions();
    renderAdvice();
    renderBudget();
    applyPrivacy();
  }

  function switchTab(tab) {
    state.tab = tab;
    state.confirmDeleteId = null;
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    const target = document.getElementById(`view-${tab}`);
    if (target) target.classList.add("active");
    document.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-tab") === tab);
    });
    renderHeaderAndBadges();
    if (tab === "transactions") renderTransactions();
    window.scrollTo({ top: 0, behavior: "instant" });
    haptic("light");
  }

  // --- Onboarding Survey Modal ---
  function openOnboarding(step = 1) {
    const u = state.user || {};
    state.obCurrency = u.currency || "RUB";
    document.getElementById("obIncome").value = u.monthly_income > 0 ? String(Math.round(u.monthly_income)) : "";
    document.getElementById("obHousing").value = u.housing_cost > 0 ? String(Math.round(u.housing_cost)) : "";
    document.getElementById("obCredits").value = u.credits_cost > 0 ? String(Math.round(u.credits_cost)) : "";
    document.getElementById("obOtherFixed").value = u.other_fixed_cost > 0 ? String(Math.round(u.other_fixed_cost)) : "";
    document.getElementById("obDreamTitle").value = "";
    document.getElementById("obDreamTarget").value = "";
    document.getElementById("obDreamSaved").value = "";
    document.getElementById("obDreamDeadline").value = addMonthsIso(6);
    document.getElementById("obAddFixedTx").checked = false;
    updateObCurrencyUI();
    updateObLiveCalcs();
    document.getElementById("onboardingBackdrop").hidden = false;
    setObStep(step);
  }

  function closeOnboarding() {
    document.getElementById("onboardingBackdrop").hidden = true;
  }

  function updateObCurrencyUI() {
    document.getElementById("obCurrencySym").textContent = CURRENCY_SYM[state.obCurrency] || "₽";
    document.querySelectorAll("#obCurrencySeg .seg-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-ob-cur") === state.obCurrency);
    });
  }

  function updateObLiveCalcs() {
    const cur = state.obCurrency;
    const inc = Math.max(0, parseNumInput(document.getElementById("obIncome").value));
    const hou = Math.max(0, parseNumInput(document.getElementById("obHousing").value));
    const crd = Math.max(0, parseNumInput(document.getElementById("obCredits").value));
    const oth = Math.max(0, parseNumInput(document.getElementById("obOtherFixed").value));
    const fixed = hou + crd + oth;
    document.getElementById("obFixedTotal").textContent = fmtRound(fixed, cur);

    const dTitle = document.getElementById("obDreamTitle").value.trim();
    const dTarget = Math.max(0, parseNumInput(document.getElementById("obDreamTarget").value));
    const dSaved = Math.max(0, parseNumInput(document.getElementById("obDreamSaved").value));
    const dDl = document.getElementById("obDreamDeadline").value;
    let dreamMonthly = 0;
    const previewEl = document.getElementById("obDreamPreview");
    if (dTarget > 0) {
      const calc = calcMonthlyForDream(dTarget, dSaved, dDl);
      dreamMonthly = calc.monthly;
      previewEl.hidden = false;
      document.getElementById("obDreamMonthly").textContent = `${fmtRound(dreamMonthly, cur)}/мес`;
    } else {
      previewEl.hidden = true;
    }

    const free = Math.max(0, inc - fixed - dreamMonthly);
    document.getElementById("obSumIncome").textContent = fmtRound(inc, cur);
    document.getElementById("obSumFixed").textContent = `−${fmtRound(fixed, cur)}`;
    document.getElementById("obSumDreamRow").hidden = !(dTitle && dreamMonthly > 0);
    document.getElementById("obSumDream").textContent = `−${fmtRound(dreamMonthly, cur)}`;
    document.getElementById("obSumFree").textContent = fmtRound(free, cur);
    document.getElementById("obAddFixedWrap").hidden = fixed <= 0;

    if (state.obStep === 4 && !document.getElementById("obBudgetOverride").dataset.touched) {
      const suggested = inc > 0 ? free : Math.round((state.user && state.user.monthly_budget) || 85000);
      document.getElementById("obBudgetOverride").value = String(Math.round(suggested));
      document.getElementById("obDailyHint").textContent = `Ориентир на каждый день: ~${fmtRound(suggested / 30, cur)}/день`;
    }
  }

  function setObStep(step) {
    state.obStep = Math.max(1, Math.min(4, step));
    document.getElementById("obStepLabel").textContent = `Шаг ${state.obStep} из 4`;
    document.querySelectorAll("[data-ob-seg]").forEach((s) => {
      s.classList.toggle("active", Number(s.getAttribute("data-ob-seg")) <= state.obStep);
    });
    document.querySelectorAll("[data-ob-step]").forEach((el) => {
      el.hidden = Number(el.getAttribute("data-ob-step")) !== state.obStep;
    });
    document.getElementById("obBackBtn").hidden = state.obStep === 1;
    document.getElementById("obNextBtn").textContent = state.obStep === 4 ? "Начать учёт" : "Далее";
    if (state.obStep === 4) {
      delete document.getElementById("obBudgetOverride").dataset.touched;
    }
    updateObLiveCalcs();
  }

  async function submitOnboarding(skip = false) {
    try {
      if (skip) {
        const res = await api("/api/onboarding", { method: "POST", body: { skip: true, month: state.month } });
        applyStatePayload(res);
        closeOnboarding();
        return;
      }
      const dTitle = document.getElementById("obDreamTitle").value.trim();
      const dTarget = parseNumInput(document.getElementById("obDreamTarget").value);
      const payload = {
        month: state.month,
        currency: state.obCurrency,
        monthly_income: parseNumInput(document.getElementById("obIncome").value),
        housing_cost: parseNumInput(document.getElementById("obHousing").value),
        credits_cost: parseNumInput(document.getElementById("obCredits").value),
        other_fixed_cost: parseNumInput(document.getElementById("obOtherFixed").value),
        monthly_budget: parseNumInput(document.getElementById("obBudgetOverride").value),
        add_fixed_transactions: document.getElementById("obAddFixedTx").checked,
      };
      if (dTitle && dTarget > 0) {
        payload.dream = {
          title: dTitle,
          target_amount: dTarget,
          saved_amount: parseNumInput(document.getElementById("obDreamSaved").value),
          deadline: document.getElementById("obDreamDeadline").value || addMonthsIso(6),
        };
      }
      const res = await api("/api/onboarding", { method: "POST", body: payload });
      applyStatePayload(res);
      closeOnboarding();
      haptic("success");
      showToast("Профиль и бюджет настроены", "success");
    } catch (e) {
      showToast(e.message, "error");
    }
  }

  // --- Dream Sheets ---
  function openContributeSheet(dreamId) {
    const dream = (state.dreams.items || []).find((d) => d.id === dreamId);
    if (!dream) return;
    document.getElementById("dcDreamId").value = dream.id;
    document.getElementById("dcTitle").textContent = `В копилку: ${dream.title}`;
    document.getElementById("dcCurrencySym").textContent = CURRENCY_SYM[(state.user && state.user.currency) || "RUB"] || "₽";
    document.getElementById("dcAmount").value = dream.left_this_month > 0 ? String(Math.round(dream.left_this_month)) : "";
    document.getElementById("dcNote").value = "";
    document.getElementById("dcInfoBox").innerHTML = `
      <span>${dream.left_this_month > 0 ? "Осталось отложить в этом месяце" : "Накоплено всего"}</span>
      <strong class="num">${fmtRound(dream.left_this_month > 0 ? dream.left_this_month : dream.saved_amount)}</strong>
    `;
    const chips = [1000, 3000, 5000];
    if (dream.left_this_month > 0 && !chips.includes(Math.round(dream.left_this_month))) {
      chips.unshift(Math.round(dream.left_this_month));
    }
    const chipsEl = document.getElementById("dcQuickChips");
    chipsEl.innerHTML = chips.map((v, i) => `
      <button type="button" class="example-chip" data-dc-amt="${v}">${i === 0 && dream.left_this_month === v ? `План (${fmtRound(v)})` : `+${fmtRound(v)}`}</button>
    `).join("");
    chipsEl.querySelectorAll("[data-dc-amt]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("dcAmount").value = btn.getAttribute("data-dc-amt");
      });
    });
    document.getElementById("dreamContributeBackdrop").hidden = false;
    setTimeout(() => document.getElementById("dcAmount").focus(), 40);
  }

  function closeContributeSheet() {
    document.getElementById("dreamContributeBackdrop").hidden = true;
  }

  function resetDreamForm() {
    document.getElementById("dreamEditId").value = "";
    document.getElementById("dreamFormHeading").textContent = "Новая мечта";
    document.getElementById("dreamFormCancelEdit").hidden = true;
    document.getElementById("dreamTitleInput").value = "";
    document.getElementById("dreamTargetInput").value = "";
    document.getElementById("dreamSavedInput").value = "";
    document.getElementById("dreamDeadlineInput").value = addMonthsIso(6);
    updateDreamCalcPreview();
  }

  function updateDreamCalcPreview() {
    const target = parseNumInput(document.getElementById("dreamTargetInput").value);
    const saved = parseNumInput(document.getElementById("dreamSavedInput").value);
    const dl = document.getElementById("dreamDeadlineInput").value;
    const box = document.getElementById("dreamCalcPreview");
    if (target > 0) {
      const calc = calcMonthlyForDream(target, saved, dl);
      box.hidden = false;
      document.getElementById("dreamCalcMonthly").textContent = `${fmtRound(calc.monthly)}/мес`;
    } else {
      box.hidden = true;
    }
  }

  function renderDreamsSheetList() {
    const listEl = document.getElementById("dreamsListContainer");
    const items = (state.dreams && state.dreams.items) || [];
    if (!items.length) {
      listEl.innerHTML = `<div class="field-hint">Пока ни одной цели — добавьте первую ниже.</div>`;
      return;
    }
    listEl.innerHTML = items.map((d) => {
      const pct = Math.min(100, Math.round(d.progress_pct || 0));
      return `
        <div class="dream-mini-card">
          <div class="dream-mini-top">
            <strong>${esc(d.title)}</strong>
            <div class="dream-mini-actions">
              <button type="button" class="mini-icon-btn" data-edit-dream="${d.id}" title="Редактировать" aria-label="Редактировать">${svgIcon("pencil")}</button>
              <button type="button" class="mini-icon-btn danger" data-del-dream="${d.id}" title="Удалить" aria-label="Удалить">${svgIcon("trash-2")}</button>
            </div>
          </div>
          <div class="progress-track" style="height:6px;margin-bottom:0">
            <div class="progress-fill" style="width:${pct}%"></div>
          </div>
          <div class="dream-mini-meta">
            <span>${fmtRound(d.saved_amount)} / ${fmtRound(d.target_amount)} (${pct}%)</span>
            <span>${d.status === "completed" ? "Выполнена" : `${fmtRound(d.monthly_needed)}/мес · до ${formatDeadlineLabel(d.deadline)}`}</span>
          </div>
        </div>
      `;
    }).join("");

    listEl.querySelectorAll("[data-edit-dream]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const d = items.find((x) => x.id === Number(btn.getAttribute("data-edit-dream")));
        if (!d) return;
        document.getElementById("dreamEditId").value = d.id;
        document.getElementById("dreamFormHeading").textContent = `Редактирование: ${d.title}`;
        document.getElementById("dreamFormCancelEdit").hidden = false;
        document.getElementById("dreamTitleInput").value = d.title;
        document.getElementById("dreamTargetInput").value = String(Math.round(d.target_amount));
        document.getElementById("dreamSavedInput").value = String(Math.round(d.saved_amount));
        document.getElementById("dreamDeadlineInput").value = d.deadline;
        updateDreamCalcPreview();
      });
    });

    listEl.querySelectorAll("[data-del-dream]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.getAttribute("data-del-dream"));
        try {
          const res = await api(`/api/dreams/${id}?month=${encodeURIComponent(state.month)}`, { method: "DELETE" });
          applyStatePayload(res);
          renderDreamsSheetList();
          showToast("Мечта удалена", "info");
        } catch (e) {
          showToast(e.message, "error");
        }
      });
    });
  }

  function openDreamsSheet() {
    renderDreamsSheetList();
    resetDreamForm();
    document.getElementById("dreamSheetBackdrop").hidden = false;
  }

  function closeDreamsSheet() {
    document.getElementById("dreamSheetBackdrop").hidden = true;
  }

  // --- Add & Edit Transaction Sheets ---
  function renderCategoryPicker(containerId, txType, activeSlug, onPick) {
    const grid = document.getElementById(containerId);
    const cats = state.categories.filter((c) => c.type === txType);
    if (!cats.some((c) => c.slug === activeSlug) && cats.length) {
      activeSlug = cats[0].slug;
      onPick(activeSlug);
    }
    grid.innerHTML = cats.map((c) => `
      <button type="button" class="cat-pick ${c.slug === activeSlug ? "active" : ""}" data-slug="${c.slug}">
        <span class="cat-dot" style="background:${c.color}"></span>
        <span>${esc(c.name)}</span>
      </button>
    `).join("");
    grid.querySelectorAll(".cat-pick").forEach((btn) => {
      btn.addEventListener("click", () => {
        const slug = btn.getAttribute("data-slug");
        onPick(slug);
        renderCategoryPicker(containerId, txType, slug, onPick);
      });
    });
  }

  function openAddSheet(mode = "quick") {
    state.addMode = mode;
    document.getElementById("addSheetBackdrop").hidden = false;
    document.getElementById("manualCurrencySymbol").textContent = CURRENCY_SYM[(state.user && state.user.currency) || "RUB"] || "₽";
    if (!document.getElementById("manualDate").value) {
      document.getElementById("manualDate").value = todayIso();
    }
    setAddMode(mode);
    renderCategoryPicker("manualCatGrid", state.manualType, state.manualCategory, (s) => { state.manualCategory = s; });
    haptic("light");
  }

  function setAddMode(mode) {
    state.addMode = mode;
    document.querySelectorAll("#addModeTabs .seg-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-add-mode") === mode);
    });
    document.getElementById("addQuickForm").hidden = mode !== "quick";
    document.getElementById("addManualForm").hidden = mode !== "manual";
    if (mode === "quick") setTimeout(() => document.getElementById("addQuickInput").focus(), 40);
    else setTimeout(() => document.getElementById("manualAmount").focus(), 40);
  }

  function closeAddSheet() {
    document.getElementById("addSheetBackdrop").hidden = true;
  }

  function wireTxRows(root) {
    root.querySelectorAll("[data-edit-tx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-edit-tx"));
        const tx = state.transactions.find((t) => t.id === id);
        if (tx) openEditSheet(tx);
      });
    });
  }

  function openEditSheet(tx) {
    document.getElementById("editSheetBackdrop").hidden = false;
    document.getElementById("editTxId").value = tx.id;
    state.editType = tx.type;
    state.editCategory = tx.category;
    document.getElementById("editAmount").value = String(tx.amount);
    document.getElementById("editMerchant").value = tx.merchant;
    document.getElementById("editDate").value = tx.occurred_at;
    document.getElementById("editNote").value = tx.note || "";
    document.getElementById("editRecurring").checked = Boolean(tx.is_recurring);
    document.getElementById("editCurrencySymbol").textContent = CURRENCY_SYM[tx.currency] || "₽";

    document.querySelectorAll("#editTypeToggle .seg-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-tx-type") === state.editType);
    });
    renderCategoryPicker("editCatGrid", state.editType, state.editCategory, (s) => { state.editCategory = s; });
  }

  function closeEditSheet() {
    document.getElementById("editSheetBackdrop").hidden = true;
  }

  async function submitQuickText(text, inputEl) {
    try {
      const res = await api("/api/transactions", {
        method: "POST",
        body: { quick_text: text, month: state.month },
      });
      if (inputEl) inputEl.value = "";
      applyStatePayload(res);
      closeAddSheet();
      const count = (res.added || []).length;
      haptic("success");
      showToast(
        count === 1
          ? `Добавлено: ${res.added[0].merchant} (${fmtMoney(res.added[0].amount)})`
          : `Добавлено операций: ${count}`,
        "success"
      );
    } catch (e) {
      haptic("error");
      showToast(e.message, "error");
    }
  }

  async function downloadCsv() {
    try {
      const headers = {};
      if (tg && tg.initData) headers["X-Telegram-Init-Data"] = tg.initData;
      const resp = await fetch(`/api/export.csv?month=${encodeURIComponent(state.month)}`, { headers });
      if (!resp.ok) throw new Error("Не удалось выгрузить файл");
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `traty-${state.month}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast("CSV скачан", "success");
    } catch (e) {
      showToast(e.message, "error");
    }
  }

  async function resetDemo() {
    try {
      const res = await api("/api/demo/reset", { method: "POST" });
      applyStatePayload(res);
      state.selectedChartDay = null;
      showToast("Демо-данные восстановлены", "success");
    } catch (e) {
      showToast(e.message, "error");
    }
  }

  function wireStaticEvents() {
    document.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.getAttribute("data-tab")));
    });

    document.getElementById("mobileAddBtn").addEventListener("click", () => openAddSheet("quick"));
    document.getElementById("sidebarAddBtn").addEventListener("click", () => openAddSheet("quick"));
    document.getElementById("addSheetClose").addEventListener("click", closeAddSheet);
    document.getElementById("editSheetClose").addEventListener("click", closeEditSheet);
    document.getElementById("dcClose").addEventListener("click", closeContributeSheet);
    document.getElementById("dreamSheetClose").addEventListener("click", closeDreamsSheet);

    ["addSheetBackdrop", "editSheetBackdrop", "dreamContributeBackdrop", "dreamSheetBackdrop"].forEach((id) => {
      document.getElementById(id).addEventListener("click", (e) => {
        if (e.target.id === id) e.target.hidden = true;
      });
    });

    document.getElementById("demoBannerResetBtn").addEventListener("click", resetDemo);
    document.getElementById("demoSurveyBtn").addEventListener("click", () => openOnboarding(1));

    // Onboarding events
    document.getElementById("obSkipBtn").addEventListener("click", () => submitOnboarding(true));
    document.getElementById("obBackBtn").addEventListener("click", () => setObStep(state.obStep - 1));
    document.getElementById("obNextBtn").addEventListener("click", () => {
      if (state.obStep < 4) setObStep(state.obStep + 1);
      else submitOnboarding(false);
    });
    document.querySelectorAll("[data-ob-income]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("obIncome").value = btn.getAttribute("data-ob-income");
        updateObLiveCalcs();
      });
    });
    document.querySelectorAll("#obCurrencySeg .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.obCurrency = btn.getAttribute("data-ob-cur");
        updateObCurrencyUI();
        updateObLiveCalcs();
      });
    });
    document.querySelectorAll("[data-ob-months]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("obDreamDeadline").value = addMonthsIso(btn.getAttribute("data-ob-months"));
        updateObLiveCalcs();
      });
    });
    ["obIncome", "obHousing", "obCredits", "obOtherFixed", "obDreamTitle", "obDreamTarget", "obDreamSaved", "obDreamDeadline"].forEach((id) => {
      document.getElementById(id).addEventListener("input", updateObLiveCalcs);
    });
    document.getElementById("obBudgetOverride").addEventListener("input", () => {
      const inp = document.getElementById("obBudgetOverride");
      inp.dataset.touched = "1";
      const val = parseNumInput(inp.value);
      document.getElementById("obDailyHint").textContent = `Ориентир на каждый день: ~${fmtRound(val / 30, state.obCurrency)}/день`;
    });

    // Dream Contribute Form
    document.getElementById("dcForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const dreamId = document.getElementById("dcDreamId").value;
      const amount = parseNumInput(document.getElementById("dcAmount").value);
      if (amount <= 0) {
        showToast("Введите сумму больше нуля", "error");
        return;
      }
      try {
        const res = await api(`/api/dreams/${dreamId}/contribute`, {
          method: "POST",
          body: { amount, note: document.getElementById("dcNote").value.trim(), month: state.month },
        });
        applyStatePayload(res);
        closeContributeSheet();
        haptic("success");
        const completed = res.dream && res.dream.status === "completed";
        showToast(completed ? "Поздравляем! Мечта достигнута!" : `Отложено +${fmtRound(amount)} на мечту`, "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    // Dream Manage Form
    document.getElementById("dreamFormCancelEdit").addEventListener("click", resetDreamForm);
    ["dreamTargetInput", "dreamSavedInput", "dreamDeadlineInput"].forEach((id) => {
      document.getElementById(id).addEventListener("input", updateDreamCalcPreview);
    });
    document.querySelectorAll("[data-dream-months]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("dreamDeadlineInput").value = addMonthsIso(btn.getAttribute("data-dream-months"));
        updateDreamCalcPreview();
      });
    });
    document.getElementById("dreamForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const editId = document.getElementById("dreamEditId").value;
      const payload = {
        title: document.getElementById("dreamTitleInput").value.trim(),
        target_amount: parseNumInput(document.getElementById("dreamTargetInput").value),
        saved_amount: parseNumInput(document.getElementById("dreamSavedInput").value),
        deadline: document.getElementById("dreamDeadlineInput").value || addMonthsIso(6),
        month: state.month,
      };
      try {
        const res = editId
          ? await api(`/api/dreams/${editId}`, { method: "PATCH", body: payload })
          : await api("/api/dreams", { method: "POST", body: payload });
        applyStatePayload(res);
        renderDreamsSheetList();
        resetDreamForm();
        haptic("success");
        showToast(editId ? "Мечта обновлена" : "Мечта добавлена", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    ["privacyBtn", "sidebarPrivacyBtn"].forEach((id) => {
      document.getElementById(id).addEventListener("click", () => {
        state.privacy = !state.privacy;
        localStorage.setItem("traty_privacy", state.privacy ? "1" : "0");
        applyPrivacy();
        haptic("light");
      });
    });

    ["themeBtn", "sidebarThemeBtn"].forEach((id) => {
      document.getElementById(id).addEventListener("click", () => {
        const eff = resolveEffectiveTheme();
        state.themeMode = eff === "dark" ? "light" : "dark";
        localStorage.setItem("traty_theme", state.themeMode);
        applyTheme();
        if (state.tab === "budget") renderBudget();
        haptic("light");
      });
    });

    document.getElementById("monthPrevBtn").addEventListener("click", async () => {
      const idx = state.availableMonths.indexOf(state.month);
      if (idx >= 0 && idx < state.availableMonths.length - 1) {
        state.selectedChartDay = null;
        await loadBootstrap(state.availableMonths[idx + 1]);
      }
    });

    document.getElementById("monthNextBtn").addEventListener("click", async () => {
      const idx = state.availableMonths.indexOf(state.month);
      if (idx > 0) {
        state.selectedChartDay = null;
        await loadBootstrap(state.availableMonths[idx - 1]);
      }
    });

    document.querySelectorAll("#addModeTabs .seg-btn").forEach((b) => {
      b.addEventListener("click", () => setAddMode(b.getAttribute("data-add-mode")));
    });

    document.querySelectorAll(".example-chip[data-example]").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.getElementById("addQuickInput").value = chip.getAttribute("data-example");
        document.getElementById("addQuickInput").focus();
      });
    });

    document.getElementById("addQuickForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const inp = document.getElementById("addQuickInput");
      const text = inp.value.trim();
      if (!text) return;
      await submitQuickText(text, inp);
    });

    document.querySelectorAll("#manualTypeToggle .seg-btn").forEach((b) => {
      b.addEventListener("click", () => {
        state.manualType = b.getAttribute("data-tx-type");
        document.querySelectorAll("#manualTypeToggle .seg-btn").forEach((x) => x.classList.toggle("active", x === b));
        renderCategoryPicker("manualCatGrid", state.manualType, state.manualCategory, (s) => { state.manualCategory = s; });
      });
    });

    document.getElementById("addManualForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const amount = parseNumInput(document.getElementById("manualAmount").value);
      if (!amount || amount <= 0) {
        showToast("Введите сумму больше нуля", "error");
        return;
      }
      try {
        const res = await api("/api/transactions", {
          method: "POST",
          body: {
            type: state.manualType,
            amount,
            category: state.manualCategory,
            merchant: document.getElementById("manualMerchant").value.trim(),
            occurred_at: document.getElementById("manualDate").value || todayIso(),
            note: document.getElementById("manualNote").value.trim(),
            is_recurring: document.getElementById("manualRecurring").checked,
            month: state.month,
          },
        });
        document.getElementById("manualAmount").value = "";
        document.getElementById("manualMerchant").value = "";
        document.getElementById("manualNote").value = "";
        document.getElementById("manualRecurring").checked = false;
        applyStatePayload(res);
        closeAddSheet();
        haptic("success");
        showToast("Операция сохранена", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.querySelectorAll("#editTypeToggle .seg-btn").forEach((b) => {
      b.addEventListener("click", () => {
        state.editType = b.getAttribute("data-tx-type");
        document.querySelectorAll("#editTypeToggle .seg-btn").forEach((x) => x.classList.toggle("active", x === b));
        renderCategoryPicker("editCatGrid", state.editType, state.editCategory, (s) => { state.editCategory = s; });
      });
    });

    document.getElementById("editTxForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const txId = document.getElementById("editTxId").value;
      const amount = parseNumInput(document.getElementById("editAmount").value);
      if (!amount || amount <= 0) {
        showToast("Сумма должна быть больше нуля", "error");
        return;
      }
      try {
        const res = await api(`/api/transactions/${txId}`, {
          method: "PATCH",
          body: {
            type: state.editType,
            amount,
            category: state.editCategory,
            merchant: document.getElementById("editMerchant").value.trim(),
            occurred_at: document.getElementById("editDate").value,
            note: document.getElementById("editNote").value.trim(),
            is_recurring: document.getElementById("editRecurring").checked,
            month: state.month,
          },
        });
        applyStatePayload(res);
        closeEditSheet();
        haptic("success");
        showToast(
          res.transaction && res.transaction.rule_saved
            ? "Сохранено · место запомнено для авторазбора"
            : "Изменения сохранены",
          "success"
        );
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("editDeleteBtn").addEventListener("click", async () => {
      const txId = document.getElementById("editTxId").value;
      try {
        const res = await api(`/api/transactions/${txId}?month=${encodeURIComponent(state.month)}`, {
          method: "DELETE",
        });
        applyStatePayload(res);
        closeEditSheet();
        haptic("success");
        showToast("Операция удалена", "info");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeAddSheet();
        closeEditSheet();
        closeContributeSheet();
        closeDreamsSheet();
      }
    });
  }

  async function init() {
    hydrateIcons(document);
    applyTheme();
    applyPrivacy();
    wireStaticEvents();

    if (tg) {
      try {
        tg.ready();
        tg.expand();
        tg.onEvent("themeChanged", applyTheme);
      } catch (_) {}
    }

    try {
      await loadBootstrap();
    } catch (e) {
      showToast(e.message || "Не удалось загрузить данные", "error");
    }
  }

  init();
})();

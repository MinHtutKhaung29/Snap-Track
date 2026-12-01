





const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const now = new Date();
const currentYear = now.getFullYear();
const currentMonthKey = `${currentYear}-${String(now.getMonth() + 1).padStart(2, "0")}`;
const budgets = {};

let expenses = [
  { id: 1, category: "Food", amount: 12000, memo: "Weekly grocery shopping", date: `${currentMonthKey}-05` },
  { id: 2, category: "Daily Goods", amount: 5200, memo: "Drugstore essentials", date: `${currentMonthKey}-08` },
  { id: 3, category: "Transport", amount: 4800, memo: "Transit card top-up", date: `${currentMonthKey}-12` },
  { id: 4, category: "Other", amount: 13000, memo: "Books and sundries", date: `${currentMonthKey}-18` }
];

function todayString() {
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

function monthLabel(key) {
  const m = Number(String(key).slice(5, 7));
  return m >= 1 && m <= 12 ? new Date(currentYear, m - 1, 1).toLocaleString("en-US", { month: "long" }) : "this month";
}

function setDefaultDates() {
  const monthInput = document.getElementById("budget-month");
  if (monthInput) monthInput.value = String(now.getMonth() + 1).padStart(2, "0");
  const dateInput = document.getElementById("manual-date");
  if (dateInput) dateInput.value = todayString();
}

function currentBudget() {
  return budgets[currentMonthKey] || 0;
}

function totalFor(key) {
  return expenses.filter((e) => String(e.date || "").slice(0, 7) === key).reduce((sum, e) => sum + e.amount, 0);
}


const categoryIcons = {
  Food: "🍽️",
  "Daily Goods": "🧴",
  Transport: "🚃",
  Other: "📦"
};

const categorySvgs = {
  Food: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3zm0 0v7"/></svg>`,
  "Daily Goods": `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>`,
  Transport: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="14" rx="2"/><path d="M4 11h16"/><path d="M12 3v8"/><circle cx="8" cy="14" r="1"/><circle cx="16" cy="14" r="1"/><path d="M8 21l2-4"/><path d="M16 21l-2-4"/></svg>`,
  Other: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>`
};

let activeCategoryFilter = "All";

window.toggleCategoryFilter = function (cat) {
  activeCategoryFilter = activeCategoryFilter === cat && cat !== "All" ? "All" : cat;
  updateSummaryViews();
};

window.deleteExpense = function (id) {
  expenses = expenses.filter((item) => item.id !== id);
  updateSummaryViews();
};




function switchView(viewName) {
  if (!viewName) return;

  const validViews = ["chat", "manual", "category", "graph", "budget", "account"];
  if (!validViews.includes(viewName)) return;

  
  document.querySelectorAll(".nav-item").forEach((item) => {
    const isTarget = item.dataset.view === viewName;
    item.classList.toggle("active", isTarget);
    item.setAttribute("aria-selected", isTarget ? "true" : "false");
  });

  
  document.querySelectorAll(".app-view").forEach((view) => {
    const isTarget = view.id === `view-${viewName}`;
    view.classList.toggle("active", isTarget);
  });

  
  if (window.location.hash !== `#${viewName}`) {
    history.replaceState(null, "", `#${viewName}`);
  }

  
  if (window.innerWidth <= 768) {
    closeSidebar();
  }

  
  updateSummaryViews();
}

window.switchView = switchView;


document.querySelectorAll(".nav-item").forEach((item) => {
  item.addEventListener("click", (e) => {
    e.preventDefault();
    const view = item.dataset.view;
    switchView(view);
  });
});


window.addEventListener("hashchange", () => {
  const hash = window.location.hash.replace("#", "");
  if (hash) {
    switchView(hash);
  }
});




const sidebar = document.getElementById("app-sidebar");
const sidebarOverlay = document.getElementById("sidebar-overlay");
const sidebarToggleBtn = document.getElementById("sidebar-toggle-btn");
const sidebarCloseBtn = document.getElementById("sidebar-close-btn");
const headerAiBtn = document.getElementById("header-ai-btn");
const newChatBtn = document.getElementById("new-chat-btn");

function toggleSidebar() {
  if (window.innerWidth <= 768) {
    
    sidebar.classList.toggle("open");
    sidebarOverlay.classList.toggle("hidden", !sidebar.classList.contains("open"));
  } else {
    
    sidebar.classList.toggle("collapsed");
  }
}

function closeSidebar() {
  sidebar.classList.remove("open");
  sidebarOverlay.classList.add("hidden");
}

if (sidebarToggleBtn) sidebarToggleBtn.addEventListener("click", toggleSidebar);
if (sidebarCloseBtn) sidebarCloseBtn.addEventListener("click", closeSidebar);
if (sidebarOverlay) sidebarOverlay.addEventListener("click", closeSidebar);


if (headerAiBtn) {
  headerAiBtn.addEventListener("click", () => {
    switchView("chat");
  });
}


if (newChatBtn) {
  newChatBtn.addEventListener("click", () => {
    switchView("chat");
    resetChatMessages();
  });
}




const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatMessages = document.getElementById("chat-messages");

function resetChatMessages() {
  if (!chatMessages) return;
  chatMessages.innerHTML = `
    <div class="chat-welcome-banner">
      <img src="./logo.png" alt="S&T" class="welcome-avatar-img" />
      <h2>New chat started</h2>
      <p>Ask me anything about your expenses, calculations, or budget analysis.</p>
    </div>
    <div class="suggested-prompts-grid">
      <button type="button" class="prompt-chip-card" onclick="sendQuickPrompt('Show expenses for this month')">
        <span class="chip-icon">📊</span>
        <span class="chip-text">Show expenses for this month</span>
      </button>
      <button type="button" class="prompt-chip-card" onclick="sendQuickPrompt('How much budget is left?')">
        <span class="chip-icon">💰</span>
        <span class="chip-text">How much budget is left?</span>
      </button>
      <button type="button" class="prompt-chip-card" onclick="sendQuickPrompt('Show the category breakdown')">
        <span class="chip-icon">🍳</span>
        <span class="chip-text">Category breakdown</span>
      </button>
      <button type="button" class="prompt-chip-card" onclick="switchView('manual')">
        <span class="chip-icon">📷</span>
        <span class="chip-text">Scan or add a receipt</span>
      </button>
    </div>
    <div class="msg-row ai">
      <div class="avatar-col">
        <img src="./logo.png" alt="AI" class="avatar-logo-img" />
        <span class="avatar-caption">S&T AI</span>
      </div>
      <div class="bubble ai-bubble">
        Ready! Ask me about your spending this month.
      </div>
    </div>
  `;
}

function appendUserMessage(text) {
  if (!chatMessages) return;
  const row = document.createElement("div");
  row.className = "msg-row user";
  row.innerHTML = `
    <div class="bubble user-bubble">${escapeHtml(text)}</div>
    <div class="avatar-col">
      <div class="avatar-user">YOU</div>
      <span class="avatar-caption">User</span>
    </div>
  `;
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendAiMessage(htmlContent) {
  if (!chatMessages) return;
  const row = document.createElement("div");
  row.className = "msg-row ai";
  row.innerHTML = `
    <div class="avatar-col">
      <img src="./logo.png" alt="AI" class="avatar-logo-img" />
      <span class="avatar-caption">S&T AI</span>
    </div>
    <div class="bubble ai-bubble">${htmlContent}</div>
  `;
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function handleChatMessage(rawText) {
  const text = rawText.trim();
  if (!text) return;

  appendUserMessage(text);
  if (chatInput) {
    chatInput.value = "";
    chatInput.style.height = "auto";
  }

  const q = text.toLowerCase();

  setTimeout(() => {
    const totals = getCategoryTotals(currentMonthKey);
    const grandTotal = Object.values(totals).reduce((a, b) => a + b, 0);
    const monthlyBudget = currentBudget();
    const rem = monthlyBudget - grandTotal;
    const spentPct = monthlyBudget > 0 ? Math.round((grandTotal / monthlyBudget) * 100) : 0;

    if (q.includes("expense") || q.includes("total") || q.includes("spent")) {
      appendAiMessage(`
        <strong>Total expenses this month: ¥${grandTotal.toLocaleString()}</strong>
        <p class="breakdown-subtitle">Breakdown by category:</p>
        <ul class="breakdown-list">
          <li>🍳 Food: ¥${(totals["Food"] || 0).toLocaleString()} (${grandTotal > 0 ? Math.round(((totals["Food"] || 0) / grandTotal) * 100) : 0}%)</li>
          <li>🧴 Daily Goods: ¥${(totals["Daily Goods"] || 0).toLocaleString()} (${grandTotal > 0 ? Math.round(((totals["Daily Goods"] || 0) / grandTotal) * 100) : 0}%)</li>
          <li>🚃 Transport: ¥${(totals["Transport"] || 0).toLocaleString()} (${grandTotal > 0 ? Math.round(((totals["Transport"] || 0) / grandTotal) * 100) : 0}%)</li>
          <li>📦 Other: ¥${(totals["Other"] || 0).toLocaleString()} (${grandTotal > 0 ? Math.round(((totals["Other"] || 0) / grandTotal) * 100) : 0}%)</li>
        </ul>
        <div class="bubble-action-row">
          <button type="button" class="chat-action-btn" onclick="switchView('category')">📁 View category details</button>
          <button type="button" class="chat-action-btn" onclick="switchView('graph')">📊 See the chart</button>
        </div>
      `);
    } else if (q.includes("budget") || q.includes("left") || q.includes("remaining") || q.includes("goal")) {
      appendAiMessage(`
        This month's target budget is <strong>¥${monthlyBudget.toLocaleString()}</strong>.<br />
        You have used <strong>¥${grandTotal.toLocaleString()} (${spentPct}%)</strong>, so you have <strong>¥${rem.toLocaleString()}</strong> left this month.<br />
        ${rem < 0 ? "⚠️ <span style='color:#ef4444; font-weight:700;'>You are over budget! Review your spending.</span>" : "✨ You are on track and staying within budget."}
        <div class="bubble-action-row">
          <button type="button" class="chat-action-btn" onclick="switchView('budget')">💰 Change budget settings</button>
        </div>
      `);
    } else if (q.includes("category") || q.includes("breakdown") || q.includes("food") || q.includes("transport")) {
      appendAiMessage(`
        Spending by category:<br />
        • 🍳 Food: <strong>¥${(totals["Food"] || 0).toLocaleString()}</strong><br />
        • 🧴 Daily Goods: <strong>¥${(totals["Daily Goods"] || 0).toLocaleString()}</strong><br />
        • 🚃 Transport: <strong>¥${(totals["Transport"] || 0).toLocaleString()}</strong><br />
        • 📦 Other: <strong>¥${(totals["Other"] || 0).toLocaleString()}</strong><br />
        Check the category screen for trends and counts.
        <div class="bubble-action-row">
          <button type="button" class="chat-action-btn" onclick="switchView('category')">📁 Open category manager</button>
        </div>
      `);
    } else if (q.includes("register") || q.includes("receipt") || q.includes("add") || q.includes("input")) {
      appendAiMessage(`
        Choose how to add an expense:<br />
        1. <strong>Scan a receipt</strong>: just take a photo with your camera!<br />
        2. <strong>Enter manually</strong>: type the category and amount in the form.
        <div class="bubble-action-row">
          <button type="button" class="chat-action-btn" onclick="switchView('manual')">✏️ Enter manually</button>
        </div>
      `);
    } else if (q.includes("advice") || q.includes("saving") || q.includes("tips")) {
      const topCategory = Object.keys(totals).reduce((a, b) => (totals[a] > totals[b] ? a : b), "Food");
      appendAiMessage(`
        💡 <strong>AI saving tip:</strong><br />
        This month, <strong>${categoryIcons[topCategory]} ${topCategory}</strong> (¥${(totals[topCategory] || 0).toLocaleString()}) is your largest expense category.<br />
        Set a weekly limit or do one big shopping trip on weekends to cut spending by about 10-15%!
      `);
    } else {
      appendAiMessage(`
        Got it: "${escapeHtml(text)}"<br />
        Your total spending is <strong>¥${grandTotal.toLocaleString()}</strong> (budget left: <strong>¥${rem.toLocaleString()}</strong>).<br />
        Explore the details from the menu below:
        <div class="bubble-action-row">
          <button type="button" class="chat-action-btn" onclick="switchView('category')">📁 Categories</button>
          <button type="button" class="chat-action-btn" onclick="switchView('graph')">📊 Chart</button>
          <button type="button" class="chat-action-btn" onclick="switchView('budget')">💰 Budget</button>
        </div>
      `);
    }
  }, 350);
}

if (chatForm) {
  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    handleChatMessage(chatInput.value);
  });
}


window.sendQuickPrompt = function (text) {
  switchView("chat");
  handleChatMessage(text);
};


if (chatInput) {
  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleChatMessage(chatInput.value);
    }
  });

  
  chatInput.addEventListener("input", () => {
    chatInput.style.height = "auto";
    chatInput.style.height = `${Math.min(chatInput.scrollHeight, 120)}px`;
  });
}


const chatPhotoInput = document.getElementById("chat-photo-input");
if (chatPhotoInput) {
  chatPhotoInput.addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;

    appendUserMessage(`📷 Attached a photo (${file.name})`);
    setTimeout(() => {
      appendAiMessage(`
        Receipt analyzed!<br />
        • Store: Supermarket<br />
        • Amount detected: <strong>¥3,840</strong><br />
        • Suggested category: 🍳 Food<br />
        Add this expense?
        <div class="bubble-action-row">
          <button type="button" class="chat-action-btn" onclick="quickAddExpense('Food', 3840, 'Receipt photo')">✅ Add ¥3,840 to Food</button>
          <button type="button" class="chat-action-btn" onclick="switchView('manual')">✏️ Edit and add</button>
        </div>
      `);
    }, 500);
  });
}

window.quickAddExpense = function (category, amount, memo) {
  expenses.push({ id: Date.now(), category, amount, memo, date: todayString() });
  updateSummaryViews();
  appendAiMessage(`✅ Added ${category}: ¥${amount.toLocaleString()}. Total this month: ¥${totalFor(currentMonthKey).toLocaleString()}.`);
};




const openCameraBtn = document.getElementById("open-camera-btn");
const cameraInput = document.getElementById("camera-input");
const receiptPreview = document.getElementById("receipt-preview");
const receiptPlaceholder = document.getElementById("receipt-placeholder");
const scanConfirmContainer = document.getElementById("scan-confirm-container");
const scanCancelBtn = document.getElementById("scan-cancel-btn");
const scanConfirmForm = document.getElementById("scan-confirm-form");

if (openCameraBtn && cameraInput) {
  openCameraBtn.addEventListener("click", () => {
    cameraInput.click();
  });
}

if (cameraInput) {
  cameraInput.addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      if (receiptPreview) {
        receiptPreview.src = event.target.result;
        receiptPreview.classList.remove("hidden");
      }
      if (receiptPlaceholder) {
        receiptPlaceholder.classList.add("hidden");
      }
      if (scanConfirmContainer) {
        scanConfirmContainer.classList.remove("hidden");
      }
    };
    reader.readAsDataURL(file);
  });
}

if (scanCancelBtn) {
  scanCancelBtn.addEventListener("click", () => {
    if (cameraInput) cameraInput.value = "";
    if (receiptPreview) receiptPreview.classList.add("hidden");
    if (receiptPlaceholder) receiptPlaceholder.classList.remove("hidden");
    if (scanConfirmContainer) scanConfirmContainer.classList.add("hidden");
  });
}

if (scanConfirmForm) {
  scanConfirmForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const categoryEl = document.getElementById("scan-category");
    const amountEl = document.getElementById("scan-amount");
    const memoEl = document.getElementById("scan-memo");

    if (amountEl && amountEl.value) {
      const amount = Number(amountEl.value);
      const category = categoryEl ? categoryEl.value : "Food";
      const memo = memoEl && memoEl.value ? memoEl.value : "Receipt scan";

      expenses.push({ id: Date.now(), category, amount, memo, date: todayString() });

      
      if (cameraInput) cameraInput.value = "";
      if (receiptPreview) receiptPreview.classList.add("hidden");
      if (receiptPlaceholder) receiptPlaceholder.classList.remove("hidden");
      if (scanConfirmContainer) scanConfirmContainer.classList.add("hidden");

      updateSummaryViews();
      alert(`Added expense ${category}: ¥${amount.toLocaleString()}!`);
      switchView("category");
    }
  });
}




const manualForm = document.getElementById("manual-expense-form");
if (manualForm) {
  manualForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const categoryEl = document.getElementById("manual-category");
    const amountEl = document.getElementById("manual-amount");
    const memoEl = document.getElementById("manual-memo");
    const dateEl = document.getElementById("manual-date");

    if (!amountEl || !amountEl.value) return;

    const category = categoryEl ? categoryEl.value : "Food";
    const amount = Number(amountEl.value);
    const memo = memoEl && memoEl.value ? memoEl.value : category;
    const date = dateEl && dateEl.value ? dateEl.value : todayString();

    expenses.push({ id: Date.now(), category, amount, memo, date });
    manualForm.reset();
    if (dateEl) dateEl.value = todayString();
    updateSummaryViews();
    alert(`Added expense ${category}: ¥${amount.toLocaleString()}!`);
  });
}

const budgetForm = document.getElementById("budget-form");
if (budgetForm) {
  budgetForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const budgetInput = document.getElementById("budget-input");
    const monthInput = document.getElementById("budget-month");
    if (!budgetInput || !budgetInput.value || !monthInput || !monthInput.value) return;

    const val = Number(budgetInput.value);
    if (val <= 0) return;

    const monthKey = `${currentYear}-${monthInput.value}`;
    budgets[monthKey] = val;
    updateSummaryViews();
    alert(`Amount set to ¥${val.toLocaleString()} for ${monthLabel(monthKey)}!`);
  });
}




window.openBudgetFor = function (key) {
  const monthInput = document.getElementById("budget-month");
  if (monthInput && key) monthInput.value = String(key).slice(5, 7);
  switchView("budget");
};

function getCategoryTotals(key) {
  return expenses
    .filter((item) => !key || String(item.date || "").slice(0, 7) === key)
    .reduce((acc, item) => {
      acc[item.category] = (acc[item.category] || 0) + item.amount;
      return acc;
    }, {});
}

function getCategoryCounts(key) {
  return expenses
    .filter((item) => !key || String(item.date || "").slice(0, 7) === key)
    .reduce((acc, item) => {
      acc[item.category] = (acc[item.category] || 0) + 1;
      return acc;
    }, {});
}

function updateSummaryViews() {
  const monthlyBudget = currentBudget();
  const totals = getCategoryTotals(currentMonthKey);
  const counts = getCategoryCounts(currentMonthKey);
  const grandTotal = Object.values(totals).reduce((a, b) => a + b, 0);

  const isBudgetSet = monthlyBudget > 0;
  const graphErrorEl = document.getElementById("graph-budget-error");
  const graphContentEl = document.getElementById("graph-content");
  if (graphErrorEl && graphContentEl) {
    graphErrorEl.classList.toggle("hidden", isBudgetSet);
    graphContentEl.classList.remove("hidden");
  }
  const graphErrorMonthEl = document.getElementById("graph-error-month");
  if (graphErrorMonthEl) graphErrorMonthEl.textContent = monthLabel(currentMonthKey);

  const graphIncomeEl = document.getElementById("graph-income");
  if (graphIncomeEl) {
    graphIncomeEl.textContent = isBudgetSet ? monthlyBudget.toLocaleString() : "0";
  }

  const graphTotalEl = document.getElementById("graph-total");
  if (graphTotalEl) {
    graphTotalEl.textContent = grandTotal.toLocaleString();
  }

  const barContainer = document.getElementById("bar-chart-container");
  if (barContainer) {
    const chartData = monthNames.map((label, i) => {
      const key = `${currentYear}-${String(i + 1).padStart(2, "0")}`;
      return {
        label: label,
        income: budgets[key] || 0,
        expense: totalFor(key)
      };
    });
    const rawMax = Math.max(1000, ...chartData.flatMap((d) => [d.income, d.expense]));
    const step = Math.pow(10, Math.floor(Math.log10(rawMax)));
    const scaleMax = Math.ceil(rawMax / step) * step;
    const ticks = [4, 3, 2, 1, 0].map((i) => Math.round((scaleMax * i) / 4).toLocaleString());

    const barsHtml = chartData
      .map((d) => {
        const incPx = d.income > 0 ? Math.max(4, Math.round((d.income / scaleMax) * 204)) : 0;
        const expPx = d.expense > 0 ? Math.max(4, Math.round((d.expense / scaleMax) * 204)) : 0;
        const incLabel = d.income > 0 ? d.income.toLocaleString() : "";
        const expLabel = d.expense > 0 ? d.expense.toLocaleString() : "";
        return `
          <div class="vchart-group">
            <div class="vchart-pair">
              <div class="vchart-bar-col">
                <span class="vchart-val income">${incLabel}</span>
                <div class="vchart-bar income" style="height:${incPx}px;"></div>
              </div>
              <div class="vchart-bar-col">
                <span class="vchart-val expense">${expLabel}</span>
                <div class="vchart-bar expense" style="height:${expPx}px;"></div>
              </div>
            </div>
          </div>
        `;
      })
      .join("");

    const labelsHtml = chartData.map((d) => `<span class="vchart-xlabel">${d.label}</span>`).join("");
    const yAxisHtml = ticks.map((t, i) => `<span style="top:${26 + i * 51}px">${t}</span>`).join("");
    const tableHead = chartData.map((d) => `<th>${d.label}</th>`).join("");
    const tableInc = chartData.map((d) => `<td>${d.income > 0 ? d.income.toLocaleString() : "-"}</td>`).join("");
    const tableExp = chartData.map((d) => `<td>${d.expense > 0 ? d.expense.toLocaleString() : "-"}</td>`).join("");

    barContainer.innerHTML = `
      <div class="vchart-wrap">
        <div class="vchart-header">
          <span>Income vs. expenses over time</span>
          <span>Unit: ¥</span>
        </div>
        <div class="vchart-body">
          <div class="vchart-yaxis">${yAxisHtml}</div>
          <div class="vchart-main">
            <div class="vchart-plot">
              <div class="vchart-bars">${barsHtml}</div>
            </div>
            <div class="vchart-xlabels">${labelsHtml}</div>
          </div>
        </div>
        <div class="vchart-legend">
          <span class="legend-item"><span class="legend-dot income"></span>Income (Set Amount)</span>
          <span class="legend-item"><span class="legend-dot expense"></span>Expenses</span>
        </div>
        <table class="vchart-table">
          <thead>
            <tr><th>Month</th>${tableHead}</tr>
          </thead>
          <tbody>
            <tr><td class="row-label">Income</td>${tableInc}</tr>
            <tr><td class="row-label">Expenses</td>${tableExp}</tr>
          </tbody>
        </table>
      </div>
    `;
  }

  
  const categoryTotalEl = document.getElementById("category-total-amount");
  if (categoryTotalEl) {
    categoryTotalEl.textContent = `¥${grandTotal.toLocaleString()}`;
  }

  const categories = ["Food", "Daily Goods", "Transport", "Other"];
  const catCards = document.getElementById("category-cards");
  if (catCards) {
    catCards.innerHTML = categories
      .map((cat) => {
        const val = totals[cat] || 0;
        const count = counts[cat] || 0;
        const pct = grandTotal > 0 ? Math.round((val / grandTotal) * 100) : 0;
        const isSelected = activeCategoryFilter === cat;
        const countLabel = `${count} ${count === 1 ? "expense" : "expenses"}`;
        return `
          <button type="button" class="cat-card${isSelected ? " selected" : ""}" onclick="toggleCategoryFilter('${cat}')">
            <div class="cat-card-top">
              <span class="cat-icon-badge">${categorySvgs[cat] || categorySvgs.Other}</span>
              <span class="cat-pct-badge">${pct}%</span>
            </div>
            <p class="cat-name">${cat}</p>
            <strong class="cat-amount">¥${val.toLocaleString()}</strong>
            <p class="cat-count">${countLabel}</p>
            <div class="cat-bar-track"><div class="cat-bar-fill" style="width:${pct}%"></div></div>
          </button>
        `;
      })
      .join("");
  }

  const filterPillsEl = document.getElementById("category-filter-pills");
  if (filterPillsEl) {
    filterPillsEl.innerHTML = ["All", ...categories]
      .map((cat) => `<button type="button" class="filter-pill${activeCategoryFilter === cat ? " active" : ""}" onclick="toggleCategoryFilter('${cat}')">${cat}</button>`)
      .join("");
  }

  const catExpenseListEl = document.getElementById("category-expense-list");
  if (catExpenseListEl) {
    const visibleExpenses = expenses
      .filter((item) => String(item.date || "").slice(0, 7) === currentMonthKey)
      .filter((item) => activeCategoryFilter === "All" || item.category === activeCategoryFilter)
      .slice()
      .reverse();

    catExpenseListEl.innerHTML = visibleExpenses.length
      ? visibleExpenses
          .map(
            (item) => `
              <li class="expense-item">
                <div class="expense-item-left">
                  <span class="cat-icon-badge">${categorySvgs[item.category] || categorySvgs.Other}</span>
                  <div class="expense-item-info">
                    <span class="expense-item-memo">${escapeHtml(item.memo)}</span>
                    <span class="expense-item-meta">${escapeHtml(item.category)} · ${escapeHtml(item.date || "")}</span>
                  </div>
                </div>
                <div class="expense-item-right">
                  <strong class="expense-item-amount">¥${item.amount.toLocaleString()}</strong>
                  <button type="button" class="expense-delete-btn" onclick="deleteExpense(${item.id})" aria-label="Delete ${escapeHtml(item.memo)}">×</button>
                </div>
              </li>
            `
          )
          .join("")
      : `<li class="expense-empty">No expenses in this category yet.</li>`;
  }

  
  const monthInput = document.getElementById("budget-month");
  const selectedKey = monthInput && monthInput.value ? `${currentYear}-${monthInput.value}` : currentMonthKey;
  const selectedBudget = budgets[selectedKey] || 0;
  const selectedSpent = totalFor(selectedKey);
  const selectedRemaining = selectedBudget - selectedSpent;
  const selectedPct = selectedBudget > 0 ? Math.min(100, Math.round((selectedSpent / selectedBudget) * 100)) : 0;

  const budgetTargetEl = document.getElementById("budget-target");
  if (budgetTargetEl) {
    budgetTargetEl.textContent = selectedBudget > 0 ? `¥${selectedBudget.toLocaleString()}` : "Not set";
  }

  const budgetSpentEl = document.getElementById("budget-spent");
  if (budgetSpentEl) budgetSpentEl.textContent = selectedSpent.toLocaleString();

  const budgetRemainingEl = document.getElementById("budget-remaining");
  if (budgetRemainingEl) {
    if (selectedBudget > 0) {
      budgetRemainingEl.textContent = `¥${selectedRemaining.toLocaleString()}`;
      budgetRemainingEl.style.color = selectedRemaining < 0 ? "#ef4444" : "#4F7075";
    } else {
      budgetRemainingEl.textContent = "---";
      budgetRemainingEl.style.color = "#94a3b8";
    }
  }

  const budgetFillEl = document.getElementById("budget-progress-fill");
  if (budgetFillEl) {
    budgetFillEl.style.width = `${selectedPct}%`;
    budgetFillEl.style.backgroundColor = selectedPct > 90 ? "#ef4444" : selectedPct > 70 ? "#f59e0b" : "#4F7075";
  }

  const budgetStatusTextEl = document.getElementById("budget-status-text");
  if (budgetStatusTextEl) {
    budgetStatusTextEl.textContent = selectedBudget > 0
      ? `${selectedPct}% of budget used (¥${selectedRemaining.toLocaleString()} left)`
      : `Please set your amount for ${monthLabel(selectedKey)}`;
  }
}

function escapeHtml(str) {
  if (typeof str !== "string") return "";
  return str.replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

document.addEventListener("DOMContentLoaded", () => {
  const initialHash = window.location.hash.replace("#", "");
  if (initialHash && ["chat", "manual", "category", "graph", "budget", "account"].includes(initialHash)) {
    switchView(initialHash);
  } else {
    switchView("chat");
  }
  updateSummaryViews();
});

setDefaultDates();
updateSummaryViews();

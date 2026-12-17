const state = {
    transactions: [],
    editingId: null,
    typeAnalysisView: "list",
    typeChart: null,
    typeTotals: [],
    currentPage: 1,
    pageSize: 20,
    totalItems: 0,
};

const endpoints = {
    transactions: "/api/transactions",
    summary: "/api/summary",
    launchGui: "/api/launch-gui",
    recalculateBalances: "/api/recalculate-balances",
};

const elements = {
    transactionTable: document.getElementById("transactionTable"),
    searchInput: document.getElementById("searchInput"),
    typeFilter: document.getElementById("typeFilter"),
    yearFilter: document.getElementById("yearFilter"),
    monthFilter: document.getElementById("monthFilter"),
    orderBy: document.getElementById("orderBy"),
    direction: document.getElementById("direction"),
   // totalCount: document.getElementById("totalCount"),
    totalCredit: document.getElementById("totalCredit"),
    totalDebit: document.getElementById("totalDebit"),
    netTotal: document.getElementById("netTotal"),
    editorPanel: document.getElementById("editorPanel"),
    editorTitle: document.getElementById("editorTitle"),
    transactionForm: document.getElementById("transactionForm"),
    dateField: document.getElementById("dateField"),
    descriptionField: document.getElementById("descriptionField"),
    amountField: document.getElementById("amountField"),
    balanceField: document.getElementById("balanceField"),
    typeField: document.getElementById("typeField"),
    categoryField: document.getElementById("categoryField"),
    noteField: document.getElementById("noteField"),
    saveButton: document.getElementById("saveButton"),
    cancelButton: document.getElementById("cancelButton"),
    deleteButton: document.getElementById("deleteButton"),
    refreshButton: document.getElementById("refreshButton"),
    newButton: document.getElementById("newButton"),
    launchGuiButton: document.getElementById("launchGuiButton"),
    recalculateBalancesButton: document.getElementById("recalculateBalancesButton"),
    typeAnalysisPanel: document.getElementById("typeAnalysisPanel"),
    //typeAnalysisToggle: document.getElementById("typeAnalysisToggle"),
    typeAnalysisViewToggle: document.getElementById("typeAnalysisViewToggle"),
    typeAnalysisList: document.getElementById("typeAnalysisList"),
    typeAnalysisChart: document.getElementById("typeAnalysisChart"),
    typeChart: document.getElementById("typeChart"),
    prevPageButton: document.getElementById("prevPageButton"),
    nextPageButton: document.getElementById("nextPageButton"),
    paginationInfo: document.getElementById("paginationInfo"),
    selectedTypeLabel: document.getElementById("selectedTypeLabel"),
    selectedTypeCount: document.getElementById("selectedTypeCount"),
    selectedTypeTotalLabel: document.getElementById("selectedTypeTotalLabel"),
    selectedTypeTotal: document.getElementById("selectedTypeTotal"),
};

async function fetchTransactions() {
    const search = elements.searchInput.value.trim();
    const orderBy = elements.orderBy.value;
    const direction = elements.direction.value;
    const offset = (state.currentPage - 1) * state.pageSize;

    const query = new URLSearchParams({
        search,
        type: elements.typeFilter.value,
        year: elements.yearFilter.value,
        month: elements.monthFilter.value,
        order_by: orderBy,
        direction,
        offset: String(offset),
        limit: String(state.pageSize),
    });

    const response = await fetch(`${endpoints.transactions}?${query}`);
    const payload = await response.json();
    state.transactions = payload.transactions || [];
    state.totalItems = payload.total || 0;
    const selectedType = elements.typeFilter.value;
    elements.selectedTypeLabel.textContent = selectedType
    ? `# of ${selectedType} Transactions`
    : "Transactions by Type";
    elements.selectedTypeCount.textContent = selectedType
    ? String(payload.total ?? 0)
    : "—";
    state.currentPage = Math.min(state.currentPage, Math.max(1, Math.ceil(state.totalItems / state.pageSize) || 1));
    renderTransactions();
    renderPagination();
}

async function fetchSummary() {
    const query = new URLSearchParams({ year: elements.yearFilter.value, month: elements.monthFilter.value });
    const response = await fetch(`${endpoints.summary}?${query}`);
    const payload = await response.json();
    const selectedType = elements.typeFilter.value;
    const typeTotal = (payload.type_totals || [])
        .find((row) => row.type === selectedType)?.total;

    elements.selectedTypeTotalLabel.textContent = selectedType
        ? `Net for ${selectedType}`
        : "Net by Type";
    elements.selectedTypeTotal.textContent = selectedType
        ? formatCurrency(Number(typeTotal ?? 0))
        : "—";
   // elements.totalCount.textContent = payload.totals.total_transactions || 0;
    elements.totalCredit.textContent = formatCurrency(payload.totals.total_credit || 0);
    elements.totalDebit.textContent = formatCurrency(payload.totals.total_debit || 0);
    elements.netTotal.textContent = formatCurrency(payload.totals.net_total || 0);
    populateTypeFilter(payload.types || []);
    populateYearFilter(payload.years || []);
    populateMonthFilter();
    populateTypeAnalysis(payload.type_totals || []);
}

function populateTypeAnalysis(typeTotals) {
    state.typeTotals = typeTotals;
    if (state.typeAnalysisView === "chart") {
        renderTypeChart(typeTotals);
    } else {
        renderTypeList(typeTotals);
    }
}

function renderTypeList(typeTotals) {
    const container = elements.typeAnalysisList;
    if (!container) return;

    if (!typeTotals.length) {
        container.innerHTML = '<p class="muted">No type spending data available.</p>';
        return;
    }

    container.innerHTML = typeTotals
        .map((row) => {
            const label = escapeHtml(row.type || "Unknown");
            const amount = formatCurrency(Number(row.total || 0));
            return `<div class="analysis-row"><span>${label}</span><strong>${amount}</strong></div>`;
        })
        .join("");
}

function renderTypeChart(typeTotals) {
    const canvas = elements.typeChart;
    if (!canvas) {
        console.error("Chart canvas element not found");
        return;
    }

    if (state.typeChart) {
        state.typeChart.destroy();
    }

    if (!typeTotals || !typeTotals.length) {
        canvas.parentElement.innerHTML = '<p class="muted">No type spending data available.</p>';
        return;
    }

    const labels = typeTotals.map((row) => row.type || "Unknown");
    const data = typeTotals.map((row) => Math.abs(Number(row.total || 0)));
    const colors = [
        "#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A", "#98D8C8",
        "#F7DC6F", "#BB8FCE", "#85C1E2", "#F8B88B", "#A3E4D7",
    ];

    try {
        const ctx = canvas.getContext("2d");
        state.typeChart = new Chart(ctx, {
            type: "pie",
            data: {
                labels,
                datasets: [{
                    data,
                    backgroundColor: colors.slice(0, labels.length),
                    borderColor: "rgba(255,255,255,0.1)",
                    borderWidth: 2,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: {
                            color: "rgba(148, 163, 184, 0.8)",
                            padding: 16,
                        },
                    },
                },
            },
        });
    } catch (error) {
        console.error("Error creating chart:", error);
        canvas.parentElement.innerHTML = `<p class="muted">Error creating chart: ${error.message}</p>`;
    }
}

function formatCurrency(value) {
    return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value);
}

function formatDate(value) {
    if (!value) {
        return "";
    }

    const normalized = String(value).replace(/T/, " ");
    const dateOnly = normalized.split(" ")[0];
    const [year, month, day] = dateOnly.split("-");
    if (!year || !month || !day) {
        return value;
    }

    return `${month}-${day}-${year.slice(-2)}`;
}

function formatMonthLabel(value) {
    const monthNumber = Number(value);
    if (!Number.isInteger(monthNumber) || monthNumber < 1 || monthNumber > 12) {
        return value;
    }

    return new Intl.DateTimeFormat("en-US", { month: "long" })
        .format(new Date(2000, monthNumber - 1, 1));
}

function populateTypeFilter(types) {
    const selectedValue = elements.typeFilter.value;
    elements.typeFilter.innerHTML = "<option value=\"\">All types</option>";
    types.forEach((type) => {
        const option = document.createElement("option");
        option.value = type || "";
        option.textContent = type || "Unknown";
        elements.typeFilter.appendChild(option);
    });
    elements.typeFilter.value = selectedValue;
}

function populateYearFilter(years) {
    const selectedValue = elements.yearFilter.value;
    const values = [...new Set([...years.map(String), selectedValue].filter(Boolean))];

    elements.yearFilter.innerHTML = '<option value="">All years</option>';
    values.forEach((year) => {
        const option = document.createElement("option");
        option.value = year;
        option.textContent = year;
        elements.yearFilter.appendChild(option);
    });

    elements.yearFilter.value = selectedValue;
}

function populateMonthFilter() {
    const selectedValue = elements.monthFilter.value;
    const months = Array.from(
        { length: 12 },
        (_, index) => String(index + 1).padStart(2, "0")
    );

    elements.monthFilter.innerHTML = '<option value="">All months</option>';
    months.forEach((month) => {
        const option = document.createElement("option");
        option.value = month;
        option.textContent = formatMonthLabel(month);
        elements.monthFilter.appendChild(option);
    });

    elements.monthFilter.value = selectedValue;
}

function renderTransactions() {
    elements.transactionTable.innerHTML = "";

    if (!state.transactions.length) {
        const row = document.createElement("tr");
        row.innerHTML = '<td colspan="8" class="empty">No transactions found.</td>';
        elements.transactionTable.appendChild(row);
        return;
    }

    state.transactions.forEach((transaction) => {
        const tr = document.createElement("tr");

        tr.innerHTML = `
            <td>${formatDate(transaction.date)}</td>
            <td>${escapeHtml(transaction.description || "")}</td>
            <td>${formatCurrency(Number(transaction.amount || 0))}</td>
            <td>${transaction.balance !== null ? formatCurrency(Number(transaction.balance || 0)) : ""}</td>
            <td>${escapeHtml(transaction.type || "")}</td>
            <td>${escapeHtml(transaction.category || "")}</td>
            <td>${escapeHtml(transaction.note || "")}</td>
            <td class="actions-cell">
                <button class="icon-button" data-id="${transaction.id}" data-action="edit" aria-label="Edit transaction">✏️</button>
                <button class="icon-button danger" data-id="${transaction.id}" data-action="delete" aria-label="Delete transaction">🗑️</button>
            </td>
        `;

        elements.transactionTable.appendChild(tr);
    });
}

function renderPagination() {
    if (!elements.paginationInfo || !elements.prevPageButton || !elements.nextPageButton) {
        return;
    }

    const totalPages = Math.max(1, Math.ceil(state.totalItems / state.pageSize));
    const startItem = state.totalItems === 0 ? 0 : (state.currentPage - 1) * state.pageSize + 1;
    const endItem = Math.min(state.currentPage * state.pageSize, state.totalItems);

    elements.paginationInfo.textContent = state.totalItems === 0
        ? "No transactions"
        : `Showing ${startItem}-${endItem} of ${state.totalItems}`;
    elements.prevPageButton.disabled = state.currentPage <= 1;
    elements.nextPageButton.disabled = state.currentPage >= totalPages;
    elements.prevPageButton.textContent = "Previous";
    elements.nextPageButton.textContent = "Next";
}

function goToPage(page) {
    const totalPages = Math.max(1, Math.ceil(state.totalItems / state.pageSize));
    state.currentPage = Math.min(Math.max(1, page), totalPages);
    fetchTransactions();
}

function escapeHtml(value) {
    return value
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/\"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function openEditor() {
    elements.editorPanel.scrollIntoView({ behavior: "smooth" });
}

function resetForm() {
    state.editingId = null;
    elements.editorTitle.textContent = "New Transaction";
    elements.saveButton.textContent = "Save Transaction";
    elements.deleteButton.classList.add("hidden");
    elements.transactionForm.reset();
    if (elements.balanceField) {
        elements.balanceField.dataset.manuallySet = "false";
    }
}

function fillForm(transaction) {
    state.editingId = transaction.id;
    elements.editorTitle.textContent = "Edit Transaction";
    elements.saveButton.textContent = "Update Transaction";
    elements.deleteButton.classList.remove("hidden");
    elements.dateField.value = transaction.date || "";
    elements.descriptionField.value = transaction.description || "";
    elements.amountField.value = transaction.amount || "";
    elements.balanceField.value = transaction.balance || "";
    elements.typeField.value = transaction.type || "";
    elements.categoryField.value = transaction.category || "";
    elements.noteField.value = transaction.note || "";
    if (elements.balanceField) {
        elements.balanceField.dataset.manuallySet = "true";
    }
}

async function calculateBalance() {
    const date = elements.dateField.value;
    const amount = elements.amountField.value ? Number(elements.amountField.value) : null;
    
    // Only auto-calculate if we have both date and amount, and balance wasn't explicitly set
    if (date && amount !== null) {
        try {
            const response = await fetch(`${endpoints.transactions}?order_by=date&direction=desc&limit=1`);
            const payload = await response.json();
            const transactions = payload.transactions || [];
            
            if (transactions.length > 0) {
                const lastTx = transactions[0];
                const lastBalance = lastTx.balance || 0;
                const calculatedBalance = lastBalance + amount;
                
                // Only update if not manually set by user
                if (!elements.balanceField.dataset.manuallySet) {
                    elements.balanceField.value = calculatedBalance.toFixed(2);
                }
            } else {
                // No previous transactions, balance equals amount
                if (!elements.balanceField.dataset.manuallySet) {
                    elements.balanceField.value = amount.toFixed(2);
                }
            }
        } catch (error) {
            console.error("Error calculating balance:", error);
        }
    }
}

async function recalculateAllBalances() {
    const confirmed = confirm(
        "Recalculate balances for all transactions? This will reorder by date and recalculate running balances. Continue?"
    );
    if (!confirmed) return;

    try {
        const response = await fetch(endpoints.recalculateBalances, { method: "POST" });
        if (!response.ok) {
            alert("Failed to recalculate balances. Check the console for details.");
            return;
        }
        const result = await response.json();
        alert(result.message || "Balances recalculated successfully");
        await refresh();
    } catch (error) {
        console.error(error);
        alert("Error recalculating balances. Check the console for details.");
    }
}

async function saveTransaction(event) {
    event.preventDefault();
    const payload = {
        date: elements.dateField.value,
        description: elements.descriptionField.value.trim(),
        amount: Number(elements.amountField.value),
        balance: elements.balanceField.value ? Number(elements.balanceField.value) : null,
        type: elements.typeField.value.trim(),
        category: elements.categoryField.value.trim() || "Other",
        note: elements.noteField.value.trim(),
    };

    try {
        if (state.editingId) {
            await fetch(`${endpoints.transactions}/${state.editingId}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
        } else {
            await fetch(endpoints.transactions, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
        }
    } catch (error) {
        console.error(error);
        alert("Unable to save the transaction. Check the browser console for details.");
        return;
    }

    await refresh();
    resetForm();
}

async function handleTableClick(event) {
    const button = event.target.closest("button[data-id]");
    if (!button) {
        return;
    }

    const id = Number(button.dataset.id);
    const action = button.dataset.action;
    const transaction = state.transactions.find((item) => item.id === id);

    if (action === "edit" && transaction) {
        fillForm(transaction);
        openEditor();
    }

    if (action === "delete") {
        const confirmed = confirm("Delete this transaction? This cannot be undone.");
        if (!confirmed) {
            return;
        }

        await fetch(`${endpoints.transactions}/${id}`, { method: "DELETE" });
        await refresh();
        if (state.editingId === id) {
            resetForm();
        }
    }
}

async function refresh() {
    await Promise.all([fetchTransactions(), fetchSummary()]);
}

function wireEvents() {
    elements.transactionForm.addEventListener("submit", saveTransaction);
    elements.cancelButton.addEventListener("click", (event) => {
        event.preventDefault();
        resetForm();
    });
    elements.deleteButton.addEventListener("click", async () => {
        if (!state.editingId) {
            return;
        }
        const confirmed = confirm("Delete this transaction? This cannot be undone.");
        if (!confirmed) {
            return;
        }
        await fetch(`${endpoints.transactions}/${state.editingId}`, { method: "DELETE" });
        await refresh();
        resetForm();
    });
    elements.refreshButton.addEventListener("click", refresh);
    elements.newButton.addEventListener("click", () => {
        resetForm();
        openEditor();
    });
    elements.launchGuiButton.addEventListener("click", launchGui);
    elements.recalculateBalancesButton.addEventListener("click", recalculateAllBalances);
    
    // Auto-calculate balance when date or amount changes
    if (elements.dateField) {
        elements.dateField.addEventListener("change", calculateBalance);
    }
    if (elements.amountField) {
        elements.amountField.addEventListener("change", calculateBalance);
    }
    
    // Track manual balance input
    if (elements.balanceField) {
        elements.balanceField.addEventListener("focus", () => {
            elements.balanceField.dataset.manuallySet = "true";
        });
        elements.balanceField.dataset.manuallySet = "false";
    }
    
    elements.searchInput.addEventListener("input", debounce(() => {
        state.currentPage = 1;
        refresh();
    }, 250));
    elements.typeFilter.addEventListener("change", () => {
        state.currentPage = 1;
        refresh();
    });
    elements.yearFilter.addEventListener("change", () => {
        state.currentPage = 1;
        refresh();
    });
    elements.monthFilter.addEventListener("change", () => {
        state.currentPage = 1;
        refresh();
    });
    elements.orderBy.addEventListener("change", () => {
        state.currentPage = 1;
        refresh();
    });
    elements.direction.addEventListener("change", () => {
        state.currentPage = 1;
        refresh();
    });
    elements.prevPageButton.addEventListener("click", () => goToPage(state.currentPage - 1));
    elements.nextPageButton.addEventListener("click", () => goToPage(state.currentPage + 1));
    //elements.typeAnalysisToggle.addEventListener("click", toggleTypeAnalysis);
    //elements.typeAnalysisViewToggle.addEventListener("click", toggleTypeAnalysisView);
    elements.transactionTable.parentElement.addEventListener("click", handleTableClick);

    document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-collapse-toggle]");
    if (!button) return;

    const panel = button.closest(".collapsible");
    const content = panel?.querySelector(".collapsible-content");
    if (!panel || !content) return;

    const collapsed = panel.classList.toggle("collapsed");
    content.hidden = collapsed;
    button.textContent = collapsed ? "Expand" : "Collapse";
    button.setAttribute("aria-expanded", String(!collapsed));
});
}

function toggleTypeAnalysis() {
    const panel = elements.typeAnalysisPanel;
    if (!panel) {
        return;
    }

    const isCollapsed = panel.classList.toggle("collapsed");
    elements.typeAnalysisToggle.textContent = isCollapsed ? "Expand" : "Collapse";
    elements.typeAnalysisToggle.setAttribute("aria-expanded", String(!isCollapsed));
    elements.typeAnalysisList.hidden = state.typeAnalysisView === "chart";
    elements.typeAnalysisChart.hidden = state.typeAnalysisView === "list";
}

async function launchGui() {
    try {
        const response = await fetch(endpoints.launchGui, { method: "POST" });
        if (!response.ok) {
            alert("Failed to launch GUI. Check the console for details.");
            return;
        }
        alert("GUI launching...");
    } catch (error) {
        console.error(error);
        alert("Error launching GUI. Check the console for details.");
    }
}

function toggleTypeAnalysisView() {
    if (state.typeAnalysisView === "list") {
        state.typeAnalysisView = "chart";
        elements.typeAnalysisList.style.display = "none";
        elements.typeAnalysisChart.style.display = "block";
        elements.typeAnalysisViewToggle.textContent = "📋 List";
        renderTypeChart(state.typeTotals || []);
    } else {
        state.typeAnalysisView = "list";
        elements.typeAnalysisList.style.display = "grid";
        elements.typeAnalysisChart.style.display = "none";
        elements.typeAnalysisViewToggle.textContent = "📊 Chart";
    }
}

function debounce(fn, delay) {
    let timeout;
    return (...args) => {
        clearTimeout(timeout);
        timeout = setTimeout(() => fn(...args), delay);
    };
}

function setCurrentDateFilters() {
    const now = new Date();
    const year = String(now.getFullYear());
    const month = String(now.getMonth() + 1).padStart(2, "0");

    elements.yearFilter.add(new Option(year, year));
    elements.monthFilter.add(new Option(formatMonthLabel(month), month));

    elements.yearFilter.value = year;
    elements.monthFilter.value = month;
}

window.addEventListener("DOMContentLoaded", async () => {
    wireEvents();
    setCurrentDateFilters();
    await refresh();
});

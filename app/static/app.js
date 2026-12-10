const state = {
  page: 1,
  pageSize: 10,
  totalPages: 1,
  department: "",
  designation: "",
  employees: [],
  deleteTarget: null,
};

const els = {
  healthBadge: document.getElementById("healthBadge"),
  healthText: document.getElementById("healthText"),
  statTotal: document.getElementById("statTotal"),
  statShowing: document.getElementById("statShowing"),
  statPage: document.getElementById("statPage"),
  statFilter: document.getElementById("statFilter"),
  filterForm: document.getElementById("filterForm"),
  filterDepartment: document.getElementById("filterDepartment"),
  filterDesignation: document.getElementById("filterDesignation"),
  pageSizeSelect: document.getElementById("pageSizeSelect"),
  resetFilterBtn: document.getElementById("resetFilterBtn"),
  tableBody: document.getElementById("employeeTableBody"),
  paginationInfo: document.getElementById("paginationInfo"),
  pageIndicator: document.getElementById("pageIndicator"),
  prevPageBtn: document.getElementById("prevPageBtn"),
  nextPageBtn: document.getElementById("nextPageBtn"),
  addEmployeeBtn: document.getElementById("addEmployeeBtn"),
  exportBtn: document.getElementById("exportBtn"),
  employeeModal: document.getElementById("employeeModal"),
  modalTitle: document.getElementById("modalTitle"),
  closeModalBtn: document.getElementById("closeModalBtn"),
  cancelModalBtn: document.getElementById("cancelModalBtn"),
  employeeForm: document.getElementById("employeeForm"),
  employeeIdInput: document.getElementById("employeeIdInput"),
  nameInput: document.getElementById("nameInput"),
  emailInput: document.getElementById("emailInput"),
  departmentInput: document.getElementById("departmentInput"),
  designationInput: document.getElementById("designationInput"),
  salaryInput: document.getElementById("salaryInput"),
  joiningDateInput: document.getElementById("joiningDateInput"),
  saveEmployeeBtn: document.getElementById("saveEmployeeBtn"),
  formErrorBanner: document.getElementById("formErrorBanner"),
  deleteModal: document.getElementById("deleteModal"),
  deleteMessage: document.getElementById("deleteMessage"),
  closeDeleteBtn: document.getElementById("closeDeleteBtn"),
  cancelDeleteBtn: document.getElementById("cancelDeleteBtn"),
  confirmDeleteBtn: document.getElementById("confirmDeleteBtn"),
  toast: document.getElementById("toast"),
};

let toastTimer = null;

function showToast(message, isError = false) {
  els.toast.textContent = message;
  els.toast.classList.toggle("error", isError);
  els.toast.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    els.toast.classList.add("hidden");
  }, 3500);
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatSalary(salary) {
  const num = Number(salary);
  if (Number.isNaN(num)) return salary;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  }).format(num);
}

function extractErrorMessage(data, fallback = "Something went wrong.") {
  if (!data) return fallback;
  if (Array.isArray(data.errors) && data.errors.length > 0) {
    return data.errors
      .map((err) => {
        const field = Array.isArray(err.loc) ? err.loc[err.loc.length - 1] : "field";
        return `${field}: ${err.msg}`;
      })
      .join(" | ");
  }
  if (typeof data.detail === "string") return data.detail;
  return fallback;
}

async function checkHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    if (res.ok && data.status === "healthy") {
      els.healthBadge.className = "health-badge healthy";
      els.healthText.textContent = "Database Connected";
    } else {
      els.healthBadge.className = "health-badge unhealthy";
      els.healthText.textContent = "Database Disconnected";
    }
  } catch {
    els.healthBadge.className = "health-badge unhealthy";
    els.healthText.textContent = "API Unreachable";
  }
}

function buildFilterParams(includePagination = true) {
  const params = new URLSearchParams();
  if (includePagination) {
    params.set("page", String(state.page));
    params.set("page_size", String(state.pageSize));
  }
  if (state.department.trim()) {
    params.set("department", state.department.trim());
  }
  if (state.designation.trim()) {
    params.set("designation", state.designation.trim());
  }
  return params.toString();
}

async function loadEmployees() {
  els.tableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">Loading employees...</td></tr>`;

  try {
    const query = buildFilterParams(true);
    const res = await fetch(`/employees?${query}`);
    const data = await res.json();

    if (!res.ok) {
      throw new Error(extractErrorMessage(data, "Failed to load employees."));
    }

    state.employees = data.items || [];
    state.totalPages = Math.max(data.total_pages || 1, 1);

    if (state.page > state.totalPages && data.total > 0) {
      state.page = state.totalPages;
      return loadEmployees();
    }

    renderTable(data);
    renderStats(data);
  } catch (err) {
    els.tableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">${escapeHtml(err.message)}</td></tr>`;
    showToast(err.message, true);
  }
}

function renderStats(data) {
  const total = data.total ?? 0;
  const showing = state.employees.length;
  const totalPages = Math.max(data.total_pages || 1, 1);

  els.statTotal.textContent = String(total);
  els.statShowing.textContent = String(showing);
  els.statPage.textContent = `${state.page} / ${totalPages}`;

  const filters = [];
  if (state.department.trim()) filters.push(`Dept: ${state.department.trim()}`);
  if (state.designation.trim()) filters.push(`Role: ${state.designation.trim()}`);
  els.statFilter.textContent = filters.length ? filters.join(", ") : "None";
}

function renderTable(data) {
  if (!state.employees.length) {
    els.tableBody.innerHTML = `
      <tr>
        <td colspan="7" class="empty-cell">
          No employees found. Click <strong>+ Add Employee</strong> to create one.
        </td>
      </tr>
    `;
  } else {
    els.tableBody.innerHTML = state.employees
      .map(
        (emp) => `
        <tr>
          <td>#${emp.id}</td>
          <td>
            <div class="emp-name">${escapeHtml(emp.name)}</div>
            <div class="emp-email">${escapeHtml(emp.email)}</div>
          </td>
          <td><span class="dept-pill">${escapeHtml(emp.department)}</span></td>
          <td>${escapeHtml(emp.designation)}</td>
          <td>${escapeHtml(formatSalary(emp.salary))}</td>
          <td>${escapeHtml(emp.joining_date)}</td>
          <td class="actions-col">
            <div class="row-actions">
              <button type="button" class="btn btn-ghost btn-sm" data-action="edit" data-id="${emp.id}">Edit</button>
              <button type="button" class="btn btn-danger btn-sm" data-action="delete" data-id="${emp.id}">Delete</button>
            </div>
          </td>
        </tr>
      `
      )
      .join("");
  }

  const total = data.total ?? 0;
  const totalPages = Math.max(data.total_pages || 1, 1);
  els.paginationInfo.textContent = `Showing ${state.employees.length} of ${total} record(s)`;
  els.pageIndicator.textContent = `Page ${state.page} of ${totalPages}`;
  els.prevPageBtn.disabled = state.page <= 1;
  els.nextPageBtn.disabled = state.page >= totalPages || total === 0;
}

function openEmployeeModal(employee = null) {
  els.formErrorBanner.classList.add("hidden");
  els.formErrorBanner.textContent = "";

  if (employee) {
    els.modalTitle.textContent = `Edit Employee #${employee.id}`;
    els.saveEmployeeBtn.textContent = "Update Employee";
    els.employeeIdInput.value = String(employee.id);
    els.nameInput.value = employee.name;
    els.emailInput.value = employee.email;
    els.departmentInput.value = employee.department;
    els.designationInput.value = employee.designation;
    els.salaryInput.value = employee.salary;
    els.joiningDateInput.value = employee.joining_date;
  } else {
    els.modalTitle.textContent = "Add Employee";
    els.saveEmployeeBtn.textContent = "Create Employee";
    els.employeeForm.reset();
    els.employeeIdInput.value = "";
  }

  els.employeeModal.classList.remove("hidden");
  els.nameInput.focus();
}

function closeEmployeeModal() {
  els.employeeModal.classList.add("hidden");
}

function openDeleteModal(employee) {
  state.deleteTarget = employee;
  els.deleteMessage.textContent = `Are you sure you want to delete ${employee.name} (${employee.email})? This action cannot be undone.`;
  els.deleteModal.classList.remove("hidden");
}

function closeDeleteModal() {
  state.deleteTarget = null;
  els.deleteModal.classList.add("hidden");
}

els.filterForm.addEventListener("submit", (event) => {
  event.preventDefault();
  state.department = els.filterDepartment.value;
  state.designation = els.filterDesignation.value;
  state.pageSize = Number(els.pageSizeSelect.value) || 10;
  state.page = 1;
  loadEmployees();
});

els.pageSizeSelect.addEventListener("change", () => {
  state.pageSize = Number(els.pageSizeSelect.value) || 10;
  state.page = 1;
  loadEmployees();
});

els.resetFilterBtn.addEventListener("click", () => {
  els.filterDepartment.value = "";
  els.filterDesignation.value = "";
  els.pageSizeSelect.value = "10";
  state.department = "";
  state.designation = "";
  state.pageSize = 10;
  state.page = 1;
  loadEmployees();
});

els.prevPageBtn.addEventListener("click", () => {
  if (state.page > 1) {
    state.page -= 1;
    loadEmployees();
  }
});

els.nextPageBtn.addEventListener("click", () => {
  if (state.page < state.totalPages) {
    state.page += 1;
    loadEmployees();
  }
});

els.addEmployeeBtn.addEventListener("click", () => openEmployeeModal(null));
els.closeModalBtn.addEventListener("click", closeEmployeeModal);
els.cancelModalBtn.addEventListener("click", closeEmployeeModal);

els.closeDeleteBtn.addEventListener("click", closeDeleteModal);
els.cancelDeleteBtn.addEventListener("click", closeDeleteModal);

els.exportBtn.addEventListener("click", () => {
  const query = buildFilterParams(false);
  const url = query ? `/employees/export?${query}` : "/employees/export";
  window.location.href = url;
  showToast("Downloading employees CSV...");
});

els.tableBody.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;

  const id = Number(button.dataset.id);
  const employee = state.employees.find((item) => item.id === id);
  if (!employee) return;

  if (button.dataset.action === "edit") {
    openEmployeeModal(employee);
  } else if (button.dataset.action === "delete") {
    openDeleteModal(employee);
  }
});

els.employeeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  els.formErrorBanner.classList.add("hidden");

  const employeeId = els.employeeIdInput.value.trim();
  const payload = {
    name: els.nameInput.value.trim(),
    email: els.emailInput.value.trim(),
    department: els.departmentInput.value.trim(),
    designation: els.designationInput.value.trim(),
    salary: els.salaryInput.value.trim(),
    joining_date: els.joiningDateInput.value,
  };

  const isEdit = Boolean(employeeId);
  const url = isEdit ? `/employees/${employeeId}` : "/employees";
  const method = isEdit ? "PUT" : "POST";

  els.saveEmployeeBtn.disabled = true;

  try {
    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(extractErrorMessage(data, "Could not save employee."));
    }

    closeEmployeeModal();
    showToast(isEdit ? "Employee updated successfully." : "Employee created successfully.");
    await loadEmployees();
  } catch (err) {
    els.formErrorBanner.textContent = err.message;
    els.formErrorBanner.classList.remove("hidden");
  } finally {
    els.saveEmployeeBtn.disabled = false;
  }
});

els.confirmDeleteBtn.addEventListener("click", async () => {
  if (!state.deleteTarget) return;
  els.confirmDeleteBtn.disabled = true;

  try {
    const res = await fetch(`/employees/${state.deleteTarget.id}`, {
      method: "DELETE",
    });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(extractErrorMessage(data, "Failed to delete employee."));
    }

    closeDeleteModal();
    showToast("Employee deleted.");
    await loadEmployees();
  } catch (err) {
    showToast(err.message, true);
  } finally {
    els.confirmDeleteBtn.disabled = false;
  }
});

window.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeEmployeeModal();
    closeDeleteModal();
  }
});

checkHealth();
loadEmployees();

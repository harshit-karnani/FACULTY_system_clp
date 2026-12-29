document.addEventListener("DOMContentLoaded", () => {
  // One-click demo credential fill on login page
  document.querySelectorAll("[data-demo-email]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const emailInput = document.getElementById("loginEmail");
      const pwInput = document.getElementById("loginPassword");
      if (emailInput && pwInput) {
        emailInput.value = btn.getAttribute("data-demo-email");
        pwInput.value = btn.getAttribute("data-demo-password");
        emailInput.focus();
      }
    });
  });

  // Generic confirmation modal wiring (for Leave Cancel & Department Delete)
  const confirmModal = document.getElementById("confirmActionModal");
  if (confirmModal) {
    confirmModal.addEventListener("show.bs.modal", (event) => {
      const trigger = event.relatedTarget;
      if (!trigger) return;
      const actionUrl = trigger.getAttribute("data-action-url");
      const message = trigger.getAttribute("data-confirm-message");
      const hiddenDeptId = trigger.getAttribute("data-dept-id");

      const form = confirmModal.querySelector("#confirmActionForm");
      const bodyText = confirmModal.querySelector("#confirmActionMessage");
      const actionInput = confirmModal.querySelector("#confirmActionNameInput");
      const deptInput = confirmModal.querySelector("#confirmDeptIdInput");

      if (form && actionUrl) form.setAttribute("action", actionUrl);
      if (bodyText && message) bodyText.textContent = message;
      if (actionInput && deptInput) {
        if (hiddenDeptId) {
          actionInput.disabled = false;
          actionInput.value = "delete_department";
          deptInput.disabled = false;
          deptInput.value = hiddenDeptId;
        } else {
          actionInput.disabled = true;
          actionInput.value = "";
          deptInput.disabled = true;
          deptInput.value = "";
        }
      }
    });
  }

  // Optional client-side table search filter
  document.querySelectorAll("[data-table-filter]").forEach((input) => {
    const targetSelector = input.getAttribute("data-table-filter");
    const table = document.querySelector(targetSelector);
    if (!table) return;

    input.addEventListener("input", () => {
      const term = input.value.trim().toLowerCase();
      table.querySelectorAll("tbody tr").forEach((row) => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? "" : "none";
      });
    });
  });
});

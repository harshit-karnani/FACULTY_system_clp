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

  // Dynamic slot & substitute filtering on /admin/substitutions/new
  document.querySelectorAll("[data-substitution-form]").forEach((form) => {
    const leaveSelect = form.querySelector("[data-leave-select]");
    const slotSelect = form.querySelector("[data-slot-select]");
    const subSelect = form.querySelector("[data-sub-select]");
    const noSlotMsg = form.querySelector("[data-no-slot-msg]");
    const submitBtn = form.querySelector("[data-submit-btn]");

    if (!leaveSelect || !slotSelect || !subSelect) return;

    const applyFilter = () => {
      const selectedLeave = leaveSelect.options[leaveSelect.selectedIndex];
      if (!selectedLeave) return;

      const leaveFacultyId = selectedLeave.dataset.facultyId || "";
      const startDate = selectedLeave.dataset.startDate || "";
      const endDate = selectedLeave.dataset.endDate || "";

      // Filter uncovered slots matching leave applicant & date window
      const visibleSlots = [];
      Array.from(slotSelect.options).forEach((opt) => {
        const match =
          opt.dataset.facultyId === leaveFacultyId &&
          opt.dataset.classDate >= startDate &&
          opt.dataset.classDate <= endDate;
        opt.hidden = !match;
        opt.disabled = !match;
        if (match) visibleSlots.push(opt);
      });

      if (visibleSlots.length === 0) {
        slotSelect.selectedIndex = -1;
        if (noSlotMsg) noSlotMsg.classList.remove("d-none");
        if (submitBtn) submitBtn.disabled = true;
      } else {
        if (noSlotMsg) noSlotMsg.classList.add("d-none");
        if (submitBtn) submitBtn.disabled = false;
        const currentSlot = slotSelect.options[slotSelect.selectedIndex];
        if (!currentSlot || currentSlot.hidden) {
          visibleSlots[0].selected = true;
        }
      }

      // Hide absent faculty member from substitute dropdown
      const visibleSubs = [];
      Array.from(subSelect.options).forEach((opt) => {
        const isAbsent = opt.value === leaveFacultyId;
        opt.hidden = isAbsent;
        opt.disabled = isAbsent;
        if (!isAbsent) visibleSubs.push(opt);
      });

      const currentSub = subSelect.options[subSelect.selectedIndex];
      if ((!currentSub || currentSub.hidden) && visibleSubs.length > 0) {
        visibleSubs[0].selected = true;
      }
    };

    leaveSelect.addEventListener("change", applyFilter);
    applyFilter();
  });
});

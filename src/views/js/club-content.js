// ============================================================================
// Zewail Pulse — Phase 5 Club Announcements & Budget Ledger (FR-13)
// Placeholder: P5-16 (FR-14 Q&A & FR-15 Branding will be added next)
// ============================================================================

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function toastMsg(title, message, icon = "info") {
  if (typeof window.showToast === "function") {
    window.showToast(title, message, icon);
    return;
  }
  const toast = document.getElementById("toastNotification");
  if (!toast) return;
  document.getElementById("toastTitle").textContent = title;
  document.getElementById("toastMessage").textContent = message;
  document.getElementById("toastIcon").textContent = icon;
  toast.classList.remove("translate-y-32", "opacity-0");
  setTimeout(() => toast.classList.add("translate-y-32", "opacity-0"), 4000);
}

async function callApi(url, options = {}) {
  const res = await fetch(url, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

// ----------------------------------------------------------------------------
// 1. Showcase Page: Public Announcements Feed (FR-13)
// ----------------------------------------------------------------------------
async function loadShowcaseAnnouncements(clubId) {
  const list = document.getElementById("showcaseAnnouncementsList");
  if (!list) return;

  try {
    const data = await callApi(`/api/clubs/${clubId}/announcements`);
    const items = data.announcements || [];
    if (items.length === 0) {
      list.innerHTML = `<p class="text-sm text-on-surface-variant">No announcements posted yet.</p>`;
      return;
    }

    list.innerHTML = items.map((a) => `
      <div class="p-space-md rounded-xl bg-surface-container-low flex flex-col gap-1">
        <div class="flex items-center justify-between gap-2">
          <h3 class="font-bold text-primary">${a.isPinned ? "📌 " : ""}${esc(a.title)}</h3>
          <span class="text-xs text-on-surface-variant">${esc(a.publishDate)}</span>
        </div>
        <p class="text-sm text-on-surface">${esc(a.content)}</p>
        <span class="text-xs text-secondary font-medium">Posted by ${esc(a.authorName)} (${esc(a.officerRoleTitle || "Officer")})</span>
      </div>
    `).join("");
  } catch (err) {
    toastMsg("Error", err.message, "error");
  }
}

// ----------------------------------------------------------------------------
// 2. Club Portal: Officer Announcements & Budget Ledger (FR-13)
// ----------------------------------------------------------------------------
async function loadPortalAnnouncements(clubId) {
  const list = document.getElementById("portalAnnouncementsList");
  if (!list) return;

  const data = await callApi(`/api/clubs/${clubId}/announcements`);
  const items = data.announcements || [];
  if (items.length === 0) {
    list.innerHTML = `<p class="text-sm text-on-surface-variant">No announcements yet.</p>`;
    return;
  }

  list.innerHTML = items.map((a) => `
    <div class="p-space-sm rounded-lg bg-surface-container-low flex items-start justify-between gap-2">
      <div>
        <div class="font-bold text-sm text-primary">${a.isPinned ? "📌 " : ""}${esc(a.title)}</div>
        <p class="text-xs text-on-surface mt-1">${esc(a.content)}</p>
      </div>
      <div class="flex items-center gap-1 flex-shrink-0">
        <button class="pin-btn px-2 py-1 text-xs rounded bg-surface-container text-primary" data-id="${a.announcementID}" data-pinned="${a.isPinned ? 0 : 1}" type="button">
          ${a.isPinned ? "Unpin" : "Pin"}
        </button>
        <button class="del-ann-btn px-2 py-1 text-xs rounded bg-error-container text-on-error-container" data-id="${a.announcementID}" type="button">Delete</button>
      </div>
    </div>
  `).join("");
}

async function loadPortalBudget(clubId) {
  const data = await callApi(`/api/clubs/${clubId}/budget`);
  const s = data.summary || {};
  document.getElementById("budgetTotalAllocations").textContent = (s.totalAllocations ?? 0).toFixed(2);
  document.getElementById("budgetTotalExpenses").textContent = (s.totalExpenses ?? 0).toFixed(2);
  document.getElementById("budgetBalance").textContent = (s.budgetBalance ?? 0).toFixed(2);

  const list = document.getElementById("budgetEntriesList");
  const entries = data.entries || [];
  list.innerHTML = entries.length
    ? entries.map((e) => `
        <div class="flex items-center justify-between p-2 rounded-lg bg-surface-container-low text-sm">
          <div>
            <span class="font-semibold ${e.entryType === "EXPENSE" ? "text-error" : "text-secondary"}">${esc(e.entryType)}</span>
            <span class="ml-2 text-on-surface">${esc(e.description)}</span>
            <span class="block text-xs text-on-surface-variant">${esc(e.entryDate)} • ${esc(e.treasurerName)}</span>
          </div>
          <span class="font-bold">${e.entryType === "EXPENSE" ? "-" : "+"}${Number(e.amount).toFixed(2)}</span>
        </div>
      `).join("")
    : `<p class="text-sm text-on-surface-variant">No budget entries recorded yet.</p>`;
}

async function setupFr13Content() {
  const clubId = new URLSearchParams(window.location.search).get("id");
  if (!clubId) return;

  if (document.getElementById("showcaseAnnouncementsList")) {
    loadShowcaseAnnouncements(clubId);
  }

  if (!document.getElementById("clubAnnouncementsSection")) return;

  try {
    const data = await callApi(`/api/clubs/${clubId}`);
    const my = (data.club && data.club.myMembership) || {};
    const role = (my.officerRoleTitle || "").trim();
    const isOfficer = my.status === "ACTIVE" && role !== "";

    if (!isOfficer) return;

    ["clubAnnouncementsSection", "clubBudgetSection"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.classList.remove("hidden");
        el.classList.add("flex");
      }
    });

    if (["treasurer", "president"].includes(role.toLowerCase())) {
      const bForm = document.getElementById("budgetEntryForm");
      if (bForm) {
        bForm.classList.remove("hidden");
        bForm.classList.add("flex");
      }
    }

    await Promise.all([
      loadPortalAnnouncements(clubId),
      loadPortalBudget(clubId),
    ]);
  } catch (err) {
    toastMsg("Error", err.message, "error");
    return;
  }

  document.getElementById("announcementForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await callApi(`/api/clubs/${clubId}/announcements`, {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("announcementTitle").value.trim(),
          content: document.getElementById("announcementContent").value.trim(),
          isPinned: document.getElementById("announcementPinned").checked,
        }),
      });
      e.target.reset();
      toastMsg("Published", "Announcement posted.", "check_circle");
      loadPortalAnnouncements(clubId);
    } catch (err) {
      toastMsg("Error", err.message, "error");
    }
  });

  document.getElementById("portalAnnouncementsList").addEventListener("click", async (e) => {
    const pinBtn = e.target.closest(".pin-btn");
    const delBtn = e.target.closest(".del-ann-btn");
    try {
      if (pinBtn) {
        await callApi(`/api/clubs/${clubId}/announcements/${pinBtn.dataset.id}/pin`, {
          method: "PATCH",
          body: JSON.stringify({ isPinned: pinBtn.dataset.pinned === "1" }),
        });
        loadPortalAnnouncements(clubId);
      } else if (delBtn) {
        await callApi(`/api/clubs/${clubId}/announcements/${delBtn.dataset.id}`, { method: "DELETE" });
        loadPortalAnnouncements(clubId);
      }
    } catch (err) {
      toastMsg("Error", err.message, "error");
    }
  });

  document.getElementById("budgetEntryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await callApi(`/api/clubs/${clubId}/budget`, {
        method: "POST",
        body: JSON.stringify({
          entryType: document.getElementById("budgetEntryType").value,
          amount: document.getElementById("budgetAmount").value,
          entryDate: document.getElementById("budgetDate").value,
          description: document.getElementById("budgetDescription").value.trim(),
        }),
      });
      const warn = document.getElementById("budgetWarningBanner");
      warn.classList.toggle("hidden", !res.budgetWarning);
      e.target.reset();
      toastMsg("Saved", "Budget entry added.", "check_circle");
      loadPortalBudget(clubId);
    } catch (err) {
      toastMsg("Error", err.message, "error");
    }
  });
}

document.addEventListener("DOMContentLoaded", setupFr13Content);

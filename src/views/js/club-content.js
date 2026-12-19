// ============================================================================
// Zewail Pulse — Phase 5 Club Announcements, Budget & Mission/Vision (FR-13)
// Placeholder: P5-16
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
// Club Portal: Mission/Vision, Enrolled Announcements & Budget Ledger
// ----------------------------------------------------------------------------
async function loadPortalAnnouncements(clubId, isOfficer) {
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
        <span class="text-xs text-secondary">By ${esc(a.authorName)} (${esc(a.officerRoleTitle || "Officer")})</span>
      </div>
      ${isOfficer ? `
        <div class="flex items-center gap-1 flex-shrink-0">
          <button class="pin-btn px-2 py-1 text-xs rounded bg-surface-container text-primary" data-id="${a.announcementID}" data-pinned="${a.isPinned ? 0 : 1}" type="button">
            ${a.isPinned ? "Unpin" : "Pin"}
          </button>
          <button class="del-ann-btn px-2 py-1 text-xs rounded bg-error-container text-on-error-container" data-id="${a.announcementID}" type="button">Delete</button>
        </div>
      ` : ""}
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
  if (!clubId || !document.getElementById("clubAnnouncementsSection")) return;

  let club = null;
  let isOfficer = false;

  try {
    const data = await callApi(`/api/clubs/${clubId}`);
    club = data.club || {};
    const my = club.myMembership || {};
    const role = (my.officerRoleTitle || "").trim();
    const isMember = my.status === "ACTIVE";
    isOfficer = isMember && role !== "";

    // Show Mission & Vision to all members
    const missionEl = document.getElementById("portalMission");
    const visionEl = document.getElementById("portalVision");
    if (missionEl) missionEl.textContent = club.mission || "No mission statement provided.";
    if (visionEl) visionEl.textContent = club.vision || "No vision statement provided.";

    if (!isMember) return;

    // Show Announcements feed to all enrolled ACTIVE members
    const annSec = document.getElementById("clubAnnouncementsSection");
    if (annSec) {
      annSec.classList.remove("hidden");
      annSec.classList.add("flex");
    }
    await loadPortalAnnouncements(clubId, isOfficer);

    if (!isOfficer) return;

    // Officer-only: edit Mission & Vision form, announcement composer, and budget section
    const showcaseForm = document.getElementById("portalShowcaseForm");
    if (showcaseForm) {
      showcaseForm.classList.remove("hidden");
      showcaseForm.classList.add("flex");
      document.getElementById("portalEditMission").value = club.mission || "";
      document.getElementById("portalEditVision").value = club.vision || "";
    }

    const annForm = document.getElementById("announcementForm");
    if (annForm) {
      annForm.classList.remove("hidden");
      annForm.classList.add("flex");
    }

    const budgetSec = document.getElementById("clubBudgetSection");
    if (budgetSec) {
      budgetSec.classList.remove("hidden");
      budgetSec.classList.add("flex");
    }

    if (["treasurer", "president"].includes(role.toLowerCase())) {
      const bForm = document.getElementById("budgetEntryForm");
      if (bForm) {
        bForm.classList.remove("hidden");
        bForm.classList.add("flex");
      }
    }

    await loadPortalBudget(clubId);
  } catch (err) {
    toastMsg("Error", err.message, "error");
    return;
  }

  // Save Mission & Vision (Officers only)
  const showcaseForm = document.getElementById("portalShowcaseForm");
  if (showcaseForm) {
    showcaseForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await callApi(`/api/clubs/${clubId}/showcase`, {
          method: "PUT",
          body: JSON.stringify({
            mission: document.getElementById("portalEditMission").value.trim(),
            vision: document.getElementById("portalEditVision").value.trim(),
            meetingSchedule: club.meetingSchedule || "",
            contactEmail: club.contactEmail || "",
          }),
        });
        club = res.club || club;
        document.getElementById("portalMission").textContent = club.mission || "";
        document.getElementById("portalVision").textContent = club.vision || "";
        toastMsg("Saved", "Mission & Vision updated.", "check_circle");
      } catch (err) {
        toastMsg("Error", err.message, "error");
      }
    });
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
      loadPortalAnnouncements(clubId, isOfficer);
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
        loadPortalAnnouncements(clubId, isOfficer);
      } else if (delBtn) {
        await callApi(`/api/clubs/${clubId}/announcements/${delBtn.dataset.id}`, { method: "DELETE" });
        loadPortalAnnouncements(clubId, isOfficer);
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

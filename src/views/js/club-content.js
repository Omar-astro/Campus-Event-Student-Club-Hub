// ============================================================================
// Zewail Pulse — Phase 5 Club Announcements, Budget, Q&A & Branding (FR-13..15)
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
  const isFormData = options.body instanceof FormData;
  const headers = isFormData ? {} : { "Content-Type": "application/json" };

  const res = await fetch(url, {
    credentials: "include",
    headers: { ...headers, ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

// ----------------------------------------------------------------------------
// 1. Showcase Page: Banner (FR-15) & Public Q&A Forum (FR-14)
// ----------------------------------------------------------------------------
let currentQaResolved = false;

async function loadShowcaseQa(clubId) {
  const list = document.getElementById("showcaseQaList");
  if (!list) return;

  try {
    const data = await callApi(`/api/clubs/${clubId}/qa?resolved=${currentQaResolved}`);
    const items = data.questions || [];
    if (items.length === 0) {
      list.innerHTML = `<p class="text-sm text-on-surface-variant">No questions in this tab.</p>`;
      return;
    }

    list.innerHTML = items.map((q) => `
      <div class="p-space-md rounded-xl bg-surface-container-low flex flex-col gap-2">
        <div>
          <span class="text-xs font-semibold text-primary">${esc(q.studentName)} asked:</span>
          <p class="text-sm text-on-surface mt-0.5">${esc(q.questionText)}</p>
        </div>
        ${q.answerText ? `
          <div class="p-space-sm rounded-lg bg-surface-container-lowest border-l-4 border-secondary">
            <span class="text-xs font-bold text-secondary">
              ${esc(q.officerName || "Club Officer")} (${esc(q.officerRoleTitle || "Officer")})
            </span>
            <p class="text-sm text-on-surface mt-0.5">${esc(q.answerText)}</p>
          </div>
        ` : `<span class="text-xs text-on-surface-variant italic">Awaiting officer reply...</span>`}
      </div>
    `).join("");
  } catch (err) {
    toastMsg("Error", err.message, "error");
  }
}

function setupShowcasePage() {
  if (!document.getElementById("showcaseQaSection")) return;

  const clubId = new URLSearchParams(window.location.search).get("id");
  if (!clubId) return;

  // Render club bannerImage in hero if present (FR-15)
  callApi(`/api/clubs/${clubId}`).then((data) => {
    const hero = document.getElementById("showcaseHeroSection");
    if (hero && data.club && data.club.bannerImage) {
      hero.style.backgroundImage = `url('${data.club.bannerImage}')`;
    }
  }).catch(() => {});

  // Active vs Resolved Q&A tabs
  const tabs = document.getElementById("qaFilterTabs");
  if (tabs) {
    tabs.addEventListener("click", (e) => {
      const btn = e.target.closest(".qa-tab");
      if (!btn) return;
      currentQaResolved = btn.dataset.resolved === "true";
      tabs.querySelectorAll(".qa-tab").forEach((t) => {
        const active = t === btn;
        t.classList.toggle("bg-primary", active);
        t.classList.toggle("text-on-primary", active);
        t.classList.toggle("bg-surface-container-low", !active);
        t.classList.toggle("text-on-surface-variant", !active);
      });
      loadShowcaseQa(clubId);
    });
  }

  // Ask Question form
  const askForm = document.getElementById("askQuestionForm");
  if (askForm) {
    askForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = document.getElementById("questionTextInput");
      const questionText = input.value.trim();
      if (!questionText) return;

      try {
        await callApi(`/api/clubs/${clubId}/qa`, {
          method: "POST",
          body: JSON.stringify({ questionText }),
        });
        input.value = "";
        currentQaResolved = false;
        toastMsg("Posted", "Your question was submitted.", "check_circle");
        loadShowcaseQa(clubId);
      } catch (err) {
        toastMsg("Could not post", err.message, "error");
      }
    });
  }

  loadShowcaseQa(clubId);
}

// ----------------------------------------------------------------------------
// 2. Club Portal: Mission/Vision, Enrolled Announcements, Budget, Q&A & Settings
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

async function loadOfficerQa(clubId) {
  const list = document.getElementById("officerQaList");
  if (!list) return;

  const data = await callApi(`/api/clubs/${clubId}/qa`);
  const items = data.questions || [];
  list.innerHTML = items.length
    ? items.map((q) => `
        <div class="p-space-sm rounded-lg bg-surface-container-low flex flex-col gap-2">
          <div class="text-sm font-semibold text-primary">${esc(q.studentName)}: ${esc(q.questionText)}</div>
          <div class="flex gap-2">
            <input class="qa-reply-input flex-1 h-9 px-2 rounded bg-surface-container-lowest text-sm" data-id="${q.qaID}" type="text" value="${esc(q.answerText || "")}" placeholder="Write officer answer..."/>
            <button class="qa-reply-btn px-3 py-1 rounded-full bg-secondary text-on-secondary text-xs font-bold" data-id="${q.qaID}" type="button">Reply</button>
            <button class="qa-resolve-btn px-3 py-1 rounded-full bg-primary text-on-primary text-xs font-bold" data-id="${q.qaID}" data-resolved="${q.isResolved ? 0 : 1}" type="button">
              ${q.isResolved ? "Reopen" : "Resolve"}
            </button>
          </div>
        </div>
      `).join("")
    : `<p class="text-sm text-on-surface-variant">No questions found.</p>`;
}

async function setupPortalPage() {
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
    document.getElementById("portalMission").textContent = club.mission || "No mission statement provided.";
    document.getElementById("portalVision").textContent = club.vision || "No vision statement provided.";

    if (!isMember) return;

    // Show Announcements feed to all enrolled ACTIVE members
    const annSec = document.getElementById("clubAnnouncementsSection");
    annSec.classList.remove("hidden");
    annSec.classList.add("flex");
    await loadPortalAnnouncements(clubId, isOfficer);

    if (!isOfficer) return;

    // Officer-only sections
    ["portalShowcaseForm", "announcementForm", "clubBudgetSection", "officerQaSection", "clubSettingsSection"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.classList.remove("hidden");
        el.classList.add("flex");
      }
    });

    document.getElementById("portalEditMission").value = club.mission || "";
    document.getElementById("portalEditVision").value = club.vision || "";
    document.getElementById("settingsSchedule").value = club.meetingSchedule || "";
    document.getElementById("settingsContact").value = club.contactEmail || "";
    document.getElementById("recruitmentSelect").value = club.recruitmentStatus || "CLOSED";

    if (["treasurer", "president"].includes(role.toLowerCase())) {
      const bForm = document.getElementById("budgetEntryForm");
      bForm.classList.remove("hidden");
      bForm.classList.add("flex");
    }

    await Promise.all([
      loadPortalBudget(clubId),
      loadOfficerQa(clubId),
    ]);
  } catch (err) {
    toastMsg("Error", err.message, "error");
    return;
  }

  // Save Mission & Vision
  document.getElementById("portalShowcaseForm").addEventListener("submit", async (e) => {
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

  // Save Schedule & Contact (FR-15)
  document.getElementById("clubContactSettingsForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await callApi(`/api/clubs/${clubId}/showcase`, {
        method: "PUT",
        body: JSON.stringify({
          mission: club.mission || "",
          vision: club.vision || "",
          meetingSchedule: document.getElementById("settingsSchedule").value.trim(),
          contactEmail: document.getElementById("settingsContact").value.trim(),
        }),
      });
      club = res.club || club;
      toastMsg("Saved", "Schedule & contact updated.", "check_circle");
    } catch (err) {
      toastMsg("Error", err.message, "error");
    }
  });

  // Upload Banner (FR-15)
  document.getElementById("clubBannerForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = document.getElementById("bannerFileInput").files[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      toastMsg("File too large", "Banner must be under 2 MB.", "warning");
      return;
    }

    const formData = new FormData();
    formData.append("banner", file);
    try {
      await callApi(`/api/clubs/${clubId}/banner`, { method: "POST", body: formData });
      toastMsg("Uploaded", "Club banner updated.", "check_circle");
    } catch (err) {
      toastMsg("Upload failed", err.message, "error");
    }
  });

  // Toggle Recruitment Status (FR-15)
  document.getElementById("saveRecruitmentBtn").addEventListener("click", async () => {
    try {
      const res = await callApi(`/api/clubs/${clubId}/recruitment`, {
        method: "PATCH",
        body: JSON.stringify({
          recruitmentStatus: document.getElementById("recruitmentSelect").value,
        }),
      });
      club = res.club || club;
      toastMsg("Updated", "Recruitment status changed.", "check_circle");
    } catch (err) {
      toastMsg("Error", err.message, "error");
    }
  });

  // Publish Announcement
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

  // Pin / Delete Announcement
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

  // Add Budget Entry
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

  // Officer Answer / Resolve Q&A (FR-14)
  document.getElementById("officerQaList").addEventListener("click", async (e) => {
    const replyBtn = e.target.closest(".qa-reply-btn");
    const resolveBtn = e.target.closest(".qa-resolve-btn");
    try {
      if (replyBtn) {
        const qaId = replyBtn.dataset.id;
        const input = document.querySelector(`.qa-reply-input[data-id="${qaId}"]`);
        await callApi(`/api/clubs/${clubId}/qa/${qaId}/answer`, {
          method: "POST",
          body: JSON.stringify({ answerText: input.value.trim() }),
        });
        toastMsg("Replied", "Answer saved.", "check_circle");
        loadOfficerQa(clubId);
      } else if (resolveBtn) {
        const qaId = resolveBtn.dataset.id;
        await callApi(`/api/clubs/${clubId}/qa/${qaId}/resolve`, {
          method: "PATCH",
          body: JSON.stringify({ isResolved: resolveBtn.dataset.resolved === "1" }),
        });
        loadOfficerQa(clubId);
      }
    } catch (err) {
      toastMsg("Error", err.message, "error");
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setupShowcasePage();
  setupPortalPage();
});

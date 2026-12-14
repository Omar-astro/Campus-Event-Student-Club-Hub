// ============================================================================
// Zewail Pulse — Student Dashboard Frontend Script Template (FR-04)
// Target Page: src/views/dashboard.html
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-38] Dashboard Feed Hydration, Unread Badges & Fast Pass Modal Logic
// What needs to be built here:
// - On page load: fetch GET /api/students/me/dashboard.
// - Hydrate Welcome Banner (#welcomeTitle, #welcomeSubtitle, #currentDateLabel) and 4 KPI cards
//   (#kpiRegisteredCount, #kpiActiveClubsCount, #kpiBookmarkedCount, #kpiPendingCount).
// - Render chronological cards inside #scheduleTimelineList for confirmed registrations (with Digital Ticket
//   ticketCode, capacity progress bar, Fast Pass QR trigger, Withdraw button calling DELETE /api/events/:id/register)
//   and bookmarked events (with 24h alert indicator and Remove Bookmark button).
// - Render empty-state discovery recommendations when student has 0 events/clubs (UC-04 Ext 2a).
// - Render active/pending memberships in #myClubsSidebar (linking officers to club-portal.html).
// - Render unread announcement/Q&A badges in #unreadBadgesList; clicking calls POST /api/students/me/badges/clear.
// - Wire #fastPassModal to dynamically render the selected registration's ticketCode & event details.

(() => {
  let dashboardState = null;

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function openFastPassModal(registration) {
    const modal = document.getElementById("fastPassModal");
    const meta = document.getElementById("fastPassEventMeta");
    const ticketBox = document.getElementById("fastPassTicketBox");
    if (!modal || !meta || !ticketBox) return;

    if (!registration) {
      meta.textContent = "No active event registration selected.";
      ticketBox.innerHTML = `<p class="font-body-sm text-on-surface-variant">Register for an upcoming event to generate your Digital Fast Pass.</p>`;
    } else {
      meta.textContent = `${registration.title || "Campus Event"} · ${registration.venueName || "Zewail City Campus"}`;
      ticketBox.innerHTML = `
        <div class="flex flex-col items-center gap-2 py-2">
          <span class="material-symbols-outlined text-primary text-[48px]">qr_code_2</span>
          <span class="font-label-sm uppercase tracking-wider text-on-surface-variant">Ticket Code</span>
          <span class="font-headline-md font-mono font-bold text-primary tracking-widest">${escapeHtml(registration.ticketCode || "PENDING")}</span>
          <span class="font-caption text-on-surface-variant">${escapeHtml(registration.startTime || "")}</span>
        </div>`;
    }

    modal.classList.remove("hidden");
  }

  function closeFastPassModal() {
    const modal = document.getElementById("fastPassModal");
    if (modal) modal.classList.add("hidden");
  }

  function renderScheduleTimeline(data) {
    const container = document.getElementById("scheduleTimelineList");
    const badge = document.getElementById("scheduleCountBadge");
    if (!container) return;

    const regs = Array.isArray(data.active_registrations) ? data.active_registrations : [];
    const bookmarks = Array.isArray(data.bookmarked_events) ? data.bookmarked_events : [];
    const clubs = Array.isArray(data.club_memberships) ? data.club_memberships : [];

    if (badge) {
      badge.textContent = `${regs.length + bookmarks.length} items`;
    }

    if (regs.length === 0 && bookmarks.length === 0) {
      const recEvents = data.discovery_recommendations?.events || [];
      const recClubs = data.discovery_recommendations?.clubs || [];
      if (clubs.length === 0 && (recEvents.length > 0 || recClubs.length > 0)) {
        container.innerHTML = `
          <div class="bg-surface-container-lowest rounded-xl p-space-lg shadow-sm space-y-space-md">
            <h3 class="font-headline-md font-bold text-primary">Recommended for You</h3>
            <p class="font-body-sm text-on-surface-variant">Your schedule is currently empty. Discover upcoming campus events and active clubs:</p>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-space-md">
              ${recEvents
                .map(
                  (ev) => `
                    <a href="events.html" class="p-space-md rounded-lg bg-surface-container-low hover:bg-surface-container block">
                      <span class="font-label-sm text-secondary uppercase">Event</span>
                      <p class="font-title-sm font-bold text-primary mt-1">${escapeHtml(ev.title)}</p>
                      <p class="font-caption text-on-surface-variant">${escapeHtml(ev.startTime || "")}</p>
                    </a>`
                )
                .join("")}
              ${recClubs
                .map(
                  (c) => `
                    <a href="clubs.html" class="p-space-md rounded-lg bg-surface-container-low hover:bg-surface-container block">
                      <span class="font-label-sm text-secondary uppercase">${escapeHtml(c.category || "Club")}</span>
                      <p class="font-title-sm font-bold text-primary mt-1">${escapeHtml(c.name)}</p>
                    </a>`
                )
                .join("")}
            </div>
          </div>`;
      } else {
        container.innerHTML = `
          <div class="bg-surface-container-lowest rounded-xl p-space-lg shadow-sm text-center">
            <p class="font-body-md text-on-surface-variant">No upcoming registrations or bookmarks yet.</p>
            <a href="events.html" class="inline-block mt-3 px-4 py-2 rounded-full bg-secondary text-on-secondary font-label-sm font-semibold">Browse Upcoming Events</a>
          </div>`;
      }
      return;
    }

    const regCards = regs
      .map((reg, idx) => {
        const cap = Number(reg.capacity ?? reg.maxCapacity) || 0;
        const count = Number(reg.registeredCount) || 0;
        const pct = cap > 0 ? Math.min(100, Math.round((count / cap) * 100)) : 0;
        const venueText =
          reg.venueName ||
          [reg.buildingName, reg.roomNumber].filter(Boolean).join(" · ") ||
          "Campus Venue";
        const metaText =
          cap > 0
            ? `${count}/${cap} seats filled`
            : [reg.eventDate, reg.category].filter(Boolean).join(" · ") || "Confirmed seat";
        const progressHtml =
          cap > 0
            ? `<div class="w-full h-2 bg-surface-container rounded-full overflow-hidden">
              <div class="h-full bg-secondary rounded-full" style="width: ${pct}%"></div>
            </div>`
            : "";
        return `
          <article class="bg-surface-container-lowest rounded-xl p-space-lg shadow-sm flex flex-col gap-space-sm">
            <div class="flex items-start justify-between gap-space-md">
              <div>
                <span class="px-2.5 py-0.5 rounded-full bg-secondary/15 text-secondary font-label-sm font-semibold">Confirmed RSVP</span>
                <h3 class="font-headline-md font-bold text-primary mt-1">${escapeHtml(reg.title)}</h3>
                <p class="font-body-sm text-on-surface-variant">${escapeHtml(reg.startTime || "")} · ${escapeHtml(venueText)}</p>
              </div>
              <span class="font-mono font-semibold text-primary bg-surface-container-low px-3 py-1 rounded-lg">${escapeHtml(reg.ticketCode || "")}</span>
            </div>
            ${progressHtml}
            <div class="flex items-center justify-between pt-2">
              <span class="font-caption text-on-surface-variant">${escapeHtml(metaText)}</span>
              <div class="flex items-center gap-space-sm">
                <button type="button" data-fastpass-index="${idx}" class="px-3 py-1.5 rounded-full bg-primary text-on-primary font-label-sm font-semibold">Fast Pass</button>
                <button type="button" data-withdraw-event="${reg.eventID}" class="px-3 py-1.5 rounded-full bg-surface-container-low hover:bg-error-container text-error font-label-sm font-semibold">Withdraw</button>
              </div>
            </div>
          </article>`;
      })
      .join("");

    const bookmarkCards = bookmarks
      .map(
        (bm) => `
          <article class="bg-surface-container-lowest rounded-xl p-space-lg shadow-sm flex items-center justify-between gap-space-md">
            <div>
              <span class="px-2.5 py-0.5 rounded-full bg-surface-container text-primary font-label-sm font-semibold">Bookmarked</span>
              <h3 class="font-headline-md font-bold text-primary mt-1">${escapeHtml(bm.title)}</h3>
              <p class="font-body-sm text-on-surface-variant">${escapeHtml(bm.startTime || "")}</p>
            </div>
            <button type="button" data-remove-bookmark="${bm.eventID}" class="px-3 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant hover:text-error font-label-sm font-semibold">Remove</button>
          </article>`
      )
      .join("");

    container.innerHTML = regCards + bookmarkCards;

    container.querySelectorAll("[data-fastpass-index]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const reg = regs[Number(btn.getAttribute("data-fastpass-index"))];
        openFastPassModal(reg);
      });
    });

    container.querySelectorAll("[data-withdraw-event]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const eventId = btn.getAttribute("data-withdraw-event");
        try {
          await window.apiRequest(`/api/events/${eventId}/register`, { method: "DELETE" });
          window.showToast("Registration Withdrawn", "Your seat has been released.", "info");
          await loadDashboard();
        } catch (err) {
          window.showToast("Withdraw Failed", err.message || "Could not withdraw from event.", "error");
        }
      });
    });

    container.querySelectorAll("[data-remove-bookmark]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const eventId = btn.getAttribute("data-remove-bookmark");
        try {
          await window.apiRequest(`/api/events/${eventId}/bookmark`, { method: "DELETE" });
          window.showToast("Bookmark Removed", "Event removed from your bookmarks.", "info");
          await loadDashboard();
        } catch (err) {
          window.showToast("Action Failed", err.message || "Could not remove bookmark.", "error");
        }
      });
    });
  }

  function renderClubsSidebar(data) {
    const sidebar = document.getElementById("myClubsSidebar");
    if (!sidebar) return;

    const memberships = Array.isArray(data.club_memberships) ? data.club_memberships : [];
    if (memberships.length === 0) {
      sidebar.innerHTML = `<p class="font-body-sm text-on-surface-variant">You have not joined any clubs yet. <a class="text-secondary underline" href="clubs.html">Browse clubs</a></p>`;
      return;
    }

    sidebar.innerHTML = memberships
      .map((m) => {
        const clubId = m.clubID ?? m.club_id;
        const clubName = m.name || m.clubName || `Club #${clubId}`;
        const role = m.officerRoleTitle || m.role || "MEMBER";
        const isOfficer = m.status === "ACTIVE" && role && role !== "MEMBER";
        const portalLink = isOfficer
          ? `<a href="club-portal.html?id=${encodeURIComponent(clubId)}" class="font-label-sm text-secondary hover:underline">Officer Portal</a>`
          : "";
        return `
          <div class="p-space-sm rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
            <div>
              <p class="font-title-sm font-semibold text-primary">${escapeHtml(clubName)}</p>
              <p class="font-caption text-on-surface-variant">${escapeHtml(role)} · ${escapeHtml(m.status || "ACTIVE")}</p>
            </div>
            ${portalLink}
          </div>`;
      })
      .join("");
  }

  function renderUnreadBadges(data) {
    const list = document.getElementById("unreadBadgesList");
    if (!list) return;

    const announcements = data.unread_announcements?.items || [];
    const qas = data.answered_qa_badges?.items || [];

    if (announcements.length === 0 && qas.length === 0) {
      list.innerHTML = `<p class="font-body-sm text-on-surface-variant">All caught up! No unread club alerts or Q&amp;A answers.</p>`;
      return;
    }

    const annHtml = announcements
      .map(
        (item) => `
          <button type="button" data-clear-type="announcements" data-clear-id="${item.announcementID ?? item.clubID ?? ""}" class="w-full text-left p-space-sm rounded-lg bg-surface-container-low hover:bg-surface-container flex items-center justify-between gap-2">
            <div>
              <span class="font-label-sm text-secondary font-semibold">Announcement</span>
              <p class="font-body-sm text-primary">${escapeHtml(item.title || "New club update")}</p>
            </div>
            <span class="font-caption text-secondary">Mark Read</span>
          </button>`
      )
      .join("");

    const qaHtml = qas
      .map(
        (item) => `
          <button type="button" data-clear-type="qa" data-clear-id="${item.qaID ?? item.eventID ?? ""}" class="w-full text-left p-space-sm rounded-lg bg-surface-container-low hover:bg-surface-container flex items-center justify-between gap-2">
            <div>
              <span class="font-label-sm text-secondary font-semibold">Q&amp;A Answered</span>
              <p class="font-body-sm text-primary">${escapeHtml(item.question || "Your question was answered")}</p>
            </div>
            <span class="font-caption text-secondary">Mark Read</span>
          </button>`
      )
      .join("");

    list.innerHTML = annHtml + qaHtml;

    list.querySelectorAll("[data-clear-type]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const type = btn.getAttribute("data-clear-type");
        const rawId = btn.getAttribute("data-clear-id");
        const payload = rawId ? { type, id: Number(rawId) || rawId } : { type };
        try {
          await window.apiRequest("/api/students/me/badges/clear", {
            method: "POST",
            body: JSON.stringify(payload),
          });
          await loadDashboard();
        } catch (err) {
          window.showToast("Update Failed", err.message || "Could not clear badge.", "error");
        }
      });
    });
  }

  async function loadDashboard() {
    let profileRes = null;
    try {
      profileRes = await window.apiRequest("/api/students/me", { method: "GET" });
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        window.location.replace("login.html");
        return;
      }
    }

    const data = await window.apiRequest("/api/students/me/dashboard", { method: "GET" });
    dashboardState = data;

    const fullName = profileRes?.student?.fullName || "Student";
    const dateLabel = document.getElementById("currentDateLabel");
    const welcomeTitle = document.getElementById("welcomeTitle");
    const welcomeSubtitle = document.getElementById("welcomeSubtitle");

    if (dateLabel) {
      dateLabel.textContent = new Date().toLocaleDateString("en-US", {
        weekday: "long",
        month: "short",
        day: "numeric",
        year: "numeric",
      });
    }
    if (welcomeTitle) welcomeTitle.textContent = `Welcome back, ${fullName}!`;

    const regs = data.active_registrations || [];
    const clubs = data.club_memberships || [];
    const bookmarks = data.bookmarked_events || [];
    const activeClubs = clubs.filter((c) => c.status === "ACTIVE").length;
    const pendingClubs = clubs.filter((c) => c.status === "PENDING").length;

    if (welcomeSubtitle) {
      welcomeSubtitle.textContent = `You have ${regs.length} upcoming event registration(s), ${activeClubs} active club(s), and ${data.total_unread_badges || 0} unread alert(s).`;
    }

    const setText = (id, value) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(value);
    };
    setText("kpiRegisteredCount", regs.length);
    setText("kpiActiveClubsCount", activeClubs);
    setText("kpiBookmarkedCount", bookmarks.length);
    setText("kpiPendingCount", pendingClubs);

    renderScheduleTimeline(data);
    renderClubsSidebar(data);
    renderUnreadBadges(data);
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const viewQrBtn = document.getElementById("viewQrSummaryBtn");
    const closeBtn = document.getElementById("closeFastPassModal");
    const doneBtn = document.getElementById("confirmDismissPass");
    const modal = document.getElementById("fastPassModal");

    if (viewQrBtn) {
      viewQrBtn.addEventListener("click", () => {
        const firstReg = dashboardState?.active_registrations?.[0] || null;
        openFastPassModal(firstReg);
      });
    }
    if (closeBtn) closeBtn.addEventListener("click", closeFastPassModal);
    if (doneBtn) doneBtn.addEventListener("click", closeFastPassModal);
    if (modal) {
      modal.addEventListener("click", (e) => {
        if (e.target === modal) closeFastPassModal();
      });
    }

    try {
      await loadDashboard();
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        window.location.replace("login.html");
        return;
      }
      window.showToast("Dashboard Error", err.message || "Could not load dashboard.", "error");
    }
  });
})();

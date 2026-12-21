/* =========================================================================
 * [B2-04] BONUS 2: View JS for SRS v2.0 Evolution
 * - FR-25 (Omar Ashraf): Strategy-Powered Personalized Event Recommendations widget.
 * - FR-21..FR-24: Teammate placeholder notes preserved below.
 * ========================================================================= */

(() => {
  const STRATEGY_LABELS = {
    major: "By My Major",
    club: "By My Clubs",
    popularity: "Trending",
  };

  function escapeHtml(value) {
    const div = document.createElement("div");
    div.textContent = value == null ? "" : String(value);
    return div.innerHTML;
  }

  function updateStrategyButtons(activeStrategy) {
    const badge = document.getElementById("recActiveStrategyBadge");
    if (badge) {
      badge.textContent = STRATEGY_LABELS[activeStrategy] || activeStrategy;
    }

    document.querySelectorAll("[data-rec-strategy]").forEach((btn) => {
      const isSelected = btn.getAttribute("data-rec-strategy") === activeStrategy;
      btn.className = isSelected
        ? "px-3 py-1 rounded-full text-xs font-semibold bg-primary text-on-primary transition-colors"
        : "px-3 py-1 rounded-full text-xs font-semibold bg-surface-container text-on-surface-variant hover:text-on-surface transition-colors";
      btn.setAttribute("aria-pressed", isSelected ? "true" : "false");
    });
  }

  function renderRecommendations(items) {
    const list = document.getElementById("recommendedEventsList");
    if (!list) return;

    if (!Array.isArray(items) || items.length === 0) {
      list.innerHTML = `<p class="font-body-sm text-on-surface-variant">No upcoming approved events to recommend yet.</p>`;
      return;
    }

    list.innerHTML = items
      .slice(0, 4)
      .map((ev) => {
        const venue = [ev.buildingName, ev.roomNumber].filter(Boolean).join(" ") || "Campus TBA";
        return `
          <a href="event-details.html?id=${encodeURIComponent(ev.eventID)}"
             class="block p-3 rounded-lg bg-surface-container-low hover:bg-surface-container transition-colors">
            <div class="flex items-center justify-between gap-2">
              <span class="font-caption text-[11px] font-semibold uppercase tracking-wide text-secondary">${escapeHtml(ev.category || "Event")}</span>
              <span class="font-caption text-[11px] text-on-surface-variant">${escapeHtml(ev.eventDate || "")}</span>
            </div>
            <p class="font-title-sm font-semibold text-primary mt-0.5">${escapeHtml(ev.title)}</p>
            <p class="font-caption text-on-surface-variant mt-0.5">${escapeHtml(ev.recommendationReason || venue)}</p>
          </a>`;
      })
      .join("");
  }

  async function loadRecommendations(strategy = "major") {
    const list = document.getElementById("recommendedEventsList");
    if (!list) return;

    updateStrategyButtons(strategy);
    try {
      const data = await window.apiRequest(
        `/api/events/recommendations?strategy=${encodeURIComponent(strategy)}&limit=4`
      );
      renderRecommendations(data.recommendations || []);
    } catch (err) {
      list.innerHTML = `<p class="font-body-sm text-error">${escapeHtml(
        err.message || "Could not load recommendations."
      )}</p>`;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const panel = document.getElementById("recommendedEventsPanel");
    if (!panel) return;

    panel.querySelectorAll("[data-rec-strategy]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const chosen = btn.getAttribute("data-rec-strategy") || "major";
        loadRecommendations(chosen);
      });
    });

    loadRecommendations("major");
  });
})();

/* =========================================================================
 * Teammate [B2-04] Slots to wire later:
 * - FR-21 (event-details.html): Waitlist join/leave + FIFO position badge.
 * - FR-22 (event-details.html): 1–5 star feedback picker + reviews feed.
 * - FR-23 (proposals.html / proposals.js): Edit & Resubmit PENDING/REJECTED/WITHDRAWN proposals.
 * - FR-24 (club-portal.html): Budget spending categories & threshold alert banner.
 * ========================================================================= */

/* FR-21 (Abdelrahman Rabee): waitlist button and queue position on event-details.html */

document.addEventListener("event-details:rendered", async ({ detail: event }) => {
  const button = document.getElementById("waitlistBtn");
  if (!button) return;
  button.classList.add("hidden");
  if (event.isRegistered || event.capacityStatus !== "Full") return;

  const url = `/api/events/${encodeURIComponent(event.eventID)}/waitlist`;
  const show = (position) => {
    button.textContent = position ? `Leave Waitlist (you are #${position})` : "Join Waitlist";
    button.onclick = async () => {
      button.disabled = true;
      try {
        const data = await window.apiRequest(url, { method: position ? "DELETE" : "POST" });
        show(data.position);
      } catch (err) {
        window.showToast("Waitlist", err.message, "error");
      } finally {
        button.disabled = false;
      }
    };
    button.classList.remove("hidden");
  };

  try {
    show((await window.apiRequest(url)).position);
  } catch (err) {

  }
});

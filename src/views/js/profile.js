// ============================================================================
// Zewail Pulse — Student Profile Frontend Script Template (FR-03)
// Target Page: src/views/profile.html
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-36] Profile Hydration, Metadata Update & <2MB JPG/PNG Avatar Upload Logic
// What needs to be built here:
// - On page load: fetch GET /api/students/me (and dashboard counts) to populate read-only fields
//   (#profileFullName, #profileStudentId, #profileEmail), editable fields (#phoneInput, #majorSelect,
//   #cohortInput, #bioTextarea), avatar image (#profileAvatarImg), and quick stats (#statActiveClubs, #statEventRsvps).
// - Live character counter on #bioTextarea enforcing max 500 characters.
// - Save Changes button (#saveProfileBtn): validate cohortYear (2020-2030) and phone format,
//   send PUT /api/students/me, and show success/error toast.
// - Discard Changes button (#discardBtn): revert editable fields back to last fetched server state.
// - Avatar Upload (#avatarFileInput): client-side check for image/jpeg or image/png and size < 2MB (Scenario 3.2),
//   upload via multipart FormData POST /api/students/me/avatar, and refresh avatar preview & header thumbnail.

(() => {
  const MAX_AVATAR_BYTES = 2 * 1024 * 1024;
  const ALLOWED_TYPES = new Set(["image/jpeg", "image/png"]);
  const PHONE_RE = /^[+\d][\d\s-]{6,14}$/;
  const DEFAULT_AVATAR =
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'%3E%3Crect width='120' height='120' fill='%23e2e8f0'/%3E%3Ccircle cx='60' cy='46' r='22' fill='%2394a3b8'/%3E%3Cpath d='M24 106c6-20 22-30 36-30s30 10 36 30' fill='%2394a3b8'/%3E%3C/svg%3E";

  let lastSavedState = {
    phoneNumber: "",
    major: "",
    cohortYear: "",
    bio: "",
  };

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function updateBioCounter() {
    const bioInput = document.getElementById("bioTextarea");
    const counter = document.getElementById("charCount");
    if (!bioInput || !counter) return;
    counter.textContent = `${bioInput.value.length} / 500`;
  }

  function applyEditableState(state) {
    const phoneInput = document.getElementById("phoneInput");
    const majorSelect = document.getElementById("majorSelect");
    const cohortInput = document.getElementById("cohortInput");
    const bioTextarea = document.getElementById("bioTextarea");

    if (phoneInput) phoneInput.value = state.phoneNumber || "";
    if (majorSelect) majorSelect.value = state.major || "";
    if (cohortInput) cohortInput.value = state.cohortYear || "";
    if (bioTextarea) bioTextarea.value = state.bio || "";
    updateBioCounter();
  }

  function setAvatarPreview(url) {
    const src = url || DEFAULT_AVATAR;
    const avatarImg = document.getElementById("profileAvatarImg");
    const headerAvatarImg = document.getElementById("headerAvatarImg");
    if (avatarImg) avatarImg.src = src;
    if (headerAvatarImg) headerAvatarImg.src = src;
  }

  function renderProfile(student, email) {
    const cardName = document.getElementById("profileCardName");
    const cardSubtitle = document.getElementById("profileCardSubtitle");
    const cardIdBadge = document.getElementById("profileCardIdBadge");
    const fullNameInput = document.getElementById("profileFullName");
    const studentIdInput = document.getElementById("profileStudentId");
    const emailInput = document.getElementById("profileEmail");

    if (cardName) cardName.textContent = student.fullName || "";
    if (cardSubtitle) {
      const parts = [student.major || "Undeclared Major", student.cohortYear ? `Class of ${student.cohortYear}` : ""].filter(Boolean);
      cardSubtitle.textContent = parts.join(" · ");
    }
    if (cardIdBadge) cardIdBadge.textContent = student.studentID || "";
    if (fullNameInput) fullNameInput.value = student.fullName || "";
    if (studentIdInput) studentIdInput.value = student.studentID || "";
    if (emailInput) emailInput.value = email || "";

    setAvatarPreview(student.profilePicture);

    lastSavedState = {
      phoneNumber: student.phoneNumber || "",
      major: student.major || "",
      cohortYear: student.cohortYear != null ? String(student.cohortYear) : "",
      bio: student.bio || "",
    };
    applyEditableState(lastSavedState);
  }

  function renderDashboardStats(dashboard) {
    const quickStats = document.getElementById("profileQuickStats");
    const clubsList = document.getElementById("clubAffiliationsList");
    const memberships = Array.isArray(dashboard.club_memberships) ? dashboard.club_memberships : [];
    const registrations = Array.isArray(dashboard.active_registrations) ? dashboard.active_registrations : [];
    const activeClubsCount = memberships.filter((m) => m.status === "ACTIVE").length;

    if (quickStats) {
      quickStats.innerHTML = `
        <div class="p-space-sm rounded-lg bg-surface-container-low">
          <span class="font-headline-md font-bold text-primary block" id="statActiveClubs">${activeClubsCount}</span>
          <span class="font-caption text-on-surface-variant">Active Clubs</span>
        </div>
        <div class="p-space-sm rounded-lg bg-surface-container-low">
          <span class="font-headline-md font-bold text-primary block" id="statEventRsvps">${registrations.length}</span>
          <span class="font-caption text-on-surface-variant">Event RSVPs</span>
        </div>`;
    }

    if (clubsList) {
      if (memberships.length === 0) {
        clubsList.innerHTML = `<p class="font-body-sm text-on-surface-variant">No club affiliations yet. Explore student clubs to join!</p>`;
      } else {
        clubsList.innerHTML = memberships
          .map((m) => {
            const clubId = m.clubID ?? m.club_id;
            const clubName = m.name || m.clubName || `Club #${clubId}`;
            const role = m.officerRoleTitle || m.role || "MEMBER";
            return `
              <div class="p-space-sm rounded-lg bg-surface-container-low flex items-center justify-between">
                <div>
                  <p class="font-title-sm font-semibold text-primary">${escapeHtml(clubName)}</p>
                  <p class="font-caption text-on-surface-variant">${escapeHtml(role)} · ${escapeHtml(m.status || "ACTIVE")}</p>
                </div>
                <span class="px-2.5 py-1 rounded-full bg-surface-container text-primary font-label-sm">${escapeHtml(m.status || "ACTIVE")}</span>
              </div>`;
          })
          .join("");
      }
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    try {
      const profileRes = await window.apiRequest("/api/students/me", { method: "GET" });
      renderProfile(profileRes.student || {}, profileRes.email || "");
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        window.location.replace("login.html");
        return;
      }
      window.showToast("Load Failed", err.message || "Could not load student profile.", "error");
    }

    try {
      const dashRes = await window.apiRequest("/api/students/me/dashboard", { method: "GET" });
      renderDashboardStats(dashRes || {});
    } catch (_err) {
      renderDashboardStats({});
    }

    const bioTextarea = document.getElementById("bioTextarea");
    if (bioTextarea) {
      bioTextarea.addEventListener("input", updateBioCounter);
    }

    const discardBtn = document.getElementById("discardBtn");
    if (discardBtn) {
      discardBtn.addEventListener("click", () => {
        applyEditableState(lastSavedState);
        window.showToast("Changes Discarded", "Reverted to last saved profile state.", "info");
      });
    }

    const saveProfileBtn = document.getElementById("saveProfileBtn");
    if (saveProfileBtn) {
      saveProfileBtn.addEventListener("click", async () => {
        const phoneNumber = (document.getElementById("phoneInput")?.value || "").trim();
        const major = document.getElementById("majorSelect")?.value || "";
        const cohortRaw = (document.getElementById("cohortInput")?.value || "").trim();
        const bio = (bioTextarea?.value || "").trim();

        if (phoneNumber && !PHONE_RE.test(phoneNumber)) {
          window.showToast("Invalid Phone", "Please enter a valid contact phone number.", "error");
          return;
        }

        let cohortYear = null;
        if (cohortRaw) {
          cohortYear = Number(cohortRaw);
          if (!Number.isInteger(cohortYear) || cohortYear < 2020 || cohortYear > 2030) {
            window.showToast("Invalid Cohort Year", "Cohort year must be between 2020 and 2030.", "error");
            return;
          }
        }

        try {
          const res = await window.apiRequest("/api/students/me", {
            method: "PUT",
            body: JSON.stringify({
              phoneNumber: phoneNumber || null,
              major: major || null,
              cohortYear,
              bio: bio || null,
            }),
          });
          const email = document.getElementById("profileEmail")?.value || "";
          renderProfile(res.student || {}, email);
          window.showToast("Profile Updated", "Your profile changes have been saved.", "success");
        } catch (err) {
          window.showToast("Save Failed", err.message || "Could not update profile.", "error");
        }
      });
    }

    const uploadAvatarBtn = document.getElementById("uploadAvatarBtn");
    const avatarFileInput = document.getElementById("avatarFileInput");
    if (uploadAvatarBtn && avatarFileInput) {
      uploadAvatarBtn.addEventListener("click", () => avatarFileInput.click());
      avatarFileInput.addEventListener("change", async () => {
        const file = avatarFileInput.files?.[0];
        if (!file) return;

        if (!ALLOWED_TYPES.has(file.type)) {
          window.showToast("Invalid File Type", "Only JPEG and PNG images are allowed.", "error");
          avatarFileInput.value = "";
          return;
        }
        if (file.size > MAX_AVATAR_BYTES) {
          window.showToast("File Too Large", "Avatar image must be 2MB or smaller.", "error");
          avatarFileInput.value = "";
          return;
        }

        const formData = new FormData();
        formData.append("avatar", file);

        try {
          const res = await window.apiRequest("/api/students/me/avatar", {
            method: "POST",
            body: formData,
          });
          setAvatarPreview(res.profilePicture);
          window.showToast("Avatar Updated", "Your profile photo has been updated.", "success");
        } catch (err) {
          window.showToast("Upload Failed", err.message || "Could not upload avatar.", "error");
        } finally {
          avatarFileInput.value = "";
        }
      });
    }
  });
})();

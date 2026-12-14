// ============================================================================
// Zewail Pulse — Authentication & Registration Frontend Script Template (FR-01, FR-02)
// Target Pages: src/views/login.html & src/views/index.html
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-34] Login, Registration, Lockout Timer & Password Reset Client Logic
// What needs to be built here:
// - Load live campus preview summary (e.g. next open event & active club count) into left showcase panel
//   via public GET /api/events and GET /api/clubs (replaces hardcoded demo cards).
// - Wire mode tabs switching between "Sign In" (FR-02), "Create Account" (FR-01), and "Reset Password" (FR-02).
// - Sign In form (#loginForm): validate @zewailcity.edu.eg domain indicator (#domainBadge), toggle password visibility,
//   submit POST /api/auth/login -> on 200 redirect to dashboard.html; on 423 Locked start live 15-minute
//   countdown timer in #lockoutBanner; on 401 update #attemptsCounter and show generic error toast.
// - Registration form (#registerForm): validate 9-digit studentID (^202\d{6}$), @zewailcity.edu.eg email,
//   and live password complexity checklist (8+ chars, 1 uppercase, 1 digit, 1 symbol);
//   submit POST /api/auth/register -> on 201 redirect immediately to dashboard.html (instant activation FR-01).
// - Forgot / Reset Password flow: submit POST /api/auth/request-reset with email, and when ?token= is in URL,
//   submit POST /api/auth/reset-password with new password.

(() => {
  const EMAIL_DOMAIN = "@zewailcity.edu.eg";
  const STUDENT_ID_RE = /^202\d{6}$/;

  let lockoutTimerId = null;
  let failedAttemptCount = 0;

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function switchPanel(mode) {
    const signInPanel = document.getElementById("signInPanel");
    const registerPanel = document.getElementById("registerPanel");
    const resetPanel = document.getElementById("resetPasswordPanel");
    const tabSignInBtn = document.getElementById("tabSignInBtn");
    const tabRegisterBtn = document.getElementById("tabRegisterBtn");

    if (!signInPanel || !registerPanel || !resetPanel) return;

    signInPanel.classList.toggle("hidden", mode !== "signin");
    registerPanel.classList.toggle("hidden", mode !== "register");
    resetPanel.classList.toggle("hidden", mode !== "reset");

    if (tabSignInBtn && tabRegisterBtn) {
      const signInActive = mode === "signin";
      const registerActive = mode === "register";
      tabSignInBtn.classList.toggle("bg-primary-container", signInActive);
      tabSignInBtn.classList.toggle("text-on-primary", signInActive);
      tabSignInBtn.classList.toggle("text-on-surface-variant", !signInActive);

      tabRegisterBtn.classList.toggle("bg-primary-container", registerActive);
      tabRegisterBtn.classList.toggle("text-on-primary", registerActive);
      tabRegisterBtn.classList.toggle("text-on-surface-variant", !registerActive);
    }
  }

  function startLockoutCountdown(seconds) {
    const banner = document.getElementById("lockoutBanner");
    if (!banner) return;

    if (lockoutTimerId) {
      clearInterval(lockoutTimerId);
    }

    let remaining = Math.max(1, Number(seconds) || 900);
    banner.classList.remove("hidden");

    const render = () => {
      const mins = Math.floor(remaining / 60);
      const secs = String(remaining % 60).padStart(2, "0");
      banner.textContent = `Account temporarily locked. Try again in ${mins}:${secs}.`;
      if (remaining <= 0) {
        clearInterval(lockoutTimerId);
        lockoutTimerId = null;
        banner.classList.add("hidden");
      }
      remaining -= 1;
    };

    render();
    lockoutTimerId = setInterval(render, 1000);
  }

  function updatePasswordChecklist(password) {
    const list = document.getElementById("passwordChecklist");
    if (!list) return false;

    const rules = {
      length: password.length >= 8,
      upper: /[A-Z]/.test(password),
      digit: /\d/.test(password),
      symbol: /[^A-Za-z0-9]/.test(password),
    };

    Object.entries(rules).forEach(([rule, passed]) => {
      const item = list.querySelector(`[data-rule="${rule}"]`);
      if (!item) return;
      item.classList.toggle("text-secondary", passed);
      item.classList.toggle("font-semibold", passed);
      item.classList.toggle("text-on-surface-variant", !passed);
    });

    return Object.values(rules).every(Boolean);
  }

  async function loadLivePulsePreview() {
    const termLabel = document.getElementById("termBannerLabel");
    if (termLabel) {
      const now = new Date();
      termLabel.textContent = `Academic Year ${now.getFullYear()} · Live Campus Pulse`;
    }

    const grid = document.getElementById("loginPulsePreviewGrid");
    if (!grid) return;

    let events = [];
    let clubs = [];
    try {
      const evData = await window.apiRequest("/api/events", { method: "GET" });
      events = Array.isArray(evData.events) ? evData.events : [];
    } catch (_err) {
      events = [];
    }

    try {
      const clubData = await window.apiRequest("/api/clubs", { method: "GET" });
      clubs = Array.isArray(clubData.clubs) ? clubData.clubs : [];
    } catch (_err) {
      clubs = [];
    }

    const nextEvent = events[0];
    const featuredClub = clubs[0];

    const eventCard = nextEvent
      ? (() => {
          const cap = Number(nextEvent.capacity ?? nextEvent.maxCapacity) || 0;
          const reg = Number(nextEvent.registeredCount) || 0;
          const pct = cap > 0 ? Math.min(100, Math.round((reg / cap) * 100)) : 0;
          const venueText =
            nextEvent.venueName ||
            [nextEvent.buildingName, nextEvent.roomNumber].filter(Boolean).join(" · ") ||
            "Zewail City Campus";
          return `
            <div class="p-space-md rounded-xl bg-surface-container-lowest/10 backdrop-blur-md text-on-primary">
              <span class="font-label-sm uppercase tracking-wider text-secondary-fixed">Next Featured Event</span>
              <h3 class="font-title-md font-bold mt-1">${escapeHtml(nextEvent.title)}</h3>
              <p class="font-caption text-primary-fixed-dim mt-1">${escapeHtml(venueText)}</p>
              <div class="w-full h-1.5 bg-surface-container-lowest/20 rounded-full mt-3 overflow-hidden">
                <div class="h-full bg-secondary-fixed rounded-full" style="width: ${pct}%"></div>
              </div>
              <span class="font-caption text-primary-fixed-dim mt-1 block">${pct}% Capacity (${reg}/${cap || "Open"})</span>
            </div>`;
        })()
      : `
        <div class="p-space-md rounded-xl bg-surface-container-lowest/10 backdrop-blur-md text-on-primary">
          <span class="font-label-sm uppercase tracking-wider text-secondary-fixed">Campus Events</span>
          <h3 class="font-title-md font-bold mt-1">Explore Upcoming Seminars</h3>
          <p class="font-caption text-primary-fixed-dim mt-1">Sign in to RSVP and unlock your Digital Fast Pass.</p>
        </div>`;

    const clubCard = featuredClub
      ? `
        <div class="p-space-md rounded-xl bg-surface-container-lowest/10 backdrop-blur-md text-on-primary">
          <span class="font-label-sm uppercase tracking-wider text-secondary-fixed">${escapeHtml(featuredClub.category || "Student Club")}</span>
          <h3 class="font-title-md font-bold mt-1">${escapeHtml(featuredClub.name)}</h3>
          <p class="font-caption text-primary-fixed-dim mt-1">${Number(featuredClub.activeMemberCount ?? featuredClub.memberCount) || 0} Active Members</p>
        </div>`
      : `
        <div class="p-space-md rounded-xl bg-surface-container-lowest/10 backdrop-blur-md text-on-primary">
          <span class="font-label-sm uppercase tracking-wider text-secondary-fixed">Student Organizations</span>
          <h3 class="font-title-md font-bold mt-1">${clubs.length} Active Campus Clubs</h3>
          <p class="font-caption text-primary-fixed-dim mt-1">Connect with academic, technical, and cultural clubs.</p>
        </div>`;

    grid.innerHTML = eventCard + clubCard;
  }

  document.addEventListener("DOMContentLoaded", () => {
    loadLivePulsePreview();

    const tabSignInBtn = document.getElementById("tabSignInBtn");
    const tabRegisterBtn = document.getElementById("tabRegisterBtn");
    const forgotPasswordBtn = document.getElementById("forgotPasswordBtn");
    const backToSignInBtn = document.getElementById("backToSignInBtn");

    if (tabSignInBtn) tabSignInBtn.addEventListener("click", () => switchPanel("signin"));
    if (tabRegisterBtn) tabRegisterBtn.addEventListener("click", () => switchPanel("register"));
    if (forgotPasswordBtn) forgotPasswordBtn.addEventListener("click", () => switchPanel("reset"));
    if (backToSignInBtn) backToSignInBtn.addEventListener("click", () => switchPanel("signin"));

    const emailInput = document.getElementById("studentEmail");
    const domainBadge = document.getElementById("domainBadge");
    if (emailInput && domainBadge) {
      emailInput.addEventListener("input", () => {
        const valid = emailInput.value.trim().toLowerCase().endsWith(EMAIL_DOMAIN);
        domainBadge.classList.toggle("hidden", !valid);
        domainBadge.classList.toggle("inline-flex", valid);
      });
    }

    const togglePassBtn = document.getElementById("togglePassBtn");
    const passInput = document.getElementById("studentPassword");
    const togglePassIcon = document.getElementById("togglePassIcon");
    if (togglePassBtn && passInput && togglePassIcon) {
      togglePassBtn.addEventListener("click", () => {
        const isPassword = passInput.type === "password";
        passInput.type = isPassword ? "text" : "password";
        togglePassIcon.textContent = isPassword ? "visibility_off" : "visibility";
      });
    }

    const loginForm = document.getElementById("loginForm");
    if (loginForm) {
      loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const email = (emailInput?.value || "").trim().toLowerCase();
        const password = passInput?.value || "";

        if (!email.endsWith(EMAIL_DOMAIN)) {
          window.showToast("Invalid Email", `Email must end with ${EMAIL_DOMAIN}.`, "error");
          return;
        }

        try {
          await window.apiRequest("/api/auth/login", {
            method: "POST",
            body: JSON.stringify({ email, password }),
          });
          window.location.href = "dashboard.html";
        } catch (err) {
          if (err.status === 423) {
            startLockoutCountdown(err.data?.retryAfterSeconds || 900);
          } else if (err.status === 401) {
            failedAttemptCount += 1;
            const counter = document.getElementById("attemptsCounter");
            if (counter) counter.textContent = `${failedAttemptCount} / 5 failed`;
          }
          window.showToast("Sign In Failed", err.message || "Invalid email or password.", "error");
        }
      });
    }

    const regPassword = document.getElementById("regPassword");
    if (regPassword) {
      regPassword.addEventListener("input", () => updatePasswordChecklist(regPassword.value));
    }

    const registerForm = document.getElementById("registerForm");
    if (registerForm) {
      registerForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const studentID = (document.getElementById("regStudentId")?.value || "").trim();
        const fullName = (document.getElementById("regFullName")?.value || "").trim();
        const email = (document.getElementById("regEmail")?.value || "").trim().toLowerCase();
        const password = regPassword?.value || "";
        const confirmPassword = document.getElementById("regConfirmPassword")?.value || "";

        if (!STUDENT_ID_RE.test(studentID)) {
          window.showToast("Invalid Student ID", "Student ID must be 9 digits starting with 202.", "error");
          return;
        }
        if (!email.endsWith(EMAIL_DOMAIN)) {
          window.showToast("Invalid Email", `Email must end with ${EMAIL_DOMAIN}.`, "error");
          return;
        }
        if (!updatePasswordChecklist(password)) {
          window.showToast("Weak Password", "Please satisfy all password complexity rules.", "error");
          return;
        }
        if (password !== confirmPassword) {
          window.showToast("Password Mismatch", "Passwords do not match.", "error");
          return;
        }

        try {
          await window.apiRequest("/api/auth/register", {
            method: "POST",
            body: JSON.stringify({ studentID, fullName, email, password }),
          });
          window.showToast("Welcome to Zewail Pulse", "Account activated!", "success");
          window.location.href = "dashboard.html";
        } catch (err) {
          window.showToast("Registration Failed", err.message || "Could not create account.", "error");
        }
      });
    }

    const params = new URLSearchParams(window.location.search);
    const resetToken = params.get("reset_token") || params.get("token");
    const requestResetForm = document.getElementById("requestResetForm");
    const confirmResetForm = document.getElementById("confirmResetForm");
    const resetTokenInput = document.getElementById("resetTokenInput");
    const resetPanelSubtitle = document.getElementById("resetPanelSubtitle");

    if (resetToken && requestResetForm && confirmResetForm) {
      switchPanel("reset");
      requestResetForm.classList.add("hidden");
      confirmResetForm.classList.remove("hidden");
      if (resetTokenInput) resetTokenInput.value = resetToken;
      if (resetPanelSubtitle) resetPanelSubtitle.textContent = "Choose a new strong password for your account.";
    }

    if (requestResetForm) {
      requestResetForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const email = (document.getElementById("resetRequestEmail")?.value || "").trim().toLowerCase();
        try {
          const res = await window.apiRequest("/api/auth/request-reset", {
            method: "POST",
            body: JSON.stringify({ email }),
          });
          window.showToast("Reset Link Sent", res.message || "Check your institutional email.", "success");
        } catch (err) {
          window.showToast("Request Failed", err.message || "Could not send reset email.", "error");
        }
      });
    }

    if (confirmResetForm) {
      confirmResetForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const token = resetTokenInput?.value || "";
        const newPassword = document.getElementById("resetNewPassword")?.value || "";
        const confirmNewPassword = document.getElementById("resetConfirmNewPassword")?.value || "";

        if (newPassword !== confirmNewPassword) {
          window.showToast("Password Mismatch", "Passwords do not match.", "error");
          return;
        }

        try {
          const res = await window.apiRequest("/api/auth/reset-password", {
            method: "POST",
            body: JSON.stringify({ token, newPassword }),
          });
          window.showToast("Password Updated", res.message || "You can now sign in.", "success");
          switchPanel("signin");
        } catch (err) {
          window.showToast("Reset Failed", err.message || "Invalid or expired token.", "error");
        }
      });
    }
  });
})();

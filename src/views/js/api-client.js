// ============================================================================
// Zewail Pulse — Shared Frontend API Client & Navbar Hydration Template
// Reference: SDD Figure 4.1 (View -> Controller REST/JSON) & SRS NFR-4
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-30] Centralized Fetch Wrapper, Header Hydration, Dropdowns & Toast System
// What needs to be built here:
// - Implement apiRequest(endpoint, options) using fetch(..., { credentials: 'include' }):
//   set 'Content-Type': 'application/json' unless body is FormData; normalize HTTP errors
//   (400, 401, 403, 404, 409, 423, 500) into friendly user messages (no raw stack traces).
// - Implement showToast(title, message, iconName) driving #toastNotification across all pages.
// - On DOMContentLoaded (on authenticated pages):
//   1) Call GET /api/auth/me; if 401 on protected page, redirect to login.html;
//   2) Populate #headerUserName, #headerUserSubtitle, #headerUserAvatar, #dropdownUserName,
//      #dropdownUserEmail, #dropdownUserRole in the universal top-right header & dropdown;
//   3) Wire #notifBellBtn, #userProfileBtn dropdown toggles and Sign Out -> POST /api/auth/logout;
//   4) Wire #headerSearchInput Enter key to navigate to events.html?q=...;
//   5) Hydrate #notifDropdown unread count & items from GET /api/students/me/dashboard (FR-04).

const FRIENDLY_ERRORS = {
  400: 'Invalid request. Please check your input.',
  401: 'Please sign in to continue.',
  403: 'You do not have permission to perform this action.',
  404: 'The requested item was not found.',
  409: 'This action conflicts with existing data.',
  423: 'Account is temporarily locked. Please try again later.',
  500: 'Something went wrong on the server. Please try again.',
  503: 'Service is temporarily unavailable. Please try again.',
};

async function apiRequest(endpoint, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(endpoint, {
    ...options,
    headers,
    credentials: 'include',
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      data.error ||
      data.message ||
      FRIENDLY_ERRORS[response.status] ||
      'Request failed. Please try again.';
    const error = new Error(message);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

let toastTimer = null;

function showToast(title, message, iconName = 'info') {
  const toast = document.getElementById('toastNotification');
  if (!toast) return;

  const iconEl = document.getElementById('toastIcon');
  const titleEl = document.getElementById('toastTitle');
  const messageEl = document.getElementById('toastMessage');

  if (iconEl) iconEl.textContent = iconName;
  if (titleEl) titleEl.textContent = title;
  if (messageEl) messageEl.textContent = message;

  toast.classList.remove('translate-y-32', 'opacity-0', 'pointer-events-none');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toast.classList.add('translate-y-32', 'opacity-0', 'pointer-events-none');
  }, 3500);
}

function getInitials(name) {
  if (!name) return 'ZP';
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('');
}

function populateUserHeader(user) {
  const name = user.fullName || user.email || 'Student';
  const subtitle = user.studentId
    ? `${user.major || 'Student'} • ${user.studentId}`
    : user.role || 'Member';

  const setText = (id, value) => {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
  };

  setText('headerUserName', name);
  setText('headerUserSubtitle', subtitle);
  setText('dropdownUserName', name);
  setText('dropdownUserEmail', user.email || '');
  setText('dropdownUserRole', user.role || 'STUDENT');

  const avatarEl = document.getElementById('headerUserAvatar');
  if (avatarEl) {
    if (user.profilePicture) {
      avatarEl.innerHTML = `<img src="${user.profilePicture}" alt="${name}" class="w-full h-full object-cover rounded-full" />`;
    } else {
      avatarEl.textContent = getInitials(name);
    }
  }
}

function wireHeaderControls() {
  const notifBtn = document.getElementById('notifBellBtn');
  const notifDropdown = document.getElementById('notifDropdown');
  const profileBtn = document.getElementById('userProfileBtn');
  const profileDropdown = document.getElementById('userProfileDropdown');

  if (notifBtn && notifDropdown) {
    notifBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      notifDropdown.classList.toggle('hidden');
      if (profileDropdown) profileDropdown.classList.add('hidden');
    });
  }

  if (profileBtn && profileDropdown) {
    profileBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      profileDropdown.classList.toggle('hidden');
      if (notifDropdown) notifDropdown.classList.add('hidden');
    });
  }

  document.addEventListener('click', () => {
    if (notifDropdown) notifDropdown.classList.add('hidden');
    if (profileDropdown) profileDropdown.classList.add('hidden');
  });

  const logoutBtn =
    document.getElementById('logoutBtn') ||
    document.getElementById('signOutBtn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', async () => {
      try {
        await apiRequest('/api/auth/logout', { method: 'POST' });
      } finally {
        window.location.href = 'login.html';
      }
    });
  }

  const searchInput = document.getElementById('headerSearchInput');
  if (searchInput) {
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && searchInput.value.trim()) {
        window.location.href = `events.html?q=${encodeURIComponent(
          searchInput.value.trim()
        )}`;
      }
    });
  }
}

async function hydrateNotifications() {
  const notifDropdown = document.getElementById('notifDropdown');
  if (!notifDropdown) return;

  try {
    const dashboard = await apiRequest('/api/students/me/dashboard');
    const items = dashboard.notifications || [];
    const badge = document.getElementById('notifUnreadCount');

    if (badge) {
      badge.textContent = items.length;
      badge.classList.toggle('hidden', items.length === 0);
    }

    if (items.length === 0) {
      notifDropdown.innerHTML =
        '<p class="p-3 text-sm text-gray-500">No new notifications.</p>';
      return;
    }

    notifDropdown.innerHTML = items
      .map(
        (item) =>
          `<div class="p-3 border-b last:border-b-0 text-sm"><p class="font-medium">${item.title || 'Update'}</p><p class="text-gray-500">${item.message || ''}</p></div>`
      )
      .join('');
  } catch {
    // Keep page functional if notifications fail to load
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  const page = window.location.pathname.split('/').pop() || 'index.html';
  const isPublicPage = page === 'login.html' || page === 'index.html';

  wireHeaderControls();

  if (isPublicPage) return;

  try {
    const me = await apiRequest('/api/auth/me');
    const user = me.user || me;
    window.currentUser = user;
    populateUserHeader(user);
    await hydrateNotifications();
  } catch (err) {
    if (err.status === 401) {
      window.location.href = 'login.html';
    }
  }
});

window.apiRequest = apiRequest;
window.showToast = showToast;


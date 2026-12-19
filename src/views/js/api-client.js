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
  const studentCode = user.studentID || user.studentId;
  const subtitle = studentCode
    ? `${user.major || 'Student'} • ${studentCode}`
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

  injectRoleNavLinks(user);
}

function injectRoleNavLinks(user) {
  const role = String((user && user.role) || '').toUpperCase();
  const page = window.location.pathname.split('/').pop() || 'index.html';
  const topNav = document.querySelector('header nav');
  const dropdown = document.getElementById('userProfileDropdown');
  const logoutBtn = document.getElementById('logoutBtn') || document.getElementById('signOutBtn');

  const addNavLink = (id, href, label, icon) => {
    if (topNav && !document.getElementById(id) && !topNav.querySelector(`a[href="${href}"]`)) {
      const a = document.createElement('a');
      a.id = id;
      a.href = href;
      const isCurrent = page === href;
      a.className = isCurrent
        ? 'px-space-md py-space-xs bg-primary-container text-on-primary font-semibold rounded-full shadow-sm'
        : 'px-space-md py-space-xs rounded-full font-label-md text-on-surface-variant hover:text-on-surface';
      if (isCurrent) a.setAttribute('aria-current', 'page');
      a.textContent = label;
      topNav.appendChild(a);
    }

    const dropdownId = `${id}Dropdown`;
    if (dropdown && !document.getElementById(dropdownId) && !dropdown.querySelector(`a[href="${href}"]`)) {
      const a = document.createElement('a');
      a.id = dropdownId;
      a.href = href;
      a.className = 'flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-on-surface hover:bg-surface-container-low';
      a.innerHTML = `<span class="material-symbols-outlined text-[18px]">${icon}</span>${label}`;
      if (logoutBtn && logoutBtn.parentNode === dropdown) {
        dropdown.insertBefore(a, logoutBtn);
      } else {
        dropdown.appendChild(a);
      }
    }
  };

  if (role === 'ADMIN') {
    addNavLink('navAdminConsoleLink', 'admin.html', 'Admin Console', 'admin_panel_settings');
    const notifWrapper = document.getElementById('notifBellBtn')?.closest('.relative');
    if (notifWrapper) notifWrapper.classList.add('hidden');
    if (dropdown) {
      dropdown.querySelectorAll('a[href="profile.html"], a[href="dashboard.html"]').forEach((el) => {
        el.classList.add('hidden');
      });
    }
  } else if (role === 'STUDENT') {
    addNavLink('navFoundClubLink', 'charter.html', 'Found a Club', 'workspace_premium');
  }
  syncMobileNavMenu();
}

function syncMobileNavMenu() {
  const menu = document.getElementById('mobileNavDropdown');
  const topNav = document.querySelector('header nav');
  if (!menu || !topNav) return;

  const page = window.location.pathname.split('/').pop() || 'index.html';
  const links = Array.from(topNav.querySelectorAll('a[href]'));
  menu.innerHTML = links
    .map((a) => {
      const href = a.getAttribute('href') || '#';
      const active = page === href;
      return `<a href="${href}" class="block px-3 py-2 rounded-lg text-sm font-medium ${
        active
          ? 'bg-primary-container text-on-primary font-semibold'
          : 'text-on-surface hover:bg-surface-container-low'
      }">${a.textContent.trim()}</a>`;
    })
    .join('');
}

function wireHeaderControls() {
  const mobileNavBtn = document.getElementById('mobileNavBtn');
  const mobileNavDropdown = document.getElementById('mobileNavDropdown');
  const notifBtn = document.getElementById('notifBellBtn');
  const notifDropdown = document.getElementById('notifDropdown');
  const profileBtn = document.getElementById('userProfileBtn');
  const profileDropdown = document.getElementById('userProfileDropdown');

  if (mobileNavBtn && mobileNavDropdown) {
    mobileNavBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      syncMobileNavMenu();
      mobileNavDropdown.classList.toggle('hidden');
      if (notifDropdown) notifDropdown.classList.add('hidden');
      if (profileDropdown) profileDropdown.classList.add('hidden');
    });
  }

  if (notifBtn && notifDropdown) {
    notifBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      notifDropdown.classList.toggle('hidden');
      if (profileDropdown) profileDropdown.classList.add('hidden');
      if (mobileNavDropdown) mobileNavDropdown.classList.add('hidden');
    });
  }

  if (profileBtn && profileDropdown) {
    profileBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      profileDropdown.classList.toggle('hidden');
      if (notifDropdown) notifDropdown.classList.add('hidden');
      if (mobileNavDropdown) mobileNavDropdown.classList.add('hidden');
    });
  }

  if (!window._zpHeaderClickBound) {
    window._zpHeaderClickBound = true;
    document.addEventListener('click', () => {
      const n = document.getElementById('notifDropdown');
      const p = document.getElementById('userProfileDropdown');
      const m = document.getElementById('mobileNavDropdown');
      if (n) n.classList.add('hidden');
      if (p) p.classList.add('hidden');
      if (m) m.classList.add('hidden');
    });
  }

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

let _authMePromise = null;
let _dashboardPromise = null;
const _clubDetailPromises = new Map();

function getAuthMeOnce(forceRefresh = false) {
  if (!forceRefresh && _authMePromise) return _authMePromise;
  _authMePromise = apiRequest('/api/auth/me').catch((err) => {
    _authMePromise = null;
    throw err;
  });
  return _authMePromise;
}

function getMyDashboardOnce(forceRefresh = false) {
  if (!forceRefresh && _dashboardPromise) return _dashboardPromise;
  _dashboardPromise = apiRequest('/api/students/me/dashboard').catch((err) => {
    _dashboardPromise = null;
    throw err;
  });
  return _dashboardPromise;
}

function getClubDetailOnce(clubId, forceRefresh = false) {
  const key = String(clubId);
  if (!forceRefresh && _clubDetailPromises.has(key)) {
    return _clubDetailPromises.get(key);
  }
  const req = apiRequest(`/api/clubs/${encodeURIComponent(key)}`).catch((err) => {
    _clubDetailPromises.delete(key);
    throw err;
  });
  _clubDetailPromises.set(key, req);
  return req;
}

async function hydrateNotifications() {
  const notifDropdown = document.getElementById('notifDropdown');
  if (!notifDropdown) return;

  try {
    const dashboard = await getMyDashboardOnce();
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

function renderGlobalHeaderControls() {
  const container = document.getElementById('globalHeaderControls');
  if (!container || container.children.length > 0) return;

  container.innerHTML = `
    <div class="relative hidden md:block w-64">
      <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-[20px]">search</span>
      <input id="headerSearchInput" type="text" placeholder="Search events..." class="w-full h-10 pl-10 pr-4 rounded-full bg-surface-container-low text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-secondary" />
    </div>
    <div class="relative xl:hidden">
      <button id="mobileNavBtn" type="button" aria-label="Navigation Menu" class="w-10 h-10 rounded-full bg-surface-container-low hover:bg-surface-container flex items-center justify-center text-primary">
        <span class="material-symbols-outlined text-[22px]">menu</span>
      </button>
      <div id="mobileNavDropdown" class="hidden absolute right-0 mt-2 w-52 bg-surface-container-lowest rounded-xl shadow-xl border border-outline-variant/30 z-50 p-2 space-y-1"></div>
    </div>
    <div class="relative">
      <button id="notifBellBtn" type="button" aria-label="Notifications" class="relative w-10 h-10 rounded-full bg-surface-container-low hover:bg-surface-container flex items-center justify-center text-primary">
        <span class="material-symbols-outlined text-[22px]">notifications</span>
        <span id="notifUnreadCount" class="hidden absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-secondary text-on-secondary text-[11px] font-bold flex items-center justify-center">0</span>
      </button>
      <div id="notifDropdown" class="hidden absolute right-0 mt-2 w-72 bg-surface-container-lowest rounded-xl shadow-xl border border-outline-variant/30 z-50 overflow-hidden"></div>
    </div>
    <div class="relative">
      <button id="userProfileBtn" type="button" class="flex items-center gap-2.5 pl-1.5 pr-3 py-1 rounded-full bg-surface-container-low hover:bg-surface-container transition-colors">
        <div id="headerUserAvatar" class="w-8 h-8 rounded-full bg-primary text-on-primary font-semibold text-xs flex items-center justify-center overflow-hidden">ZP</div>
        <div class="hidden sm:flex flex-col text-left">
          <span id="headerUserName" class="font-label-sm font-semibold text-primary leading-tight">Student</span>
          <span id="headerUserSubtitle" class="font-caption text-[11px] text-on-surface-variant leading-tight">Zewail City</span>
        </div>
        <span class="material-symbols-outlined text-[18px] text-on-surface-variant">expand_more</span>
      </button>
      <div id="userProfileDropdown" class="hidden absolute right-0 mt-2 w-60 bg-surface-container-lowest rounded-xl shadow-xl border border-outline-variant/30 z-50 p-2">
        <div class="px-3 py-2 border-b border-outline-variant/30 mb-1">
          <p id="dropdownUserName" class="font-title-sm font-semibold text-primary truncate">Student</p>
          <p id="dropdownUserEmail" class="font-caption text-on-surface-variant truncate"></p>
          <span id="dropdownUserRole" class="inline-block mt-1 px-2 py-0.5 rounded-full bg-secondary/15 text-secondary text-[10px] font-bold uppercase">STUDENT</span>
        </div>
        <a href="profile.html" class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-on-surface hover:bg-surface-container-low">
          <span class="material-symbols-outlined text-[18px]">person</span>
          My Profile
        </a>
        <a href="dashboard.html" class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-on-surface hover:bg-surface-container-low">
          <span class="material-symbols-outlined text-[18px]">dashboard</span>
          Dashboard
        </a>
        <button id="logoutBtn" type="button" class="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-error hover:bg-error-container/30 mt-1">
          <span class="material-symbols-outlined text-[18px]">logout</span>
          Sign Out
        </button>
      </div>
    </div>
  `;
}

function renderGuestHeaderControls() {
  const container = document.getElementById('globalHeaderControls');
  if (!container) return;

  container.innerHTML = `
    <div class="relative hidden md:block w-64">
      <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-[20px]">search</span>
      <input id="headerSearchInput" type="text" placeholder="Search events..." class="w-full h-10 pl-10 pr-4 rounded-full bg-surface-container-low text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-secondary" />
    </div>
    <div class="relative xl:hidden">
      <button id="mobileNavBtn" type="button" aria-label="Navigation Menu" class="w-10 h-10 rounded-full bg-surface-container-low hover:bg-surface-container flex items-center justify-center text-primary">
        <span class="material-symbols-outlined text-[22px]">menu</span>
      </button>
      <div id="mobileNavDropdown" class="hidden absolute right-0 mt-2 w-52 bg-surface-container-lowest rounded-xl shadow-xl border border-outline-variant/30 z-50 p-2 space-y-1"></div>
    </div>
    <a href="login.html" class="px-4 sm:px-5 py-2 rounded-full bg-primary text-on-primary font-label-sm font-semibold hover:opacity-90 transition-opacity whitespace-nowrap">
      Sign In
    </a>
  `;
  wireHeaderControls();
  syncMobileNavMenu();
}

document.addEventListener('DOMContentLoaded', async () => {
  const page = window.location.pathname.split('/').pop() || 'index.html';
  const authOnlyPublicPages = new Set(['login.html', 'index.html']);
  const browsablePublicPages = new Set([
    'events.html',
    'event-details.html',
    'clubs.html',
    'club-showcase.html',
  ]);

  if (authOnlyPublicPages.has(page)) {
    renderGlobalHeaderControls();
    wireHeaderControls();
    syncMobileNavMenu();
    return;
  }

  renderGlobalHeaderControls();
  wireHeaderControls();
  syncMobileNavMenu();

  try {
    const me = await getAuthMeOnce();
    const user = { ...(me.user || me), ...(me.student || me.profile || {}) };
    window.currentUser = user;
    populateUserHeader(user);
    if (String(user.role || '').toUpperCase() === 'STUDENT') {
      await hydrateNotifications();
    }
  } catch (err) {
    if (err.status === 401) {
      if (browsablePublicPages.has(page)) {
        renderGuestHeaderControls();
        return;
      }
      window.location.href = 'login.html';
    }
  }
});

window.apiRequest = apiRequest;
window.showToast = showToast;
window.getAuthMeOnce = getAuthMeOnce;
window.getMyDashboardOnce = getMyDashboardOnce;
window.getClubDetailOnce = getClubDetailOnce;



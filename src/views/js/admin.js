/* =========================================================================
 * [P5-34] View JS: Admin Governance Console Wiring (FR-17, FR-19, FR-20)
 * Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
 * ========================================================================= */

const STATUS_BADGE = {
  PENDING: 'bg-surface-container-high text-primary',
  APPROVED: 'bg-secondary-container text-on-secondary-container',
  REVISION_REQUESTED: 'bg-amber-100 text-amber-800',
  REJECTED: 'bg-error-container text-on-error-container',
};

let feedbackSubmitHandler = null;

function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function safeUrl(raw) {
  if (!raw) return null;
  try {
    const url = new URL(String(raw), window.location.origin);
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null;
  } catch {
    return null;
  }
}

function switchTab(tabName) {
  document.querySelectorAll('.admin-tab-btn').forEach((btn) => {
    const active = btn.dataset.tab === tabName;
    btn.setAttribute('aria-selected', String(active));
    btn.classList.toggle('bg-primary-container', active);
    btn.classList.toggle('text-on-primary', active);
    btn.classList.toggle('shadow-sm', active);
    btn.classList.toggle('text-on-surface-variant', !active);
  });

  document.querySelectorAll('.admin-tab-panel').forEach((panel) => {
    panel.classList.toggle('hidden', panel.id !== `tab-${tabName}`);
  });
}

function openFeedbackModal({ title, subtitle, placeholder, required = true, submitLabel = 'Submit', onSubmit }) {
  const modal = document.getElementById('adminFeedbackModal');
  const titleEl = document.getElementById('feedbackModalTitle');
  const subtitleEl = document.getElementById('feedbackModalSubtitle');
  const inputEl = document.getElementById('feedbackModalInput');
  const errorEl = document.getElementById('feedbackModalError');
  const confirmBtn = document.getElementById('confirmFeedbackBtn');

  titleEl.textContent = title;
  subtitleEl.textContent = subtitle || '';
  inputEl.value = '';
  inputEl.placeholder = placeholder || 'Enter details...';
  errorEl.classList.add('hidden');
  errorEl.textContent = '';
  confirmBtn.textContent = submitLabel;

  feedbackSubmitHandler = async () => {
    const text = inputEl.value.trim();
    if (required && !text) {
      errorEl.textContent = 'This field is required before submitting.';
      errorEl.classList.remove('hidden');
      return;
    }
    try {
      confirmBtn.disabled = true;
      await onSubmit(text);
      modal.classList.add('hidden');
      feedbackSubmitHandler = null;
    } catch (err) {
      errorEl.textContent = err.message || 'Action failed.';
      errorEl.classList.remove('hidden');
    } finally {
      confirmBtn.disabled = false;
    }
  };

  modal.classList.remove('hidden');
  inputEl.focus();
}

function wireFeedbackModal() {
  const modal = document.getElementById('adminFeedbackModal');
  document.getElementById('cancelFeedbackModal').addEventListener('click', () => {
    modal.classList.add('hidden');
    feedbackSubmitHandler = null;
  });
  document.getElementById('confirmFeedbackBtn').addEventListener('click', () => {
    if (feedbackSubmitHandler) feedbackSubmitHandler();
  });
}

// -------------------------------------------------------------------------
// FR-17: Proposals Queue & Emergency Event Cancellation
// -------------------------------------------------------------------------

async function loadProposals() {
  const status = document.getElementById('proposalStatusFilter').value || 'PENDING';
  const container = document.getElementById('proposalsQueueList');
  const data = await apiRequest(`/api/admin/proposals?status=${encodeURIComponent(status)}`);
  const proposals = data.proposals || [];

  if (status === 'PENDING') {
    document.getElementById('kpiPendingProposals').textContent = proposals.length;
  }

  if (proposals.length === 0) {
    container.innerHTML = `<p class="text-sm text-on-surface-variant col-span-full py-4">No ${esc(status.toLowerCase())} event proposals found.</p>`;
    return;
  }

  container.innerHTML = proposals
    .map((p) => {
      const badgeClass = STATUS_BADGE[p.status] || STATUS_BADGE.PENDING;
      const capWarn = Number(p.expectedAttendance) > Number(p.seatingCapacity);
      const actions =
        p.status === 'PENDING'
          ? `
            <div class="flex flex-wrap gap-2 mt-4 pt-3 border-t border-outline-variant/30">
              <button type="button" data-action="approve-proposal" data-id="${p.proposalID}" class="px-3.5 py-1.5 rounded-full bg-secondary text-on-secondary text-xs font-semibold hover:bg-secondary/90">Approve &amp; Commit</button>
              <button type="button" data-action="reject-proposal" data-id="${p.proposalID}" data-title="${esc(p.title)}" class="px-3.5 py-1.5 rounded-full bg-error-container text-on-error-container text-xs font-semibold hover:opacity-90">Reject with Feedback</button>
            </div>`
          : '';

      return `
        <article class="p-4 rounded-xl bg-surface-container-low border border-outline-variant/40 flex flex-col justify-between">
          <div>
            <div class="flex items-start justify-between gap-2">
              <div>
                <h3 class="font-bold text-primary text-base">${esc(p.title)}</h3>
                <p class="text-xs text-secondary font-semibold">${esc(p.clubName || 'Club #' + p.club_id)} • ${esc(p.category || 'GENERAL')}</p>
              </div>
              <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold ${badgeClass}">${esc(p.status)}</span>
            </div>
            <p class="text-xs text-on-surface-variant mt-2">${esc(p.description || 'No description provided.')}</p>
            <div class="mt-3 text-xs text-on-surface grid grid-cols-2 gap-1.5">
              <span><strong>Date:</strong> ${esc(p.requestedDate)} (${esc(p.startTime)}–${esc(p.endTime)})</span>
              <span><strong>Venue:</strong> ${esc(p.buildingName)} ${esc(p.roomNumber)}</span>
              <span class="${capWarn ? 'text-error font-semibold' : ''}"><strong>Expected:</strong> ${esc(p.expectedAttendance)} / ${esc(p.seatingCapacity)} seats</span>
              ${p.adminFeedback ? `<span class="col-span-2 text-on-surface-variant"><strong>Feedback:</strong> ${esc(p.adminFeedback)}</span>` : ''}
            </div>
          </div>
          ${actions}
        </article>`;
    })
    .join('');
}

async function loadActiveEvents() {
  const tbody = document.getElementById('activeEventsCancelList');
  const data = await apiRequest('/api/events');
  const events = data.events || [];

  if (events.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="py-4 text-sm text-on-surface-variant">No approved upcoming events found.</td></tr>';
    return;
  }

  tbody.innerHTML = events
    .map(
      (ev) => `
      <tr>
        <td class="py-3 pr-4 font-semibold text-primary">${esc(ev.title)}</td>
        <td class="py-3 pr-4 text-xs text-on-surface-variant">${esc(ev.hostName || 'University Administration')}</td>
        <td class="py-3 pr-4 text-xs">${esc(ev.eventDate)} ${esc(String(ev.startTime || '').slice(0, 5))} • ${esc(ev.buildingName)} ${esc(ev.roomNumber)}</td>
        <td class="py-3 pr-4 text-xs">${esc(ev.registeredCount ?? 0)} / ${esc(ev.capacity)}</td>
        <td class="py-3 text-right">
          <button type="button" data-action="cancel-event" data-id="${ev.eventID}" data-title="${esc(ev.title)}" class="px-3 py-1.5 rounded-full bg-error-container text-on-error-container text-xs font-semibold hover:opacity-90">
            Cancel Event (Broadcast Alert)
          </button>
        </td>
      </tr>`
    )
    .join('');
}

// -------------------------------------------------------------------------
// FR-19: Club Charter Review & Activation
// -------------------------------------------------------------------------

async function loadCharters() {
  const status = document.getElementById('charterStatusFilter').value || 'PENDING';
  const container = document.getElementById('chartersQueueList');
  const data = await apiRequest(`/api/admin/charters?status=${encodeURIComponent(status)}`);
  const charters = data.charters || [];

  if (status === 'PENDING') {
    document.getElementById('kpiPendingCharters').textContent = charters.length;
  }

  if (charters.length === 0) {
    container.innerHTML = `<p class="text-sm text-on-surface-variant col-span-full py-4">No ${esc(status.toLowerCase())} charter requests found.</p>`;
    return;
  }

  container.innerHTML = charters
    .map((c) => {
      const badgeClass = STATUS_BADGE[c.status] || STATUS_BADGE.PENDING;
      const docLink = safeUrl(c.constitutionDocUrl);
      const actions =
        c.status === 'PENDING'
          ? `
            <div class="flex flex-wrap gap-2 mt-4 pt-3 border-t border-outline-variant/30">
              <button type="button" data-action="approve-charter" data-id="${c.charterID}" class="px-3.5 py-1.5 rounded-full bg-secondary text-on-secondary text-xs font-semibold hover:bg-secondary/90">Approve &amp; Provision Club</button>
              <button type="button" data-action="revision-charter" data-id="${c.charterID}" data-title="${esc(c.proposedClubName)}" class="px-3.5 py-1.5 rounded-full bg-amber-100 text-amber-900 text-xs font-semibold">Request Revision</button>
              <button type="button" data-action="reject-charter" data-id="${c.charterID}" data-title="${esc(c.proposedClubName)}" class="px-3.5 py-1.5 rounded-full bg-error-container text-on-error-container text-xs font-semibold">Reject</button>
            </div>`
          : '';

      return `
        <article class="p-4 rounded-xl bg-surface-container-low border border-outline-variant/40 flex flex-col justify-between">
          <div>
            <div class="flex items-start justify-between gap-2">
              <div>
                <h3 class="font-bold text-primary text-base">${esc(c.proposedClubName)}</h3>
                <p class="text-xs text-secondary font-semibold">${esc(c.category)} • Submitted ${esc(c.submittedAt)}</p>
              </div>
              <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold ${badgeClass}">${esc(c.status)}</span>
            </div>
            <p class="text-xs text-on-surface-variant mt-2">${esc(c.mission)}</p>
            <div class="mt-3 text-xs text-on-surface space-y-1">
              <p><strong>Founder:</strong> ${esc(c.founderName || c.founder_id)} (${esc(c.founderEmail || c.founder_id)})</p>
              <p><strong>Faculty Advisor:</strong> ${esc(c.advisorName)} (${esc(c.advisorEmail)})</p>
              ${docLink ? `<p><a href="${esc(docLink)}" target="_blank" rel="noopener noreferrer" class="text-secondary underline font-medium">View Constitution Document</a></p>` : ''}
              ${c.feedbackNotes ? `<p class="text-on-surface-variant"><strong>Reviewer Notes:</strong> ${esc(c.feedbackNotes)}</p>` : ''}
            </div>
          </div>
          ${actions}
        </article>`;
    })
    .join('');
}

// -------------------------------------------------------------------------
// FR-20: Venues, Official Events, Q&A Moderation, Admins & Audit Log
// -------------------------------------------------------------------------

async function loadVenues() {
  const select = document.getElementById('officialVenueSelect');
  let data;
  try {
    data = await apiRequest('/api/venues');
  } catch {
    data = await apiRequest('/api/admin/venues');
  }
  const venues = data.venues || [];
  select.innerHTML = venues
    .map(
      (v) =>
        `<option value="${v.venueID}">${esc(v.buildingName)} • ${esc(v.roomNumber)} (Cap: ${esc(v.seatingCapacity)})</option>`
    )
    .join('');
}

async function loadQaThreads() {
  const includeHidden = document.getElementById('qaIncludeHidden').checked;
  const container = document.getElementById('qaModerationList');
  const data = await apiRequest(`/api/admin/qa?include_hidden=${includeHidden}`);
  const threads = data.questions || [];

  if (threads.length === 0) {
    container.innerHTML = '<p class="text-sm text-on-surface-variant py-4">No Q&amp;A threads available.</p>';
    return;
  }

  container.innerHTML = threads
    .map((q) => {
      const hiddenBadge = q.isHidden
        ? '<span class="px-2 py-0.5 rounded-full bg-error-container text-on-error-container text-[11px] font-bold">HIDDEN</span>'
        : '<span class="px-2 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-[11px] font-bold">VISIBLE</span>';
      const hideBtn = !q.isHidden
        ? `<button type="button" data-action="hide-qa" data-id="${q.qaID}" class="px-3.5 py-1.5 rounded-full bg-error-container text-on-error-container text-xs font-semibold">Hide Post</button>`
        : '';

      return `
        <article class="p-4 rounded-xl bg-surface-container-low border border-outline-variant/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="space-y-1">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-xs font-bold text-secondary">${esc(q.clubName || 'Club #' + q.club_id)}</span>
              ${hiddenBadge}
              <span class="text-xs text-on-surface-variant">Asked by ${esc(q.askerName || q.student_id)} on ${esc(q.askedDate)}</span>
            </div>
            <p class="text-sm font-medium text-primary">${esc(q.questionText)}</p>
            ${q.answerText ? `<p class="text-xs text-on-surface-variant"><strong>Reply:</strong> ${esc(q.answerText)}</p>` : ''}
          </div>
          <div class="flex-shrink-0">${hideBtn}</div>
        </article>`;
    })
    .join('');
}

async function loadAdmins() {
  const container = document.getElementById('adminAccountsList');
  const data = await apiRequest('/api/admin/admins');
  const admins = data.admins || [];
  const activeCount = admins.filter((a) => a.isActive).length;
  document.getElementById('kpiActiveAdmins').textContent = activeCount;

  container.innerHTML = admins
    .map((a) => {
      const statusBadge = a.isActive
        ? '<span class="px-2 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-[11px] font-bold">ACTIVE</span>'
        : '<span class="px-2 py-0.5 rounded-full bg-surface-container text-on-surface-variant text-[11px] font-bold">DEACTIVATED</span>';
      const deactivateBtn = a.isActive
        ? `<button type="button" data-action="deactivate-admin" data-id="${a.adminID}" data-email="${esc(a.email)}" class="px-3 py-1.5 rounded-full bg-error-container text-on-error-container text-xs font-semibold">Deactivate</button>`
        : '';

      return `
        <div class="p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/40 flex items-center justify-between gap-3">
          <div>
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-semibold text-sm text-primary">${esc(a.email)}</span>
              <span class="px-2 py-0.5 rounded-full bg-primary-container text-on-primary text-[10px] font-bold">${esc(a.permissionsLevel)}</span>
              ${statusBadge}
            </div>
            <p class="text-xs text-on-surface-variant mt-0.5">${esc(a.departmentOffice || 'University Administration')} • Staff: ${esc(a.adminStaffEmail)}</p>
          </div>
          ${deactivateBtn}
        </div>`;
    })
    .join('');
}

async function loadAuditLogs() {
  const actionType = document.getElementById('auditLogActionFilter').value || '';
  const tbody = document.getElementById('auditLogsTableBody');
  const qs = actionType ? `?limit=100&actionType=${encodeURIComponent(actionType)}` : '?limit=100';
  const data = await apiRequest(`/api/admin/audit-logs${qs}`);
  const logs = data.logs || [];

  document.getElementById('kpiAuditCount').textContent = logs.length;

  if (logs.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" class="py-4 text-sm text-on-surface-variant">No audit entries match this filter.</td></tr>';
    return;
  }

  tbody.innerHTML = logs
    .map(
      (log) => `
      <tr class="text-xs">
        <td class="py-2.5 pr-4 whitespace-nowrap text-on-surface-variant">${esc(log.timestamp)}</td>
        <td class="py-2.5 pr-4">${esc(log.actorEmail || 'System')}</td>
        <td class="py-2.5 pr-4"><span class="px-2 py-0.5 rounded-full bg-surface-container font-semibold text-primary">${esc(log.actionType)}</span></td>
        <td class="py-2.5 pr-4 font-mono">${esc(log.targetEntity)}</td>
        <td class="py-2.5 pr-4 text-on-surface-variant">${esc(log.details || '')}</td>
        <td class="py-2.5 font-mono text-on-surface-variant">${esc(log.ipAddress || '-')}</td>
      </tr>`
    )
    .join('');
}

async function refreshAllPanels() {
  await Promise.all([
    loadProposals(),
    loadActiveEvents(),
    loadCharters(),
    loadQaThreads(),
    loadAdmins(),
    loadAuditLogs(),
  ]);
}

function wireEvents() {
  document.getElementById('adminConsoleTabs').addEventListener('click', (e) => {
    const btn = e.target.closest('button[data-tab]');
    if (btn) switchTab(btn.dataset.tab);
  });

  document.getElementById('refreshConsoleBtn').addEventListener('click', () => refreshAllPanels());
  document.getElementById('proposalStatusFilter').addEventListener('change', loadProposals);
  document.getElementById('charterStatusFilter').addEventListener('change', loadCharters);
  document.getElementById('qaIncludeHidden').addEventListener('change', loadQaThreads);
  document.getElementById('auditLogActionFilter').addEventListener('change', loadAuditLogs);

  document.body.addEventListener('click', async (e) => {
    const btn = e.target.closest('button[data-action]');
    if (!btn) return;
    const { action, id, title, email } = btn.dataset;

    try {
      if (action === 'approve-proposal') {
        const res = await apiRequest(`/api/admin/proposals/${id}/approve`, { method: 'POST' });
        showToast('Proposal Approved', `Event committed. Notified ${res.notifiedCount ?? 0} club officer(s).`, 'check_circle');
        await refreshAllPanels();
      } else if (action === 'reject-proposal') {
        openFeedbackModal({
          title: 'Reject Event Proposal',
          subtitle: `Provide mandatory feedback for "${title}" to release the provisional venue hold.`,
          placeholder: 'Explain why this proposal is rejected...',
          submitLabel: 'Reject Proposal',
          onSubmit: async (adminFeedback) => {
            await apiRequest(`/api/admin/proposals/${id}/reject`, {
              method: 'POST',
              body: JSON.stringify({ adminFeedback }),
            });
            showToast('Proposal Rejected', 'Provisional venue hold released.', 'info');
            await refreshAllPanels();
          },
        });
      } else if (action === 'cancel-event') {
        openFeedbackModal({
          title: 'Emergency Event Cancellation',
          subtitle: `Cancelling "${title}" will notify all registered attendees and bookmarkers.`,
          placeholder: 'Reason for cancellation (sent in audit/notice)...',
          required: false,
          submitLabel: 'Confirm Cancel',
          onSubmit: async (reason) => {
            const res = await apiRequest(`/api/admin/events/${id}/cancel`, {
              method: 'POST',
              body: JSON.stringify({ reason }),
            });
            showToast('Event Cancelled', `Emergency alert sent to ${res.notifiedCount ?? 0} student(s).`, 'warning');
            await refreshAllPanels();
          },
        });
      } else if (action === 'approve-charter') {
        const res = await apiRequest(`/api/admin/charters/${id}/approve`, { method: 'POST' });
        showToast('Club Chartered', `${res.club?.name || 'Club'} provisioned (CLOSED) and founder promoted to President.`, 'verified');
        await refreshAllPanels();
      } else if (action === 'revision-charter' || action === 'reject-charter') {
        const isRev = action === 'revision-charter';
        openFeedbackModal({
          title: isRev ? 'Request Charter Revision' : 'Reject Club Charter',
          subtitle: `Provide mandatory notes for "${title}".`,
          placeholder: 'Enter reviewer notes...',
          submitLabel: isRev ? 'Send Revision Request' : 'Reject Charter',
          onSubmit: async (feedbackNotes) => {
            await apiRequest(`/api/admin/charters/${id}/${isRev ? 'revision' : 'reject'}`, {
              method: 'POST',
              body: JSON.stringify({ feedbackNotes }),
            });
            showToast(isRev ? 'Revision Requested' : 'Charter Rejected', 'Founder has been notified.', 'info');
            await refreshAllPanels();
          },
        });
      } else if (action === 'hide-qa') {
        openFeedbackModal({
          title: 'Hide Q&A Post',
          subtitle: 'Provide a mandatory moderation rationale for the immutable AuditLog.',
          placeholder: 'Moderation rationale...',
          submitLabel: 'Hide Post',
          onSubmit: async (rationale) => {
            await apiRequest(`/api/admin/qa/${id}/hide`, {
              method: 'POST',
              body: JSON.stringify({ rationale }),
            });
            showToast('Post Hidden', 'Moderation action logged to AuditLog.', 'shield');
            await refreshAllPanels();
          },
        });
      } else if (action === 'deactivate-admin') {
        const alertEl = document.getElementById('adminInvariantAlert');
        alertEl.classList.add('hidden');
        try {
          await apiRequest(`/api/admin/admins/${id}`, { method: 'DELETE' });
          showToast('Admin Deactivated', `${email} has been deactivated.`, 'person_off');
          await refreshAllPanels();
        } catch (err) {
          if (err.status === 409) {
            alertEl.textContent = err.message;
            alertEl.classList.remove('hidden');
          }
          showToast('Invariant Guard', err.message, 'error');
        }
      }
    } catch (err) {
      showToast('Action Failed', err.message, 'error');
    }
  });

  document.getElementById('officialEventForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const banner = document.getElementById('officialEventBanner');
    banner.classList.add('hidden');
    const formData = new FormData(e.target);
    const payload = {
      venue_id: Number(formData.get('venue_id')),
      title: formData.get('title'),
      description: formData.get('description'),
      category: formData.get('category'),
      majorFocus: formData.get('majorFocus') || null,
      eventDate: formData.get('eventDate'),
      startTime: formData.get('startTime'),
      endTime: formData.get('endTime'),
      capacity: Number(formData.get('capacity')),
    };

    try {
      const res = await apiRequest('/api/admin/events/official', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      e.target.reset();
      showToast('Official Event Published', `"${res.event.title}" is now live under University Administration.`, 'campaign');
      await refreshAllPanels();
    } catch (err) {
      banner.textContent = err.message;
      banner.classList.remove('hidden');
      showToast('Publish Failed', err.message, 'error');
    }
  });

  document.getElementById('createAdminForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const formData = new FormData(e.target);
    const payload = Object.fromEntries(formData.entries());
    try {
      const res = await apiRequest('/api/admin/admins', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      e.target.reset();
      showToast('Admin Provisioned', `${res.admin.email} (${res.admin.permissionsLevel}) created.`, 'admin_panel_settings');
      await refreshAllPanels();
    } catch (err) {
      showToast('Create Admin Failed', err.message, 'error');
    }
  });
}

document.addEventListener('DOMContentLoaded', async () => {
  try {
    const me = window.getAuthMeOnce
      ? await window.getAuthMeOnce()
      : await apiRequest('/api/auth/me');
    const user = me.user || me;
    if (!user || user.role !== 'ADMIN') {
      window.location.href = 'dashboard.html';
      return;
    }
  } catch (err) {
    window.location.href = err.status === 401 ? 'login.html' : 'dashboard.html';
    return;
  }

  wireFeedbackModal();
  wireEvents();
  await Promise.all([loadVenues(), refreshAllPanels()]);
});

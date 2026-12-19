/*[P5-26] View JS: Club Charter Application Portal ("Found a Club") (FR-18)*/

(function () {
  const STATUS_STYLES = {
    PENDING: 'bg-amber-100 text-amber-800',
    APPROVED: 'bg-emerald-100 text-emerald-800',
    REVISION_REQUESTED: 'bg-blue-100 text-blue-800',
    REJECTED: 'bg-red-100 text-red-800',
  };
  const STATUS_LABELS = {
    PENDING: 'Pending review',
    APPROVED: 'Approved',
    REVISION_REQUESTED: 'Revision requested',
    REJECTED: 'Rejected',
  };
  const ADVISOR_DOMAIN = '@zewailcity.edu.eg';

  let charters = [];
  let editingId = null;
  let editingOriginalName = '';
  let nameTimer = null;
  let nameSeq = 0;

  const $ = (id) => document.getElementById(id);

  function esc(value) {
    const div = document.createElement('div');
    div.textContent = value == null ? '' : String(value);
    return div.innerHTML;
  }

  function showAccessError(message) {
    const box = $('charterAccessError');
    box.textContent = message;
    box.classList.remove('hidden');
    $('charterContent').classList.add('hidden');
  }

  function setFormError(message) {
    const el = $('charterFormError');
    el.textContent = message || '';
    el.classList.toggle('hidden', !message);
  }

  function setBadge(state, text) {
    const badge = $('clubNameAvailabilityBadge');
    badge.className = 'self-start px-2 py-0.5 rounded-full text-xs font-bold';
    if (!state) {
      badge.classList.add('hidden');
      badge.textContent = '';
      return;
    }
    badge.classList.add(
      state === 'ok' ? 'bg-emerald-100' : state === 'taken' ? 'bg-red-100' : 'bg-gray-200',
      state === 'ok' ? 'text-emerald-800' : state === 'taken' ? 'text-red-800' : 'text-gray-700'
    );
    badge.textContent = text;
  }

  async function checkName() {
    const name = $('proposedClubName').value.trim();
    if (!name) return setBadge(null);
    if (editingId && name.toLowerCase() === editingOriginalName.toLowerCase()) {
      return setBadge('ok', 'Your current name');
    }
    const seq = ++nameSeq;
    setBadge('checking', 'Checking…');
    try {
      const data = await window.apiRequest('/api/charters/check-name?name=' + encodeURIComponent(name));
      if (seq !== nameSeq) return;
      setBadge(data.available ? 'ok' : 'taken', data.available ? 'Name available' : 'Name already taken');
    } catch (err) {
      if (seq === nameSeq) setBadge(null);
    }
  }

  function scheduleNameCheck() {
    clearTimeout(nameTimer);
    nameTimer = setTimeout(checkName, 400);
  }

  function formValues() {
    return {
      proposedClubName: $('proposedClubName').value.trim(),
      category: $('charterCategory').value,
      mission: $('charterMission').value.trim(),
      constitutionDocUrl: $('constitutionDocUrl').value.trim(),
      advisorName: $('advisorName').value.trim(),
      advisorEmail: $('advisorEmail').value.trim(),
    };
  }

  function validate(v) {
    if (!v.proposedClubName) return 'Club name is required.';
    if (!v.mission) return 'Mission statement is required.';
    let url;
    try { url = new URL(v.constitutionDocUrl); } catch (e) { url = null; }
    if (!url || (url.protocol !== 'http:' && url.protocol !== 'https:')) {
      return 'Constitution link must be a valid http(s) URL.';
    }
    if (!v.advisorName) return 'Faculty advisor name is required.';
    if (!/^[^\s@]+@zewailcity\.edu\.eg$/i.test(v.advisorEmail)) {
      return 'Advisor email must be a ' + ADVISOR_DOMAIN + ' address.';
    }
    return '';
  }

  function enterEditMode(charter) {
    editingId = charter.charterID;
    editingOriginalName = charter.proposedClubName;
    $('proposedClubName').value = charter.proposedClubName;
    $('charterCategory').value = charter.category;
    $('charterMission').value = charter.mission;
    $('constitutionDocUrl').value = charter.constitutionDocUrl;
    $('advisorName').value = charter.advisorName;
    $('advisorEmail').value = charter.advisorEmail;
    $('charterFormTitle').textContent = 'Edit & resubmit your charter';
    $('submitCharterLabel').textContent = 'Resubmit Charter';
    $('cancelEditBtn').classList.remove('hidden');
    setBadge(null);
    setFormError('');
    $('charterApplicationForm').scrollIntoView({ behavior: 'smooth' });
  }

  function leaveEditMode() {
    editingId = null;
    editingOriginalName = '';
    $('charterApplicationForm').reset();
    $('charterFormTitle').textContent = 'Charter application';
    $('submitCharterLabel').textContent = 'Submit Charter';
    $('cancelEditBtn').classList.add('hidden');
    setBadge(null);
    setFormError('');
  }

  function renderCharters() {
    const list = $('myChartersList');
    if (!charters.length) {
      list.innerHTML = '<p class="text-sm text-on-surface-variant">You have not submitted a charter yet.</p>';
      return;
    }
    list.innerHTML = charters
      .map((c) => {
        const badge = STATUS_STYLES[c.status] || 'bg-gray-200 text-gray-700';
        const label = STATUS_LABELS[c.status] || c.status;
        const feedback = c.feedbackNotes
          ? `<p class="text-xs mt-2 p-2 rounded-lg bg-surface-container-low"><strong>Admin feedback:</strong> ${esc(c.feedbackNotes)}</p>`
          : '';
        const edit =
          c.status === 'REVISION_REQUESTED'
            ? `<button type="button" class="edit-btn mt-2 text-xs font-semibold text-secondary hover:underline" data-id="${esc(c.charterID)}">Edit &amp; Resubmit</button>`
            : '';
        return (
          '<div class="p-3 rounded-xl border border-outline-variant/40">' +
          `<div class="flex items-start justify-between gap-2"><p class="font-semibold text-primary">${esc(c.proposedClubName)}</p>` +
          `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase whitespace-nowrap ${badge}">${esc(label)}</span></div>` +
          `<p class="text-xs text-on-surface-variant mt-1">${esc(c.category)} · advisor ${esc(c.advisorName)}</p>` +
          feedback +
          edit +
          '</div>'
        );
      })
      .join('');
  }

  async function loadCharters() {
    const data = await window.apiRequest('/api/charters/mine');
    charters = data.charters || [];
    renderCharters();
  }

  async function submitCharter(event) {
    event.preventDefault();
    const v = formValues();
    const problem = validate(v);
    if (problem) return setFormError(problem);
    setFormError('');

    const btn = $('submitCharterBtn');
    btn.disabled = true;
    try {
      if (editingId) {
        await window.apiRequest('/api/charters/' + editingId, { method: 'PUT', body: JSON.stringify(v) });
        window.showToast('Charter resubmitted', 'Your updated packet is back in the review queue.', 'check_circle');
      } else {
        await window.apiRequest('/api/charters', { method: 'POST', body: JSON.stringify(v) });
        window.showToast('Charter submitted', 'An administrator will review your application.', 'check_circle');
      }
      leaveEditMode();
      await loadCharters();
    } catch (err) {
      if (err.status === 409) {
        setBadge('taken', 'Name already taken');
        setFormError(err.message);
      } else {
        setFormError(err.message);
      }
    } finally {
      btn.disabled = false;
    }
  }

  async function init() {
    try {
      const me = window.getAuthMeOnce
        ? await window.getAuthMeOnce()
        : await window.apiRequest('/api/auth/me');
      const user = me.user || me;
      if (user.role !== 'STUDENT') {
        showAccessError('Only students can submit a club charter application.');
        return;
      }
    } catch (err) {
      if (err.status === 401) return; 
      showAccessError(err.message);
      return;
    }

    try {
      await loadCharters();
    } catch (err) {
      if (err.status === 401) return;
      $('myChartersList').innerHTML = `<p class="text-sm text-error">${esc(err.message)}</p>`;
    }

    $('proposedClubName').addEventListener('input', scheduleNameCheck);
    $('charterApplicationForm').addEventListener('submit', submitCharter);
    $('cancelEditBtn').addEventListener('click', leaveEditMode);
    $('myChartersList').addEventListener('click', (e) => {
      const btn = e.target.closest('.edit-btn');
      if (!btn) return;
      const charter = charters.find((c) => String(c.charterID) === btn.dataset.id);
      if (charter) enterEditMode(charter);
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
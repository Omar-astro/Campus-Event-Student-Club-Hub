/*[P5-24] View JS: Event Proposals & Real-Time Venue Conflict Checker (FR-16)*/

(function () {
  const params = new URLSearchParams(window.location.search);
  const clubId = parseInt(params.get('club_id'), 10);

  const STATUS_STYLES = {
    PENDING: 'bg-amber-100 text-amber-800',
    APPROVED: 'bg-emerald-100 text-emerald-800',
    REJECTED: 'bg-red-100 text-red-800',
    WITHDRAWN: 'bg-gray-200 text-gray-700',
  };

  let venues = [];
  let checkTimer = null;
  let checkSeq = 0;
  let clubProposals = [];
  let editingId = null;

  const $ = (id) => document.getElementById(id);

  function esc(value) {
    const div = document.createElement('div');
    div.textContent = value == null ? '' : String(value);
    return div.innerHTML;
  }

  function showAccessError(message) {
    const box = $('proposalAccessError');
    box.textContent = message;
    box.classList.remove('hidden');
    $('proposalContent').classList.add('hidden');
  }

  function setFormError(message) {
    const el = $('proposalFormError');
    el.textContent = message || '';
    el.classList.toggle('hidden', !message);
  }

  function formValues() {
    return {
      venue_id: parseInt($('proposalVenueSelect').value, 10) || null,
      title: $('proposalTitle').value.trim(),
      description: $('proposalDescription').value.trim(),
      category: $('proposalCategory').value,
      requestedDate: $('proposalDate').value,
      startTime: $('proposalStartTime').value,
      endTime: $('proposalEndTime').value,
      expectedAttendance: parseInt($('proposalExpectedAttendance').value, 10) || null,
      suggestionStrategy: $('slotStrategySelect').value,
    };
  }

  function selectedVenue() {
    const id = parseInt($('proposalVenueSelect').value, 10);
    return venues.find((v) => v.venueID === id) || null;
  }

  function updateCapacityHint() {
    const venue = selectedVenue();
    const hint = $('proposalCapacityHint');
    const input = $('proposalExpectedAttendance');
    if (!venue) {
      hint.textContent = 'Select a venue to see its seating capacity.';
      input.removeAttribute('max');
      return;
    }
    input.max = venue.seatingCapacity;
    hint.textContent = `${venue.buildingName} ${venue.roomNumber} seats up to ${venue.seatingCapacity} people.`;
  }

  function hasSlotInputs(v) {
    return v.venue_id && v.requestedDate && v.startTime && v.endTime && v.startTime < v.endTime;
  }

  function renderConflictPanel(result) {
    const panel = $('venueConflictPanel');
    panel.classList.remove('hidden', 'bg-emerald-50', 'text-emerald-900', 'bg-red-50', 'text-red-900');

    if (result.available) {
      panel.classList.add('bg-emerald-50', 'text-emerald-900');
      panel.innerHTML =
        '<div class="flex items-center gap-2 font-semibold"><span class="material-symbols-outlined">check_circle</span>Slot Available</div>' +
        '<p class="text-sm mt-1">No approved events or pending proposals overlap this time.</p>';
      return;
    }

    const conflicts = (result.conflicts || [])
      .map((c) =>
        `<li>${esc(c.type === 'EVENT' ? 'Event' : 'Pending proposal')}: <strong>${esc(c.title)}</strong> (${esc(c.startTime)}–${esc(c.endTime)})</li>`
      )
      .join('');
    const slots = (result.suggestedSlots || [])
      .map(
        (s) =>
          `<button type="button" class="slot-pill px-3 py-1.5 rounded-full bg-white text-primary text-sm font-semibold border border-red-200 hover:bg-red-100" data-date="${esc(s.date || '')}" data-start="${esc(s.startTime)}" data-end="${esc(s.endTime)}">${s.date ? esc(s.date) + ' · ' : ''}${esc(s.startTime)} – ${esc(s.endTime)}</button>`
      )
      .join('');

    panel.classList.add('bg-red-50', 'text-red-900');
    panel.innerHTML =
      '<div class="flex items-center gap-2 font-semibold"><span class="material-symbols-outlined">warning</span>Venue Collision Warning</div>' +
      `<ul class="list-disc ml-6 text-sm mt-1">${conflicts}</ul>` +
      (slots
        ? `<p class="text-sm font-semibold mt-3">Open slots on this day:</p><div class="flex flex-wrap gap-2 mt-2">${slots}</div>`
        : '<p class="text-sm mt-3">No open slots of this length remain on this day. Try another date or venue.</p>');
  }

  async function checkConflict(showErrors) {
    const v = formValues();
    if (!hasSlotInputs(v)) {
      if (showErrors) setFormError('Choose a venue, date, and a start time that is before the end time.');
      $('venueConflictPanel').classList.add('hidden');
      return null;
    }
    setFormError('');
    const seq = ++checkSeq;
    try {
      const result = await window.apiRequest('/api/proposals/check-conflict', {
        method: 'POST',
        body: JSON.stringify({
          venue_id: v.venue_id,
          requestedDate: v.requestedDate,
          startTime: v.startTime,
          endTime: v.endTime,
          expectedAttendance: v.expectedAttendance,
          suggestionStrategy: v.suggestionStrategy,
          excludeProposalId: editingId,
        }),
      });
      if (seq !== checkSeq) return null; 
      renderConflictPanel(result);
      return result;
    } catch (err) {
      if (seq === checkSeq) setFormError(err.message);
      return null;
    }
  }

  function scheduleLiveCheck() {
    clearTimeout(checkTimer);
    checkTimer = setTimeout(() => checkConflict(false), 400);
  }

  function renderProposals(proposals) {
    const list = $('clubProposalsList');
    if (!proposals.length) {
      list.innerHTML = '<p class="text-sm text-on-surface-variant">No proposals yet. Submit your first one using the form.</p>';
      return;
    }
    list.innerHTML = proposals
      .map((p) => {
        const badge = STATUS_STYLES[p.status] || 'bg-gray-200 text-gray-700';
        const feedback = p.adminFeedback
          ? `<p class="text-xs mt-2 p-2 rounded-lg bg-surface-container-low"><strong>Admin note:</strong> ${esc(p.adminFeedback)}</p>`
          : '';
        const withdraw =
          p.status === 'PENDING'
            ? `<button type="button" class="withdraw-btn mt-2 text-xs font-semibold text-error hover:underline" data-id="${esc(p.proposalID)}">Withdraw</button>`
            : '';
        const edit =
          p.status === 'APPROVED'
            ? ''
            : `<button type="button" class="edit-btn mt-2 mr-3 text-xs font-semibold text-secondary hover:underline" data-id="${esc(p.proposalID)}">${p.status === 'PENDING' ? 'Edit' : 'Edit &amp; Resubmit'}</button>`;
        return (
          '<div class="p-3 rounded-xl border border-outline-variant/40">' +
          `<div class="flex items-start justify-between gap-2"><p class="font-semibold text-primary">${esc(p.title)}</p>` +
          `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${badge}">${esc(p.status)}</span></div>` +
          `<p class="text-xs text-on-surface-variant mt-1">${esc(p.requestedDate)} · ${esc(p.startTime)}–${esc(p.endTime)} · ${esc(p.buildingName)} ${esc(p.roomNumber)}</p>` +
          feedback +
          edit +
          withdraw +
          '</div>'
        );
      })
      .join('');
  }

  async function loadProposals() {
    const data = await window.apiRequest(`/api/clubs/${clubId}/proposals`);
    clubProposals = data.proposals || [];
    renderProposals(clubProposals);
  }

  function setEditing(proposal) {
    editingId = proposal ? proposal.proposalID : null;
    $('proposalFormTitle').textContent = proposal ? `Editing: ${proposal.title}` : 'Submit New Event Proposal';
    $('submitProposalLabel').textContent = proposal ? 'Save & Resubmit' : 'Submit Proposal (Provisional Hold)';
    $('cancelEditBtn').classList.toggle('hidden', !proposal);
    $('eventProposalForm').reset();
    $('venueConflictPanel').classList.add('hidden');
    setFormError('');
    if (proposal) {
      const category = $('proposalCategory');
      if (proposal.category && ![...category.options].some((o) => o.value === proposal.category)) {
        category.add(new Option(proposal.category, proposal.category));
      }
      $('proposalVenueSelect').value = proposal.venue_id;
      $('proposalTitle').value = proposal.title;
      $('proposalDescription').value = proposal.description || '';
      category.value = proposal.category || '';
      $('proposalDate').value = proposal.requestedDate;
      $('proposalStartTime').value = proposal.startTime;
      $('proposalEndTime').value = proposal.endTime;
      $('proposalExpectedAttendance').value = proposal.expectedAttendance;
      $('eventProposalForm').scrollIntoView({ behavior: 'smooth', block: 'start' });
      scheduleLiveCheck();
    }
    updateCapacityHint();
  }

  async function withdrawProposal(proposalId) {
    if (!window.confirm('Withdraw this proposal and release the venue hold?')) return;
    try {
      await window.apiRequest(`/api/clubs/${clubId}/proposals/${proposalId}`, { method: 'DELETE' });
      window.showToast('Proposal withdrawn', 'The venue hold has been released.', 'check_circle');
      if (editingId === Number(proposalId)) setEditing(null);
      await loadProposals();
      scheduleLiveCheck();
    } catch (err) {
      window.showToast('Could not withdraw', err.message, 'error');
      await loadProposals().catch(() => {});
    }
  }

  async function submitProposal(event) {
    event.preventDefault();
    const v = formValues();
    if (!v.title) return setFormError('Title is required.');
    if (!v.venue_id) return setFormError('Please select a venue.');
    if (!v.requestedDate) return setFormError('Please choose a date.');
    if (!v.startTime || !v.endTime || v.startTime >= v.endTime) {
      return setFormError('Start time must be before end time.');
    }
    if (!v.expectedAttendance || v.expectedAttendance < 1) {
      return setFormError('Expected attendance must be a positive number.');
    }
    const venue = selectedVenue();
    if (venue && v.expectedAttendance > venue.seatingCapacity) {
      return setFormError(`This venue seats only ${venue.seatingCapacity} people.`);
    }
    setFormError('');

    const btn = $('submitProposalBtn');
    btn.disabled = true;
    try {
      const base = `/api/clubs/${clubId}/proposals`;
      await window.apiRequest(editingId ? `${base}/${editingId}` : base, {
        method: editingId ? 'PUT' : 'POST',
        body: JSON.stringify(v),
      });
      window.showToast('Proposal submitted', 'Your venue slot is provisionally held.', 'check_circle');
      setEditing(null);
      await loadProposals();
    } catch (err) {
      if (err.status === 409 && err.data && err.data.conflicts) {
        renderConflictPanel({
          available: false,
          conflicts: err.data.conflicts,
          suggestedSlots: err.data.suggestedSlots,
        });
        window.showToast('Venue unavailable', 'Pick one of the suggested open slots.', 'warning');
      } else {
        setFormError(err.message);
      }
    } finally {
      btn.disabled = false;
    }
  }

  async function init() {
    if (!clubId) {
      showAccessError('No club selected. Open this page from your club portal.');
      return;
    }
    $('proposalBackLink').href = `club-portal.html?id=${clubId}`;

    try {
      const club = await window.apiRequest(`/api/clubs/${clubId}`);
      $('proposalClubName').textContent = (club.club && club.club.name) || `Club #${clubId}`;
    } catch (err) {
      showAccessError(err.message);
      return;
    }

    try {
      await loadProposals(); 
    } catch (err) {
      showAccessError(
        err.status === 403
          ? 'Only officers of this club can submit event proposals.'
          : err.message
      );
      return;
    }

    try {
      const data = await window.apiRequest('/api/venues');
      venues = data.venues || [];
      $('proposalVenueSelect').innerHTML =
        '<option value="">Select a venue…</option>' +
        venues
          .map((v) => `<option value="${esc(v.venueID)}">${esc(v.buildingName)} ${esc(v.roomNumber)} (capacity ${esc(v.seatingCapacity)})</option>`)
          .join('');
    } catch (err) {
      $('proposalVenueSelect').innerHTML = '<option value="">Venues unavailable</option>';
      setFormError(err.message);
    }

    const today = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    $('proposalDate').min = `${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}`;

    ['proposalVenueSelect', 'proposalDate', 'proposalStartTime', 'proposalEndTime', 'proposalExpectedAttendance', 'slotStrategySelect']
      .forEach((id) => $(id).addEventListener('change', scheduleLiveCheck));
    $('proposalVenueSelect').addEventListener('change', updateCapacityHint);
    $('checkConflictBtn').addEventListener('click', () => checkConflict(true));
    $('eventProposalForm').addEventListener('submit', submitProposal);
    $('cancelEditBtn').addEventListener('click', () => setEditing(null));

    $('venueConflictPanel').addEventListener('click', (e) => {
      const pill = e.target.closest('.slot-pill');
      if (!pill) return;
      if (pill.dataset.date) $('proposalDate').value = pill.dataset.date;
      $('proposalStartTime').value = pill.dataset.start;
      $('proposalEndTime').value = pill.dataset.end;
      checkConflict(false);
    });
    $('clubProposalsList').addEventListener('click', (e) => {
      const btn = e.target.closest('.withdraw-btn');
      if (btn) withdrawProposal(btn.dataset.id);
      const editBtn = e.target.closest('.edit-btn');
      if (editBtn) setEditing(clubProposals.find((p) => p.proposalID === Number(editBtn.dataset.id)));
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
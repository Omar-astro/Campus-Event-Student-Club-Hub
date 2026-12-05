// ============================================================================
// Zewail Pulse — Clubs Directory, Showcase & Member Portal Script (FR-09..FR-12)
// Target Pages: src/views/clubs.html, src/views/club-showcase.html & src/views/club-portal.html
// ============================================================================

// [PH-69] Club Directory Filtering, Join Drawer, Officer Review Queue & Handover Logic

(function () {
  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function getClubIdFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const raw = params.get('id');
    const parsed = raw ? parseInt(raw, 10) : NaN;
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  }

  function statusBadgeClass(status) {
    if (status === 'OPEN') return 'bg-secondary-container text-on-secondary-container';
    if (status === 'BY_APPLICATION') return 'bg-primary-fixed text-on-primary-fixed';
    return 'bg-surface-container-high text-on-surface-variant';
  }

  function statusLabel(status) {
    if (status === 'OPEN') return 'Open Recruitment';
    if (status === 'BY_APPLICATION') return 'By Application';
    if (status === 'CLOSED') return 'Recruitment Closed';
    return status || 'Unknown';
  }

  // --------------------------------------------------------------------------
  // 1. clubs.html — Club Directory & Category Filtering (FR-09)
  // --------------------------------------------------------------------------
  function initDirectoryPage() {
    const grid = document.getElementById('clubsGrid');
    const searchInput = document.getElementById('clubSearchInput');
    const pillsContainer = document.getElementById('filterPillsContainer');
    if (!grid) return;

    let activeCategory = '';
    let searchTimer = null;

    async function loadClubs() {
      const params = new URLSearchParams();
      if (activeCategory) params.set('category', activeCategory);
      const q = (searchInput ? searchInput.value : '').trim();
      if (q) params.set('q', q);

      const queryStr = params.toString() ? `?${params.toString()}` : '';
      try {
        const data = await apiRequest(`/api/clubs${queryStr}`);
        const clubs = data.clubs || [];
        renderMetrics(clubs);
        renderClubCards(clubs);
      } catch (err) {
        grid.innerHTML = `<div class="col-span-full bg-surface-container-lowest rounded-xl p-space-xl text-center text-on-surface-variant">${escapeHtml(err.message)}</div>`;
      }
    }

    function renderMetrics(clubs) {
      const sanctionedEl = document.getElementById('sanctionedCount');
      const activeEl = document.getElementById('activeClubCount');
      const pendingEl = document.getElementById('pendingAppCount');
      if (sanctionedEl) sanctionedEl.textContent = String(clubs.length);
      if (activeEl) {
        activeEl.textContent = String(
          clubs.filter((c) => c.myMembershipStatus === 'ACTIVE').length
        );
      }
      if (pendingEl) {
        pendingEl.textContent = String(
          clubs.filter((c) => c.myMembershipStatus === 'PENDING').length
        );
      }
    }

    function renderClubCards(clubs) {
      if (!clubs.length) {
        grid.innerHTML = `
          <div class="col-span-full bg-surface-container-lowest rounded-2xl p-space-xl text-center shadow-sm">
            <span class="material-symbols-outlined text-outline text-[40px]">groups</span>
            <h3 class="font-headline-md font-bold text-primary mt-2">No clubs match this filter</h3>
            <p class="font-body-sm text-on-surface-variant mt-1">Try another category or clear your search query.</p>
          </div>`;
        return;
      }

      grid.innerHTML = clubs
        .map((club) => {
          const isMember = club.myMembershipStatus === 'ACTIVE';
          const targetHref = isMember
            ? `club-portal.html?id=${club.clubID}`
            : `club-showcase.html?id=${club.clubID}`;
          const ctaLabel = isMember
            ? club.myOfficerRole
              ? `Open Portal (${escapeHtml(club.myOfficerRole)})`
              : 'Open Member Portal'
            : club.myMembershipStatus === 'PENDING'
              ? 'Application Pending'
              : 'View Showcase';

          return `
            <article class="bg-surface-container-lowest rounded-2xl p-space-lg shadow-sm flex flex-col justify-between gap-space-md border border-surface-container">
              <div>
                <div class="flex items-center justify-between gap-2 mb-space-sm">
                  <span class="px-3 py-1 rounded-full bg-surface-container-low text-primary font-label-sm font-semibold">${escapeHtml(club.category)}</span>
                  <span class="px-3 py-1 rounded-full font-label-sm font-semibold ${statusBadgeClass(club.recruitmentStatus)}">${escapeHtml(statusLabel(club.recruitmentStatus))}</span>
                </div>
                <h2 class="font-headline-md font-bold text-primary">${escapeHtml(club.name)}</h2>
                <p class="font-body-sm text-on-surface-variant mt-2 line-clamp-3">${escapeHtml(club.mission || 'Student-led organization at Zewail City.')}</p>
              </div>
              <div class="pt-space-sm border-t border-surface-container flex flex-col gap-2">
                <div class="flex items-center justify-between font-caption text-on-surface-variant">
                  <span>President: <strong class="text-on-surface">${escapeHtml(club.presidentName || 'TBD')}</strong></span>
                  <span>${escapeHtml(club.activeMemberCount ?? 0)} active</span>
                </div>
                <div class="font-caption text-on-surface-variant">Advisor: ${escapeHtml(club.facultyAdvisor || 'University Faculty')}</div>
                <a href="${targetHref}" class="mt-2 w-full text-center py-2.5 px-4 rounded-full ${isMember ? 'bg-primary text-on-primary' : 'bg-secondary text-on-secondary'} font-label-md font-semibold transition-opacity hover:opacity-90">${ctaLabel}</a>
              </div>
            </article>`;
        })
        .join('');
    }

    if (pillsContainer) {
      pillsContainer.addEventListener('click', (event) => {
        const btn = event.target.closest('.filter-pill');
        if (!btn) return;
        activeCategory = btn.dataset.category || '';
        pillsContainer.querySelectorAll('.filter-pill').forEach((pill) => {
          const selected = pill === btn;
          pill.classList.toggle('bg-primary', selected);
          pill.classList.toggle('text-on-primary', selected);
          pill.classList.toggle('font-semibold', selected);
          pill.classList.toggle('bg-surface-container-low', !selected);
          pill.classList.toggle('text-on-surface-variant', !selected);
          pill.classList.toggle('font-medium', !selected);
        });
        loadClubs();
      });
    }

    if (searchInput) {
      searchInput.addEventListener('input', () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(loadClubs, 250);
      });
    }

    loadClubs();
  }

  // --------------------------------------------------------------------------
  // 2. club-showcase.html — Public Showcase & Join Application Drawer (FR-09, FR-10)
  // --------------------------------------------------------------------------
  function initShowcasePage() {
    const clubNameEl = document.getElementById('showcaseClubName');
    if (!clubNameEl) return;

    const clubId = getClubIdFromUrl();
    if (!clubId) {
      showToast('Missing Club', 'No club ID was specified in the URL.', 'error');
      return;
    }

    const openBtn = document.getElementById('openJoinDrawerBtn');
    const closeBtn = document.getElementById('closeJoinDrawerBtn');
    const backdrop = document.getElementById('joinDrawerBackdrop');
    const form = document.getElementById('membershipForm');

    function openDrawer() {
      if (backdrop) backdrop.classList.remove('hidden');
    }
    function closeDrawer() {
      if (backdrop) backdrop.classList.add('hidden');
    }

    if (openBtn) openBtn.addEventListener('click', openDrawer);
    if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
    if (backdrop) {
      backdrop.addEventListener('click', (e) => {
        if (e.target === backdrop) closeDrawer();
      });
    }

    async function loadShowcase() {
      try {
        const data = await apiRequest(`/api/clubs/${clubId}`);
        const club = data.club;
        if (!club) return;

        clubNameEl.textContent = club.name || '';
        const badgeEl = document.getElementById('showcaseRecruitmentBadge');
        if (badgeEl) badgeEl.textContent = statusLabel(club.recruitmentStatus);

        const catEl = document.getElementById('showcaseCategory');
        if (catEl) catEl.textContent = club.category || '';

        const countEl = document.getElementById('showcaseMemberCount');
        if (countEl) countEl.textContent = `${club.activeMemberCount ?? 0} active members`;

        const missionEl = document.getElementById('showcaseMission');
        if (missionEl) missionEl.textContent = club.mission || 'No mission statement published yet.';

        const visionEl = document.getElementById('showcaseVision');
        if (visionEl) visionEl.textContent = club.vision || '';

        const scheduleEl = document.getElementById('showcaseSchedule');
        if (scheduleEl) scheduleEl.textContent = `Schedule: ${club.meetingSchedule || 'TBD'}`;

        const advisorEl = document.getElementById('showcaseAdvisor');
        if (advisorEl) advisorEl.textContent = `Faculty Advisor: ${club.facultyAdvisor || 'TBD'}`;

        const contactEl = document.getElementById('showcaseContact');
        if (contactEl) contactEl.textContent = `Contact: ${club.contactEmail || 'N/A'}`;

        const officersEl = document.getElementById('showcaseOfficersList');
        if (officersEl) {
          const officers = club.officers || [];
          officersEl.innerHTML = officers.length
            ? officers
                .map(
                  (o) => `
                  <div class="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                    <div>
                      <div class="font-label-md font-semibold text-on-surface">${escapeHtml(o.fullName)}</div>
                      <div class="font-caption text-on-surface-variant">${escapeHtml(o.major || '')}</div>
                    </div>
                    <span class="px-2.5 py-0.5 rounded-full bg-secondary-container text-on-secondary-container font-label-sm font-semibold">${escapeHtml(o.officerRoleTitle)}</span>
                  </div>`
                )
                .join('')
            : '<p class="font-body-sm text-on-surface-variant">No officers listed yet.</p>';
        }

        if (openBtn) {
          const my = club.myMembership;
          if (my && my.status === 'ACTIVE') {
            openBtn.textContent = 'Open Member Portal';
            openBtn.disabled = false;
            openBtn.onclick = () => {
              window.location.href = `club-portal.html?id=${clubId}`;
            };
          } else if (my && my.status === 'PENDING') {
            openBtn.textContent = 'Application Pending';
            openBtn.disabled = true;
          } else if (club.recruitmentStatus === 'CLOSED') {
            openBtn.textContent = 'Recruitment Closed';
            openBtn.disabled = true;
          } else {
            openBtn.textContent = club.recruitmentStatus === 'OPEN' ? 'Join Club Now' : 'Apply for Membership';
            openBtn.disabled = false;
          }
        }
      } catch (err) {
        showToast('Error', err.message, 'error');
      }
    }

    if (form) {
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const committeePreference = (document.getElementById('committeeSelect')?.value || '').trim();
        const statement = (document.getElementById('motivationStatement')?.value || '').trim();
        const submitBtn = document.getElementById('submitAppBtn');
        if (submitBtn) submitBtn.disabled = true;

        try {
          const result = await apiRequest(`/api/clubs/${clubId}/apply`, {
            method: 'POST',
            body: JSON.stringify({ committeePreference, statement }),
          });
          showToast('Application Submitted', result.message || 'Submitted!', 'check_circle');
          closeDrawer();
          form.reset();
          await loadShowcase();
        } catch (err) {
          showToast('Application Error', err.message, 'error');
        } finally {
          if (submitBtn) submitBtn.disabled = false;
        }
      });
    }

    loadShowcase();
  }

  // --------------------------------------------------------------------------
  // 3. club-portal.html — Member Portal, Officer Queue & Handover (FR-11, FR-12)
  // --------------------------------------------------------------------------
  function initPortalPage() {
    const titleEl = document.getElementById('portalClubTitle');
    if (!titleEl) return;

    const clubId = getClubIdFromUrl();
    if (!clubId) {
      showToast('Missing Club', 'No club ID was specified in the URL.', 'error');
      return;
    }

    const roleBadgeEl = document.getElementById('portalMemberRoleBadge');
    const countEl = document.getElementById('portalActiveMembersCount');
    const officerQueueSection = document.getElementById('officerQueueSection');
    const pendingListEl = document.getElementById('pendingApplicationsList');
    const rosterListEl = document.getElementById('portalRosterList');

    const openLeaveBtn = document.getElementById('openLeaveModalBtn');
    const leaveModal = document.getElementById('leaveClubModal');
    const closeLeaveCross = document.getElementById('closeModalCross');
    const cancelLeaveBtn = document.getElementById('cancelModalBtn');
    const confirmLeaveBtn = document.getElementById('confirmLeaveBtn');
    const leavePromptEl = document.getElementById('leaveClubPrompt');

    const openHandoverBtn = document.getElementById('openHandoverModalBtn');
    const handoverModal = document.getElementById('handoverModal');
    const closeHandoverBtn = document.getElementById('closeHandoverModalBtn');
    const handoverForm = document.getElementById('handoverForm');
    const successorSelect = document.getElementById('successorMemberSelect');

    let currentClub = null;

    function toggleModal(modalEl, open) {
      if (!modalEl) return;
      modalEl.classList.toggle('hidden', !open);
      modalEl.classList.toggle('flex', open);
    }

    if (openLeaveBtn) {
      openLeaveBtn.addEventListener('click', () => {
        if (leavePromptEl && currentClub) {
          leavePromptEl.textContent = `Are you sure you want to leave ${currentClub.name}?`;
        }
        toggleModal(leaveModal, true);
      });
    }
    if (closeLeaveCross) closeLeaveCross.addEventListener('click', () => toggleModal(leaveModal, false));
    if (cancelLeaveBtn) cancelLeaveBtn.addEventListener('click', () => toggleModal(leaveModal, false));

    if (confirmLeaveBtn) {
      confirmLeaveBtn.addEventListener('click', async () => {
        confirmLeaveBtn.disabled = true;
        try {
          const res = await apiRequest(`/api/clubs/${clubId}/leave`, { method: 'POST' });
          showToast('Left Club', res.message || 'You have left the club.', 'info');
          toggleModal(leaveModal, false);
          setTimeout(() => {
            window.location.href = 'clubs.html';
          }, 900);
        } catch (err) {
          showToast('Cannot Leave Club', err.message, 'error');
        } finally {
          confirmLeaveBtn.disabled = false;
        }
      });
    }

    if (openHandoverBtn) {
      openHandoverBtn.addEventListener('click', () => toggleModal(handoverModal, true));
    }
    if (closeHandoverBtn) {
      closeHandoverBtn.addEventListener('click', () => toggleModal(handoverModal, false));
    }

    if (handoverForm) {
      handoverForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const successorStudentID = successorSelect ? successorSelect.value : '';
        const myRole = currentClub?.myMembership?.officerRoleTitle || '';
        if (!successorStudentID || !myRole) return;

        try {
          const res = await apiRequest(`/api/clubs/${clubId}/handover`, {
            method: 'POST',
            body: JSON.stringify({ successorStudentID, roleTitle: myRole }),
          });
          showToast('Leadership Transferred', res.message || 'Handover completed.', 'check_circle');
          toggleModal(handoverModal, false);
          await loadPortal();
        } catch (err) {
          showToast('Handover Failed', err.message, 'error');
        }
      });
    }

    async function loadPendingApplications() {
      if (!pendingListEl) return;
      try {
        const data = await apiRequest(`/api/clubs/${clubId}/applications`);
        const apps = data.applications || [];
        if (!apps.length) {
          pendingListEl.innerHTML = '<p class="font-body-sm text-on-surface-variant">No pending membership applications.</p>';
          return;
        }
        pendingListEl.innerHTML = apps
          .map(
            (app) => `
            <div class="p-space-md rounded-xl bg-surface-container-low flex flex-col gap-2" data-membership-id="${app.membershipID}">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <h4 class="font-title-sm font-bold text-on-surface">${escapeHtml(app.fullName)}</h4>
                  <p class="font-caption text-on-surface-variant">${escapeHtml(app.major || '')} · Cohort ${escapeHtml(app.cohortYear || '')} · ${escapeHtml(app.committeePreference || 'General')}</p>
                </div>
                <span class="px-2.5 py-0.5 rounded-full bg-primary-fixed text-on-primary-fixed font-label-sm font-semibold">PENDING</span>
              </div>
              <p class="font-body-sm text-on-surface">${escapeHtml(app.statement || '')}</p>
              <div class="flex items-center justify-end gap-2 mt-1">
                <button class="review-decision-btn px-4 py-1.5 rounded-full bg-error-container text-on-error-container font-label-sm font-semibold" data-decision="REJECT" data-id="${app.membershipID}" type="button">Reject</button>
                <button class="review-decision-btn px-4 py-1.5 rounded-full bg-secondary text-on-secondary font-label-sm font-semibold" data-decision="APPROVE" data-id="${app.membershipID}" type="button">Approve</button>
              </div>
            </div>`
          )
          .join('');
      } catch (err) {
        pendingListEl.innerHTML = `<p class="font-body-sm text-error">${escapeHtml(err.message)}</p>`;
      }
    }

    if (pendingListEl) {
      pendingListEl.addEventListener('click', async (event) => {
        const btn = event.target.closest('.review-decision-btn');
        if (!btn) return;
        const membershipId = btn.dataset.id;
        const decision = btn.dataset.decision;
        const reviewNote = window.prompt(`Optional review note for ${decision.toLowerCase()}:`, '') || '';

        btn.disabled = true;
        try {
          const res = await apiRequest(`/api/memberships/${membershipId}/decision`, {
            method: 'PATCH',
            body: JSON.stringify({ decision, reviewNote }),
          });
          showToast('Application Updated', res.message || `Application ${decision.toLowerCase()}d.`, 'check_circle');
          await loadPortal();
        } catch (err) {
          showToast('Review Conflict', err.message, 'error');
          await loadPendingApplications();
        } finally {
          btn.disabled = false;
        }
      });
    }

    if (rosterListEl) {
      rosterListEl.addEventListener('click', async (event) => {
        const btn = event.target.closest('.offboard-member-btn');
        if (!btn) return;
        const targetStudentId = btn.dataset.studentId;
        if (!targetStudentId) return;

        btn.disabled = true;
        try {
          const res = await apiRequest(`/api/clubs/${clubId}/offboard/${encodeURIComponent(targetStudentId)}`, {
            method: 'POST',
          });
          showToast('Member Offboarded', res.message || 'Member removed from active roster.', 'info');
          await loadPortal();
        } catch (err) {
          showToast('Offboard Failed', err.message, 'error');
        } finally {
          btn.disabled = false;
        }
      });
    }

    async function loadPortal() {
      try {
        const data = await apiRequest(`/api/clubs/${clubId}`);
        const club = data.club;
        if (!club) return;
        currentClub = club;

        const my = club.myMembership;
        if (!my || my.status !== 'ACTIVE') {
          window.location.href = `club-showcase.html?id=${clubId}`;
          return;
        }

        titleEl.textContent = club.name || '';
        if (countEl) countEl.textContent = `${club.activeMemberCount ?? 0} active members`;
        if (roleBadgeEl) {
          roleBadgeEl.textContent = my.officerRoleTitle ? `Officer · ${my.officerRoleTitle}` : 'Active Member';
        }

        const isOfficer = Boolean(my.officerRoleTitle);
        const isPresident = (my.officerRoleTitle || '').trim().toLowerCase() === 'president';

        if (openHandoverBtn) {
          openHandoverBtn.classList.toggle('hidden', !isOfficer);
        }

        if (officerQueueSection) {
          officerQueueSection.classList.toggle('hidden', !isOfficer);
          officerQueueSection.classList.toggle('flex', isOfficer);
          if (isOfficer) {
            await loadPendingApplications();
          }
        }

        const members = club.activeMembers || club.officers || [];
        if (rosterListEl) {
          rosterListEl.innerHTML = members.length
            ? members
                .map((m) => {
                  const canOffboard = isPresident && m.student_id !== my.student_id;
                  return `
                    <div class="p-space-sm rounded-xl bg-surface-container-low flex items-center justify-between gap-2">
                      <div>
                        <div class="font-label-md font-semibold text-on-surface">${escapeHtml(m.fullName)}</div>
                        <div class="font-caption text-on-surface-variant">${escapeHtml(m.officerRoleTitle || m.committeeAssigned || 'Member')} · ${escapeHtml(m.major || '')}</div>
                      </div>
                      ${
                        canOffboard
                          ? `<button class="offboard-member-btn px-3 py-1 rounded-full bg-error-container text-on-error-container font-label-sm font-semibold" data-student-id="${escapeHtml(m.student_id)}" type="button">Offboard</button>`
                          : ''
                      }
                    </div>`;
                })
                .join('')
            : '<p class="font-body-sm text-on-surface-variant">No active members found.</p>';
        }

        if (successorSelect) {
          const candidates = members.filter((m) => m.student_id !== my.student_id);
          successorSelect.innerHTML = candidates.length
            ? candidates
                .map(
                  (m) =>
                    `<option value="${escapeHtml(m.student_id)}">${escapeHtml(m.fullName)} (${escapeHtml(m.student_id)})</option>`
                )
                .join('')
            : '<option value="">No eligible successors available</option>';
        }
      } catch (err) {
        showToast('Portal Error', err.message, 'error');
      }
    }

    loadPortal();
  }

  document.addEventListener('DOMContentLoaded', () => {
    initDirectoryPage();
    initShowcasePage();
    initPortalPage();
  });
})();

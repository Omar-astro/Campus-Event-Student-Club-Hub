const API_BASE = "/api/events";
const state = {
    events: [],
    currentEvent: null,
    view: "grid",
    filters: {
        q: "",
        category: "",
        major: "",
        date_from: "",
        date_to: "",
        only_open: false
    },
    currentMonth: new Date()
};

let eventsToastTimer = null;

async function eventsApiRequest(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        },
        ...options
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        const error = new Error(data.message || data.error || "Request failed");
        error.status = response.status;
        error.data = data;
        throw error;
    }

    return data;
}

function getPayload(data, key) {
    if (!data || typeof data !== "object") return data;
    return data[key] ?? data.data ?? data;
}

function showMessage(message, title = "Zewail Pulse", isError = false) {
    if (typeof window.showToast === "function") {
        window.showToast(title, message, isError ? "error" : "info");
        return;
    }

    const toast = document.getElementById("toastNotification");
    const toastTitle = document.getElementById("toastTitle");
    const toastMessage = document.getElementById("toastMessage");
    const toastIcon = document.getElementById("toastIcon");

    if (!toast || !toastMessage) {
        console.info(title, message);
        return;
    }

    if (toastTitle) toastTitle.textContent = title;
    toastMessage.textContent = message;
    if (toastIcon) toastIcon.textContent = isError ? "error" : "info";

    toast.classList.remove("translate-y-32", "opacity-0", "pointer-events-none");
    clearTimeout(eventsToastTimer);
    eventsToastTimer = setTimeout(() => {
        toast.classList.add("translate-y-32", "opacity-0", "pointer-events-none");
    }, 3500);
}

function createElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
}

function toISODate(dateObj) {
    const year = dateObj.getFullYear();
    const month = String(dateObj.getMonth() + 1).padStart(2, "0");
    const day = String(dateObj.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
}

function parseLocalDate(dateStr) {
    if (!dateStr) return null;
    const parts = String(dateStr).split("T")[0].split("-").map(Number);
    if (parts.length !== 3 || parts.some(Number.isNaN)) {
        return new Date(dateStr);
    }
    return new Date(parts[0], parts[1] - 1, parts[2]);
}

function formatDate(dateStr) {
    const parsed = parseLocalDate(dateStr);
    if (!parsed || Number.isNaN(parsed.getTime())) return dateStr || "";
    return parsed.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric"
    });
}

function formatTime(timeStr) {
    if (!timeStr) return "";
    const raw = String(timeStr).trim();
    const match = raw.match(/^(\d{2}:\d{2})(?::\d{2})?$/);
    return match ? match[1] : raw;
}

const DEFAULT_MAJORS = [
    "Computer Science & AI",
    "Communications & Information Engineering",
    "Nanotechnology",
    "Aerospace Engineering",
    "Renewable Energy Engineering",
    "Environmental Engineering",
    "Biomedical Sciences",
    "Materials Science",
    "Physics of Earth & Universe"
];

function populateMajorFilter(events) {
    const majorSelect = document.getElementById("majorFilterSelect");
    if (!majorSelect || majorSelect.dataset.populated === "true") return;

    const existing = new Set(DEFAULT_MAJORS);
    (events || []).forEach(ev => {
        const mf = (ev.majorFocus || "").trim();
        if (mf && mf.toLowerCase() !== "all majors") {
            existing.add(mf);
        }
    });

    const selected = majorSelect.value;
    majorSelect.replaceChildren();
    const allOpt = document.createElement("option");
    allOpt.value = "";
    allOpt.textContent = "All Academic Majors";
    majorSelect.appendChild(allOpt);

    Array.from(existing)
        .sort((a, b) => a.localeCompare(b))
        .forEach(major => {
            const opt = document.createElement("option");
            opt.value = major;
            opt.textContent = major;
            majorSelect.appendChild(opt);
        });

    majorSelect.value = selected;
    majorSelect.dataset.populated = "true";
}

function getEventId(event) {
    return event.eventID ?? event.id;
}

function getAvailableSeats(event) {
    return Number(event.availableSeats ?? event.remainingSeats ?? 0);
}

function getCapacity(event) {
    return Number(event.capacity ?? 0);
}

function getRegisteredCount(event) {
    return Number(
        event.registeredCount ??
        Math.max(0, getCapacity(event) - getAvailableSeats(event))
    );
}

function isEventFull(event) {
    return getAvailableSeats(event) <= 0;
}

function getHostName(event) {
    return event.club_id == null
        ? "University Administration"
        : event.hostName || event.clubName || "University Club";
}

function getEventURL(event) {
    return `event-details.html?id=${encodeURIComponent(getEventId(event))}`;
}

function createCapacityBar(event) {
    const capacity = getCapacity(event);
    const registered = getRegisteredCount(event);
    const available = getAvailableSeats(event);
    const percentage = capacity > 0
        ? Math.min(100, Math.max(0, (registered / capacity) * 100))
        : 0;

    const container = createElement("div", "flex flex-col gap-1.5 mt-1");
    const labelRow = createElement("div", "flex justify-between text-xs font-medium text-on-surface-variant");
    labelRow.append(
        createElement("span", "", `${registered} / ${capacity} registered`),
        createElement("span", "font-semibold text-primary", `${available} ${available === 1 ? "seat" : "seats"} left`)
    );

    const progress = createElement("div", "w-full h-2 bg-surface-container rounded-full overflow-hidden");
    const bar = createElement(
        "div",
        `h-full rounded-full transition-all duration-300 ${isEventFull(event) ? "bg-outline" : "bg-secondary"}`
    );
    bar.style.width = `${percentage}%`;

    progress.appendChild(bar);
    container.append(labelRow, progress);
    return container;
}

async function loadEvents() {
    const params = new URLSearchParams();
    Object.entries(state.filters).forEach(([key, value]) => {
        if (value !== "" && value !== false && value !== null && value !== undefined) {
            params.set(key, String(value));
        }
    });

    try {
        const query = params.toString();
        const url = query ? `${API_BASE}?${query}` : API_BASE;
        const response = await eventsApiRequest(url);
        const events = getPayload(response, "events");
        state.events = Array.isArray(events) ? events : [];

        populateMajorFilter(state.events);
        renderEvents();
        if (state.view === "calendar") {
            renderCalendar();
        }
    } catch (error) {
        console.error("Loading events failed:", error);
        showMessage("Unable to load events.", "Events Error", true);
    }
}

function renderEvents() {
    const container = document.getElementById("eventsGridList");
    const countLabel = document.getElementById("eventsCountLabel");
    if (!container) return;

    if (countLabel) {
        countLabel.textContent = `(${state.events.length})`;
    }

    container.replaceChildren();
    if (state.events.length === 0) {
        renderEmptyState(container);
        return;
    }

    state.events.forEach(event => {
        container.appendChild(createEventCard(event));
    });
}

function createEventCard(event) {
    const card = createElement(
        "article",
        "bg-surface-container-lowest rounded-2xl shadow-sm border border-surface-container overflow-hidden flex flex-col justify-between p-space-md gap-space-sm hover:shadow-md transition-shadow"
    );

    const headerRow = createElement("div", "flex items-start justify-between gap-2");
    const tags = createElement("div", "flex flex-wrap gap-1.5");
    if (event.category) {
        tags.appendChild(
            createElement("span", "px-2.5 py-0.5 rounded-full bg-surface-container text-primary text-xs font-semibold", event.category)
        );
    }
    if (event.majorFocus) {
        tags.appendChild(
            createElement("span", "px-2.5 py-0.5 rounded-full bg-surface-container-low text-on-surface-variant text-xs font-medium", event.majorFocus)
        );
    }

    const full = isEventFull(event);
    const badge = createElement(
        "span",
        full
            ? "px-2.5 py-0.5 rounded-full bg-surface-dim text-on-surface-variant text-xs font-bold"
            : "px-2.5 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-xs font-bold",
        full ? "Full" : "Open"
    );
    headerRow.append(tags, badge);

    const titleLink = createElement(
        "a",
        "font-headline-md text-lg font-bold text-primary hover:text-secondary transition-colors block",
        event.title
    );
    titleLink.href = getEventURL(event);

    const host = createElement(
        "p",
        "text-xs font-semibold text-secondary",
        `Hosted by ${getHostName(event)}`
    );

    const meta = createElement(
        "p",
        "text-sm text-on-surface-variant",
        `${formatDate(event.eventDate)} • ${formatTime(event.startTime)} - ${formatTime(event.endTime)} • ${event.buildingName || ""} ${event.roomNumber || ""}`
    );

    const capacity = createCapacityBar(event);

    const actions = createElement("div", "flex flex-wrap items-center gap-2 pt-2 border-t border-surface-container");
    const detailsLink = createElement(
        "a",
        "px-4 py-2 rounded-full bg-surface-container-low text-primary text-xs font-semibold hover:bg-surface-container transition-colors",
        "View Details"
    );
    detailsLink.href = getEventURL(event);

    const registerButton = createElement(
        "button",
        event.isRegistered
            ? "px-4 py-2 rounded-full bg-primary-container text-on-primary text-xs font-semibold"
            : "px-4 py-2 rounded-full bg-secondary text-on-secondary text-xs font-semibold disabled:opacity-50",
        event.isRegistered ? "Withdraw" : (full ? "Event Full" : "Register")
    );
    registerButton.type = "button";
    registerButton.disabled = full && !event.isRegistered;
    registerButton.addEventListener("click", () => toggleRegistration(event));

    const bookmarkButton = createElement(
        "button",
        "ml-auto px-3 py-2 rounded-full bg-surface-container-low text-on-surface text-xs font-semibold",
        event.isBookmarked ? "★ Bookmarked" : "☆ Bookmark"
    );
    bookmarkButton.type = "button";
    bookmarkButton.addEventListener("click", () => toggleBookmark(event, bookmarkButton));

    actions.append(detailsLink, registerButton, bookmarkButton);
    card.append(headerRow, titleLink, host, meta, capacity, actions);
    return card;
}

function renderEmptyState(container) {
    const wrapper = createElement(
        "div",
        "col-span-full bg-surface-container-lowest rounded-2xl p-space-xl text-center border border-surface-container flex flex-col items-center gap-3"
    );
    wrapper.appendChild(createElement("h3", "font-headline-md font-bold text-primary", "No matching events found"));
    wrapper.appendChild(createElement("p", "text-sm text-on-surface-variant", "Try adjusting your search keywords, category tags, or major filter."));

    const clearButton = createElement(
        "button",
        "px-5 py-2 rounded-full bg-primary text-on-primary text-sm font-semibold",
        "Clear Filters"
    );
    clearButton.type = "button";
    clearButton.addEventListener("click", clearFilters);

    wrapper.appendChild(clearButton);
    container.appendChild(wrapper);
}

function applyDateRange(rangeKey) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    if (rangeKey === "week") {
        const weekEnd = new Date(today);
        weekEnd.setDate(today.getDate() + 7);
        state.filters.date_from = toISODate(today);
        state.filters.date_to = toISODate(weekEnd);
    } else if (rangeKey === "month") {
        const monthEnd = new Date(today);
        monthEnd.setDate(today.getDate() + 30);
        state.filters.date_from = toISODate(today);
        state.filters.date_to = toISODate(monthEnd);
    } else if (rangeKey === "upcoming") {
        state.filters.date_from = toISODate(today);
        state.filters.date_to = "";
    } else {
        state.filters.date_from = "";
        state.filters.date_to = "";
    }
}

function setActiveChipStyles(buttons, activeButton, activeClasses, inactiveClasses) {
    buttons.forEach(btn => {
        const isActive = btn === activeButton;
        activeClasses.forEach(cls => btn.classList.toggle(cls, isActive));
        inactiveClasses.forEach(cls => btn.classList.toggle(cls, !isActive));
    });
}

function initializeFilters() {
    const searchInput = document.getElementById("eventSearchInput");
    const majorSelect = document.getElementById("majorFilterSelect");
    const openCheckbox = document.getElementById("openOnlyCheckbox");
    const categoryButtons = Array.from(document.querySelectorAll("#categoryChips [data-category]"));
    const dateRangeButtons = Array.from(document.querySelectorAll("#dateRangeFilterGroup [data-range]"));

    const params = new URLSearchParams(window.location.search);
    state.filters.q = params.get("q") || "";

    if (searchInput) {
        searchInput.value = state.filters.q;
        searchInput.addEventListener("input", () => {
            state.filters.q = searchInput.value.trim();
            loadEvents();
        });
    }

    if (majorSelect) {
        majorSelect.addEventListener("change", () => {
            state.filters.major = majorSelect.value;
            loadEvents();
        });
    }

    if (openCheckbox) {
        openCheckbox.addEventListener("change", () => {
            state.filters.only_open = openCheckbox.checked;
            loadEvents();
        });
    }

    categoryButtons.forEach(chip => {
        chip.addEventListener("click", () => {
            state.filters.category = chip.dataset.category || "";
            setActiveChipStyles(
                categoryButtons,
                chip,
                ["bg-primary-container", "text-on-primary"],
                ["bg-surface-container", "text-on-surface-variant"]
            );
            loadEvents();
        });
    });

    dateRangeButtons.forEach(pill => {
        pill.addEventListener("click", () => {
            applyDateRange(pill.dataset.range || "upcoming");
            setActiveChipStyles(
                dateRangeButtons,
                pill,
                ["bg-surface-container-lowest", "text-primary", "font-semibold"],
                ["text-on-surface-variant"]
            );
            loadEvents();
        });
    });
}

function clearFilters() {
    state.filters = {
        q: "",
        category: "",
        major: "",
        date_from: "",
        date_to: "",
        only_open: false
    };

    const search = document.getElementById("eventSearchInput");
    const major = document.getElementById("majorFilterSelect");
    const open = document.getElementById("openOnlyCheckbox");
    if (search) search.value = "";
    if (major) major.value = "";
    if (open) open.checked = false;

    const categoryButtons = Array.from(document.querySelectorAll("#categoryChips [data-category]"));
    const allChip = categoryButtons.find(btn => (btn.dataset.category || "") === "");
    if (allChip) {
        setActiveChipStyles(
            categoryButtons,
            allChip,
            ["bg-primary-container", "text-on-primary"],
            ["bg-surface-container", "text-on-surface-variant"]
        );
    }

    const dateRangeButtons = Array.from(document.querySelectorAll("#dateRangeFilterGroup [data-range]"));
    const upcomingBtn = dateRangeButtons.find(btn => btn.dataset.range === "upcoming");
    if (upcomingBtn) {
        setActiveChipStyles(
            dateRangeButtons,
            upcomingBtn,
            ["bg-surface-container-lowest", "text-primary", "font-semibold"],
            ["text-on-surface-variant"]
        );
    }

    loadEvents();
}

function initializeViewToggle() {
    const gridButton = document.getElementById("viewGridBtn");
    const calendarButton = document.getElementById("viewCalendarBtn");
    const prevMonthBtn = document.getElementById("prevMonthBtn");
    const nextMonthBtn = document.getElementById("nextMonthBtn");

    if (gridButton) {
        gridButton.addEventListener("click", () => {
            state.view = "grid";
            updateView();
        });
    }

    if (calendarButton) {
        calendarButton.addEventListener("click", () => {
            state.view = "calendar";
            updateView();
        });
    }

    if (prevMonthBtn) {
        prevMonthBtn.addEventListener("click", () => {
            state.currentMonth = new Date(
                state.currentMonth.getFullYear(),
                state.currentMonth.getMonth() - 1,
                1
            );
            renderCalendar();
        });
    }

    if (nextMonthBtn) {
        nextMonthBtn.addEventListener("click", () => {
            state.currentMonth = new Date(
                state.currentMonth.getFullYear(),
                state.currentMonth.getMonth() + 1,
                1
            );
            renderCalendar();
        });
    }
}

function updateView() {
    const gridFeed = document.getElementById("eventsGridFeed");
    const calendarView = document.getElementById("monthlyCalendarView");
    const gridButton = document.getElementById("viewGridBtn");
    const calendarButton = document.getElementById("viewCalendarBtn");

    const isCalendar = state.view === "calendar";
    if (gridFeed) gridFeed.classList.toggle("hidden", isCalendar);
    if (calendarView) calendarView.classList.toggle("hidden", !isCalendar);

    if (gridButton && calendarButton) {
        setActiveChipStyles(
            [gridButton, calendarButton],
            isCalendar ? calendarButton : gridButton,
            ["bg-primary-container", "text-on-primary"],
            ["text-on-surface-variant"]
        );
    }

    if (isCalendar) {
        renderCalendar();
    }
}

function renderCalendar() {
    const container = document.getElementById("calendarDaysGrid");
    const monthTitle = document.getElementById("calendarMonthTitle");
    if (!container) return;

    const year = state.currentMonth.getFullYear();
    const month = state.currentMonth.getMonth();

    if (monthTitle) {
        monthTitle.textContent = state.currentMonth.toLocaleDateString("en-US", {
            month: "long",
            year: "numeric"
        });
    }

    container.replaceChildren();
    const firstDay = new Date(year, month, 1).getDay();
    const startDate = new Date(year, month, 1 - firstDay);

    for (let i = 0; i < 35; i++) {
        const cellDate = new Date(startDate);
        cellDate.setDate(startDate.getDate() + i);
        const cellISO = toISODate(cellDate);

        const cell = createElement(
            "div",
            "min-h-[96px] p-2 rounded-xl border border-surface-container bg-surface-container-low/40 flex flex-col gap-1"
        );
        if (cellDate.getMonth() !== month) {
            cell.classList.add("opacity-45");
        }

        cell.appendChild(
            createElement("span", "text-xs font-bold text-primary", String(cellDate.getDate()))
        );

        const dayEvents = state.events.filter(event => {
            const eventISO = String(event.eventDate || "").split("T")[0];
            return eventISO === cellISO;
        });

        dayEvents.forEach(event => {
            const chip = createElement(
                "a",
                "block truncate px-2 py-1 rounded-md bg-secondary-container text-on-secondary-container text-[11px] font-semibold hover:underline",
                event.title
            );
            chip.href = getEventURL(event);
            cell.appendChild(chip);
        });

        container.appendChild(cell);
    }
}

async function toggleRegistration(event) {
    const id = getEventId(event);
    const method = event.isRegistered ? "DELETE" : "POST";

    try {
        const response = await eventsApiRequest(`${API_BASE}/${id}/register`, { method });
        if (method === "POST") {
            const ticketCode = response.ticketCode || getPayload(response, "registration")?.ticketCode;
            event.isRegistered = true;
            event.ticketCode = ticketCode;
            showMessage(`Registration confirmed! Fast Pass: ${ticketCode || ""}`, "Seat Booked");
        } else {
            event.isRegistered = false;
            event.ticketCode = null;
            showMessage("Registration withdrawn.", "Seat Released");
        }
        await loadEvents();
    } catch (error) {
        if (error.status === 409) {
            showMessage(error.message || "Event Full or Already Registered", "Cannot Register", true);
        } else if (error.status === 401) {
            showMessage("Please log in as a student to register.", "Authentication Required", true);
        } else {
            showMessage(error.message || "Registration request failed.", "Error", true);
        }
    }
}

async function toggleBookmark(event, button) {
    try {
        const response = await eventsApiRequest(`${API_BASE}/${getEventId(event)}/bookmark`, {
            method: "POST"
        });
        event.isBookmarked = Boolean(response.bookmarked);

        if (button) {
            const labelEl = button.querySelector("#bookmarkLabel");
            const iconEl = button.querySelector("#bookmarkIcon");
            if (labelEl && iconEl) {
                iconEl.textContent = event.isBookmarked ? "bookmark" : "bookmark_border";
                labelEl.textContent = event.isBookmarked ? "Bookmarked (24h Reminder On)" : "Bookmark (24h Reminder)";
            } else {
                button.textContent = event.isBookmarked ? "★ Bookmarked" : "☆ Bookmark";
            }
        }

        showMessage(
            event.isBookmarked ? "Event bookmarked for 24h reminder." : "Bookmark removed.",
            "Bookmark Updated"
        );
    } catch (error) {
        if (error.status === 401) {
            showMessage("Please log in as a student to bookmark events.", "Authentication Required", true);
        } else {
            showMessage("Unable to update bookmark.", "Error", true);
        }
    }
}

function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value ?? "";
}

function openFastPassModal(event) {
    if (!event || !event.ticketCode) {
        showMessage("Register for this event first to generate your Fast Pass.", "Fast Pass Unavailable");
        return;
    }

    const modal = document.getElementById("fastPassModal");
    const subtitle = document.getElementById("fastPassVenueSubtitle");
    const codeBox = document.getElementById("fastPassCodeBox");

    if (subtitle) {
        subtitle.textContent = `${event.title} • ${event.buildingName || ""} ${event.roomNumber || ""}`;
    }
    if (codeBox) {
        codeBox.replaceChildren();
        codeBox.append(
            createElement("div", "text-xs uppercase tracking-wider text-on-surface-variant mb-1", "Digital Ticket Code"),
            createElement("div", "text-2xl font-mono font-extrabold text-primary tracking-widest", event.ticketCode),
            createElement("div", "text-xs text-secondary font-semibold mt-2", `${formatDate(event.eventDate)} • ${formatTime(event.startTime)}`)
        );
    }
    if (modal) {
        modal.classList.remove("hidden");
    }
}

function closeFastPassModal() {
    const modal = document.getElementById("fastPassModal");
    if (modal) {
        modal.classList.add("hidden");
    }
}

function initializeFastPassModal() {
    const openBtn = document.getElementById("openFastPassBtn");
    const closeBtn = document.getElementById("closeFastPassModal");
    const doneBtn = document.getElementById("doneFastPassBtn");
    const modal = document.getElementById("fastPassModal");

    if (openBtn) {
        openBtn.addEventListener("click", () => openFastPassModal(state.currentEvent));
    }
    if (closeBtn) closeBtn.addEventListener("click", closeFastPassModal);
    if (doneBtn) doneBtn.addEventListener("click", closeFastPassModal);
    if (modal) {
        modal.addEventListener("click", (e) => {
            if (e.target === modal) closeFastPassModal();
        });
    }
}

async function loadEventDetails() {
    const params = new URLSearchParams(window.location.search);
    const eventId = params.get("id");
    if (!eventId) {
        showMessage("Event ID is missing.", "Error", true);
        return;
    }

    try {
        const response = await eventsApiRequest(`${API_BASE}/${encodeURIComponent(eventId)}`);
        const event = getPayload(response, "event");
        state.currentEvent = event;
        renderEventDetails(event);

        if (event && event.isOfficer) {
            await initializeOfficerRoster(eventId);
        }
    } catch (error) {
        console.error(error);
        showMessage("Unable to load event details.", "Error", true);
    }
}

function renderEventDetails(event) {
    if (!event) return;

    setText("breadcrumbEventTitle", event.title);
    setText("eventTitle", event.title);
    setText("eventDescription", event.description);
    setText("eventScheduleText", `${formatDate(event.eventDate)} • ${formatTime(event.startTime)} - ${formatTime(event.endTime)}`);
    setText("eventVenueText", `${event.buildingName || ""} ${event.roomNumber || ""}`);

    const hostLink = document.getElementById("eventHostLink");
    if (hostLink) {
        hostLink.textContent = getHostName(event);
        hostLink.href = event.club_id != null
            ? `club-showcase.html?id=${encodeURIComponent(event.club_id)}`
            : "#";
    }

    const badgesContainer = document.getElementById("eventDetailBadges");
    if (badgesContainer) {
        badgesContainer.replaceChildren();
        [event.category, event.majorFocus].filter(Boolean).forEach(tag => {
            badgesContainer.appendChild(
                createElement("span", "px-3 py-1 rounded-full bg-surface-container-lowest/15 text-surface-bright text-xs font-semibold", tag)
            );
        });
    }

    const full = isEventFull(event);
    const statusBadge = document.getElementById("eventCapacityStatusBadge");
    if (statusBadge) {
        statusBadge.textContent = full ? "Full" : "Open";
    }

    const registered = getRegisteredCount(event);
    const capacity = getCapacity(event);
    const available = getAvailableSeats(event);
    setText("detailCapacityCount", `${registered} / ${capacity} (${available} ${available === 1 ? "seat" : "seats"} remaining)`);

    const bar = document.getElementById("detailCapacityBar");
    if (bar) {
        const percentage = capacity > 0 ? Math.min(100, (registered / capacity) * 100) : 0;
        bar.style.width = `${percentage}%`;
    }

    const detailsSlot = document.getElementById("eventFullDetailsSlot");
    if (detailsSlot) {
        detailsSlot.replaceChildren();
        const list = createElement("dl", "grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm");
        const pairs = [
            ["Category", event.category || "General"],
            ["Academic Focus", event.majorFocus || "All Majors"],
            ["Venue Capacity", `${event.seatingCapacity || capacity} seats max`],
            ["Registration Status", event.isRegistered ? `Registered (${event.ticketCode})` : "Not Registered"]
        ];
        pairs.forEach(([label, val]) => {
            const box = createElement("div", "p-3 rounded-xl bg-surface-container-low");
            box.append(
                createElement("dt", "text-xs text-on-surface-variant", label),
                createElement("dd", "font-semibold text-primary mt-0.5", val)
            );
            list.appendChild(box);
        });
        detailsSlot.appendChild(list);
    }

    const registerButton = document.getElementById("eventDetailRegisterBtn");
    const regBtnLabel = document.getElementById("regBtnLabel");
    if (registerButton) {
        if (regBtnLabel) {
            regBtnLabel.textContent = event.isRegistered
                ? "Withdraw Registration"
                : (full ? "Event Full" : "Confirm Registration");
        } else {
            registerButton.textContent = event.isRegistered ? "Withdraw Registration" : "Confirm Registration";
        }
        registerButton.disabled = full && !event.isRegistered;
        registerButton.onclick = () => toggleDetailRegistration(event);
    }

    const bookmarkButton = document.getElementById("eventDetailBookmarkBtn");
    const bookmarkLabel = document.getElementById("bookmarkLabel");
    const bookmarkIcon = document.getElementById("bookmarkIcon");
    if (bookmarkButton) {
        if (bookmarkIcon) bookmarkIcon.textContent = event.isBookmarked ? "bookmark" : "bookmark_border";
        if (bookmarkLabel) {
            bookmarkLabel.textContent = event.isBookmarked
                ? "Bookmarked (24h Reminder On)"
                : "Bookmark (24h Reminder)";
        }
        bookmarkButton.onclick = () => toggleBookmark(event, bookmarkButton);
    }

    const fastPassBtn = document.getElementById("openFastPassBtn");
    if (fastPassBtn) {
        fastPassBtn.classList.toggle("hidden", !event.isRegistered);
    }
    document.dispatchEvent(new CustomEvent("event-details:rendered", { detail: event }));
}

async function toggleDetailRegistration(event) {
    const id = getEventId(event);
    const method = event.isRegistered ? "DELETE" : "POST";

    try {
        const response = await eventsApiRequest(`${API_BASE}/${id}/register`, { method });
        if (method === "POST") {
            const ticketCode = response.ticketCode || getPayload(response, "registration")?.ticketCode;
            event.isRegistered = true;
            event.ticketCode = ticketCode;
            await loadEventDetails();
            if (ticketCode) {
                openFastPassModal({ ...event, ticketCode });
            }
            showMessage("Registration confirmed!", "Fast Pass Issued");
        } else {
            event.isRegistered = false;
            event.ticketCode = null;
            showMessage("Registration withdrawn.", "Seat Released");
            await loadEventDetails();
        }
    } catch (error) {
        if (error.status === 409) {
            showMessage(error.message || "Event Full", "Cannot Register", true);
        } else if (error.status === 401) {
            showMessage("Please log in as a student to register.", "Authentication Required", true);
        } else {
            showMessage(error.message || "Registration failed.", "Error", true);
        }
    }
}

async function initializeOfficerRoster(eventId) {
    const panel = document.getElementById("officerRosterPanel");
    if (!panel) return;

    try {
        const response = await eventsApiRequest(`${API_BASE}/${eventId}/roster`);
        const attendees = response.roster ?? response.attendees ?? [];
        panel.classList.remove("hidden");
        panel.classList.add("flex");
        renderRoster(Array.isArray(attendees) ? attendees : [], eventId);
    } catch (error) {
        if (error.status === 403 || error.status === 401) {
            panel.classList.add("hidden");
            panel.classList.remove("flex");
        } else {
            showMessage("Unable to load officer roster.", "Error", true);
        }
    }
}

function renderRoster(attendees, eventId) {
    const container = document.getElementById("officerRosterList");
    if (!container) return;

    container.replaceChildren();
    if (attendees.length === 0) {
        container.appendChild(createElement("p", "text-xs text-on-surface-variant", "No registered attendees yet."));
        return;
    }

    attendees.forEach(attendee => {
        const item = createElement(
            "div",
            "p-3 rounded-xl bg-surface-container-low flex flex-col gap-2 border border-surface-container"
        );

        const topRow = createElement("div", "flex items-center justify-between gap-2");
        topRow.append(
            createElement("span", "text-sm font-bold text-primary", attendee.fullName),
            createElement(
                "span",
                attendee.attendanceStatus === "PRESENT"
                    ? "px-2 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-[11px] font-bold"
                    : "px-2 py-0.5 rounded-full bg-surface-dim text-on-surface-variant text-[11px] font-bold",
                attendee.attendanceStatus
            )
        );

        const metaRow = createElement(
            "div",
            "text-xs text-on-surface-variant flex justify-between",
            `${attendee.major || "Student"} • ${attendee.ticketCode}`
        );

        const btnRow = createElement("div", "flex gap-2");
        const presentButton = createElement(
            "button",
            "flex-1 py-1 rounded-lg bg-secondary text-on-secondary text-xs font-semibold",
            "Present"
        );
        presentButton.type = "button";
        presentButton.onclick = () => updateAttendance(eventId, attendee.registrationID, "PRESENT");

        const absentButton = createElement(
            "button",
            "flex-1 py-1 rounded-lg bg-surface-container text-primary text-xs font-semibold",
            "Absent"
        );
        absentButton.type = "button";
        absentButton.onclick = () => updateAttendance(eventId, attendee.registrationID, "ABSENT");

        btnRow.append(presentButton, absentButton);
        item.append(topRow, metaRow, btnRow);
        container.appendChild(item);
    });
}

async function updateAttendance(eventId, registrationId, status) {
    try {
        await eventsApiRequest(`${API_BASE}/${eventId}/roster/${registrationId}`, {
            method: "PATCH",
            body: JSON.stringify({ attendanceStatus: status })
        });
        showMessage(`Attendance updated: ${status}`, "Check-In Saved");
        await initializeOfficerRoster(eventId);
    } catch (error) {
        if (error.status === 403) {
            showMessage("You are not authorized to check attendance.", "Forbidden", true);
        } else {
            showMessage(error.message || "Attendance update failed.", "Error", true);
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const page = window.location.pathname;

    if (page.endsWith("/events.html") || page.endsWith("/events")) {
        initializeFilters();
        initializeViewToggle();
        loadEvents();
    }

    if (page.endsWith("/event-details.html") || page.endsWith("/event-details")) {
        initializeFastPassModal();
        loadEventDetails();
    }
});
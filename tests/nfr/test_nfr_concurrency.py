import threading
from concurrent.futures import ThreadPoolExecutor

from src.db import get_db_connection
from src.models.event import Event
from src.models.event_proposal import EventProposal, VenueConflictError
from src.models.event_registration import EventFullError, EventRegistration
from src.models.membership import Membership, MembershipError

WORKERS_LAST_SEAT = 50
RACE_DATE = "2031-05-04"

def _run_race(app, worker, args_list):
    """Run `worker(*args)` for every args tuple, all released by one barrier."""
    barrier = threading.Barrier(len(args_list))

    def task(args):
        with app.app_context():
            barrier.wait(timeout=30)
            try:
                return worker(*args)
            except Exception as exc:  
                return ("UNEXPECTED", f"{type(exc).__name__}: {exc}")

    with ThreadPoolExecutor(max_workers=len(args_list)) as pool:
        return list(pool.map(task, args_list))


def _seed_students(app, count, first=202600001):
    """Insert `count` extra students (+ users) and return their IDs."""
    ids = [str(first + i) for i in range(count)]
    with app.app_context():
        conn = get_db_connection()
        try:
            for sid in ids:
                cur = conn.execute(
                    "INSERT INTO User (email, passwordHash, role, isVerified) "
                    "VALUES (?, 'x', 'STUDENT', 1)",
                    (f"{sid}@zewailcity.edu.eg",),
                )
                conn.execute(
                    "INSERT INTO Student (studentID, userID, fullName) VALUES (?, ?, ?)",
                    (sid, cur.lastrowid, f"Load Student {sid}"),
                )
            conn.commit()
        finally:
            conn.close()
    return ids


def _create_event(app, capacity):
    with app.app_context():
        conn = get_db_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO Event (club_id, venue_id, title, eventDate, startTime, endTime,
                                   capacity, approvalStatus)
                VALUES (1, 2, 'Last Seat Showcase', '2031-04-01', '10:00', '12:00', ?, 'APPROVED')
                """,
                (capacity,),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()


def _book(student_id, event_id):
    try:
        reg = EventRegistration.create(student_id, event_id)
        return ("OK", reg["ticketCode"])
    except EventFullError:
        return ("FULL", None)


def _count(results, label):
    return sum(1 for r in results if r[0] == label)


def test_fifty_simultaneous_last_seat_bookings_allow_exactly_one(client):
    app = client.application
    students = _seed_students(app, WORKERS_LAST_SEAT)
    event_id = _create_event(app, capacity=1)

    results = _run_race(app, _book, [(sid, event_id) for sid in students])

    unexpected = [r for r in results if r[0] == "UNEXPECTED"]
    assert not unexpected, f"deadlocks/unhandled DB errors: {unexpected[:3]}"
    assert _count(results, "OK") == 1
    assert _count(results, "FULL") == WORKERS_LAST_SEAT - 1

    with app.app_context():
        assert Event.getAvailableCapacity(event_id) == 0  
        conn = get_db_connection()
        try:
            registered = conn.execute(
                "SELECT COUNT(*) FROM EventRegistration WHERE event_id = ? AND status = 'REGISTERED'",
                (event_id,),
            ).fetchone()[0]
        finally:
            conn.close()
    assert registered == 1


def test_fifty_simultaneous_http_registrations_return_one_201_and_rest_409(client):
    """Same race through the real HTTP route (session auth, JSON, error mapping)."""
    app = client.application
    students = _seed_students(app, WORKERS_LAST_SEAT, first=202600101)
    event_id = _create_event(app, capacity=1)
    barrier = threading.Barrier(len(students))

    def post_register(student_id):
        with app.test_client() as http:
            with http.session_transaction() as sess:
                sess["userID"] = 1
                sess["studentID"] = student_id
                sess["email"] = f"{student_id}@zewailcity.edu.eg"
                sess["role"] = "STUDENT"
            barrier.wait(timeout=30)
            return http.post(f"/api/events/{event_id}/register").status_code

    with ThreadPoolExecutor(max_workers=len(students)) as pool:
        codes = list(pool.map(post_register, students))

    assert codes.count(201) == 1, codes
    assert codes.count(409) == len(students) - 1, codes
    assert not [c for c in codes if c >= 500], "no 5xx / lock errors allowed"
    with app.app_context():
        assert Event.getAvailableCapacity(event_id) == 0


def test_last_seat_race_with_five_seats_never_overbooks(client):
    """Boundary: 50 students, 5 seats -> exactly 5 tickets, all with unique codes."""
    app = client.application
    students = _seed_students(app, WORKERS_LAST_SEAT, first=202600201)
    event_id = _create_event(app, capacity=5)

    results = _run_race(app, _book, [(sid, event_id) for sid in students])

    assert not [r for r in results if r[0] == "UNEXPECTED"]
    assert _count(results, "OK") == 5
    assert _count(results, "FULL") == WORKERS_LAST_SEAT - 5
    tickets = [r[1] for r in results if r[0] == "OK"]
    assert len(set(tickets)) == 5
    with app.app_context():
        assert Event.getAvailableCapacity(event_id) == 0

def _decide(membership_id, club_id, decision):
    try:
        res = Membership.decide(membership_id, club_id, decision, "Development", "race")
        return ("OK", res["status"])
    except MembershipError as exc:
        return ("ERR", exc.status_code)


def test_concurrent_officer_decisions_allow_exactly_one_commit(client):
    app = client.application
    with app.app_context():
        pending = Membership.getPendingQueue(1)
        assert pending, "seed data must contain a PENDING application for club 1"
        target = pending[0]["membershipID"]

    decisions = ["APPROVE", "REJECT"] * 4  
    results = _run_race(app, _decide, [(target, 1, d) for d in decisions])

    assert not [r for r in results if r[0] == "UNEXPECTED"]
    assert _count(results, "OK") == 1
    assert _count(results, "ERR") == len(decisions) - 1
    assert all(r[1] == 409 for r in results if r[0] == "ERR")

    with app.app_context():
        final = Membership.getById(target)
    assert final["status"] in ("ACTIVE", "REJECTED") 

def _propose(club_id, venue_id, start, end, tag):
    try:
        p = EventProposal.submit(club_id, venue_id, f"Race {tag}", "d", "Academic",
                                 RACE_DATE, start, end, 10)
        return ("OK", p["proposalID"])
    except VenueConflictError:
        return ("CONFLICT", None)


def _pending_holds(app, venue_id):
    with app.app_context():
        conn = get_db_connection()
        try:
            return conn.execute(
                "SELECT COUNT(*) FROM EventProposal WHERE venue_id = ? "
                "AND requestedDate = ? AND status = 'PENDING'",
                (venue_id, RACE_DATE),
            ).fetchone()[0]
        finally:
            conn.close()


def test_two_clubs_proposing_same_venue_and_slot_allow_exactly_one(client):
    app = client.application
    results = _run_race(
        app, _propose,
        [(1, 2, "10:00", "12:00", "club1"), (2, 2, "10:00", "12:00", "club2")],
    )
    assert not [r for r in results if r[0] == "UNEXPECTED"]
    assert _count(results, "OK") == 1
    assert _count(results, "CONFLICT") == 1
    assert _pending_holds(app, 2) == 1


def test_thirty_clubs_racing_for_overlapping_slots_allow_exactly_one(client):
    """Different but overlapping windows must still collide (interval overlap, not equality)."""
    app = client.application
    windows = [("10:00", "12:00"), ("11:00", "13:00"), ("09:00", "10:30"), ("11:30", "12:30")]
    args = [(1 + (i % 4), 2, *windows[i % len(windows)], i) for i in range(30)]

    results = _run_race(app, _propose, args)

    assert not [r for r in results if r[0] == "UNEXPECTED"]
    accepted = [(args[i][2], args[i][3]) for i, r in enumerate(results) if r[0] == "OK"]
    assert accepted, "someone must win"
    for i, (s1, e1) in enumerate(accepted):
        for s2, e2 in accepted[i + 1:]:
            assert not (s1 < e2 and e1 > s2), f"overlapping holds granted: {accepted}"
    assert _pending_holds(app, 2) == len(accepted)


def test_concurrent_proposals_for_different_venues_all_succeed(client):
    """The lock must not serialize into false conflicts across different rooms."""
    app = client.application
    results = _run_race(
        app, _propose,
        [(1, 1, "10:00", "12:00", "a"), (2, 2, "10:00", "12:00", "b"),
         (3, 3, "10:00", "12:00", "c"), (4, 4, "10:00", "12:00", "d")],
    )
    assert _count(results, "OK") == 4
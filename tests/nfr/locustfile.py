import os
import random

from locust import HttpUser, between, events, task

P95_LIMIT_MS = 2000
P99_LIMIT_MS = 3000

STUDENT_PASSWORD = os.getenv("LOCUST_STUDENT_PASSWORD", "Student@1234")
STUDENT_EMAILS = [
    e.strip()
    for e in os.getenv(
        "LOCUST_STUDENT_EMAILS",
        ",".join([
            "s-omar.ashraf@zewailcity.edu.eg",
            "s-abdelrahman.rabee@zewailcity.edu.eg",
            "s-ahmad.magdy@zewailcity.edu.eg",
            "s-mazen.mohamed@zewailcity.edu.eg",
            "s-youssef.tarek@zewailcity.edu.eg",
            "ahmed@zewailcity.edu.eg",
            "omar@zewailcity.edu.eg",
            "nour@zewailcity.edu.eg",
            "mariam@zewailcity.edu.eg",
            "youssef@zewailcity.edu.eg",
            "salma@zewailcity.edu.eg",
        ]),
    ).split(",")
    if e.strip()
]

EVENT_FILTERS = [
    {},
    {"category": "Academic"},
    {"category": "Cultural"},
    {"only_open": "true"},
    {"q": "workshop"},
    {"date_from": "2026-01-01", "date_to": "2027-12-31"},
]
CLUB_FILTERS = [{}, {"category": "ENGINEERING"}, {"category": "SCIENCE"}, {"q": "club"}]


class BrowsingUser(HttpUser):
    """Abstract base holding the public-page tasks shared by both user types."""

    abstract = True

    event_ids = [1, 2, 3, 4, 5, 6]
    club_ids = [1, 2, 3, 4]

    def _discover(self):
        """Learn real IDs from the listings so detail requests hit valid rows."""
        with self.client.get("/api/events", name="/api/events", catch_response=True) as resp:
            if resp.status_code == 200:
                try:
                    body = resp.json()
                    items = body.get("events", body) if isinstance(body, dict) else body
                    ids = [e["eventID"] for e in items if "eventID" in e]
                    if ids:
                        self.event_ids = ids
                except (ValueError, TypeError, KeyError):
                    pass
            else:
                resp.failure(f"events listing returned {resp.status_code}")
        with self.client.get("/api/clubs", name="/api/clubs", catch_response=True) as resp:
            if resp.status_code == 200:
                try:
                    body = resp.json()
                    items = body.get("clubs", body) if isinstance(body, dict) else body
                    ids = [c["clubID"] for c in items if "clubID" in c]
                    if ids:
                        self.club_ids = ids
                except (ValueError, TypeError, KeyError):
                    pass
            else:
                resp.failure(f"clubs listing returned {resp.status_code}")

    @task(5)
    def event_board(self):
        self.client.get("/api/events", params=random.choice(EVENT_FILTERS), name="/api/events")

    @task(4)
    def event_details(self):
        event_id = random.choice(self.event_ids)
        self.client.get(f"/api/events/{event_id}", name="/api/events/[id]")

    @task(3)
    def club_directory(self):
        self.client.get("/api/clubs", params=random.choice(CLUB_FILTERS), name="/api/clubs")

    @task(3)
    def club_showcase(self):
        club_id = random.choice(self.club_ids)
        self.client.get(f"/api/clubs/{club_id}", name="/api/clubs/[id]")

    @task(1)
    def health(self):
        self.client.get("/api/health", name="/api/health")


class VisitorUser(BrowsingUser):
    """Unauthenticated visitor browsing public pages."""

    weight = 1
    wait_time = between(1, 3)

    def on_start(self):
        self._discover()


class StudentUser(BrowsingUser):
    """Student who logs in once, then browses and opens the dashboard."""

    weight = 3
    wait_time = between(1, 3)

    def on_start(self):
        email = random.choice(STUDENT_EMAILS)
        with self.client.post(
            "/api/auth/login",
            json={"email": email, "password": STUDENT_PASSWORD},
            name="/api/auth/login",
            catch_response=True,
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"login failed for {email}: {resp.status_code}")
        self._discover()

    @task(4)
    def dashboard(self):
        self.client.get("/api/students/me/dashboard", name="/api/students/me/dashboard")


@events.quitting.add_listener
def _evaluate_nfr1(environment, **_kwargs):
    """Print an NFR-1 verdict and fail the process if a criterion is missed."""
    total = environment.stats.total
    if total.num_requests == 0:
        print("\nNFR-1: no requests were recorded.")
        environment.process_exit_code = 1
        return

    p95 = total.get_response_time_percentile(0.95)
    p99 = total.get_response_time_percentile(0.99)
    checks = [
        (f"p95 < {P95_LIMIT_MS} ms (got {p95:.0f} ms)", p95 < P95_LIMIT_MS),
        (f"p99 < {P99_LIMIT_MS} ms (got {p99:.0f} ms)", p99 < P99_LIMIT_MS),
        (f"0 failed requests (got {total.num_failures} of {total.num_requests})", total.num_failures == 0),
    ]
    print("\n NFR-1 PERFORMANCE VERDICT")
    for label, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    passed = all(ok for _, ok in checks)
    print(f"  RESULT: {'PASS' if passed else 'FAIL'}")
    print("=====")
    if not passed:
        environment.process_exit_code = 1
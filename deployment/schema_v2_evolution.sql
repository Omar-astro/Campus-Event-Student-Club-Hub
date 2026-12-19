PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS EventWaitlist (
    waitlistID INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL REFERENCES Student(studentID) ON DELETE CASCADE,
    event_id INTEGER NOT NULL REFERENCES Event(eventID) ON DELETE CASCADE,
    joinedAt TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'WAITING'
        CHECK (status IN ('WAITING', 'PROMOTED', 'CANCELLED')),
    promotedAt TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_waitlist_active_unique
    ON EventWaitlist(student_id, event_id) WHERE status = 'WAITING';

CREATE INDEX IF NOT EXISTS idx_waitlist_event_fifo
    ON EventWaitlist(event_id, status, joinedAt, waitlistID);

CREATE TABLE IF NOT EXISTS EventProposalRevision (
    revisionID INTEGER PRIMARY KEY AUTOINCREMENT,
    proposal_id INTEGER NOT NULL REFERENCES EventProposal(proposalID) ON DELETE CASCADE,
    revisionNo INTEGER NOT NULL CHECK (revisionNo >= 1),
    previousStatus TEXT NOT NULL
        CHECK (previousStatus IN ('PENDING', 'REJECTED', 'WITHDRAWN')),
    previousSnapshot TEXT NOT NULL,
    adminFeedbackAtTime TEXT,
    revisedAt TEXT NOT NULL,
    UNIQUE (proposal_id, revisionNo)
);

CREATE INDEX IF NOT EXISTS idx_proposal_revision_proposal
    ON EventProposalRevision(proposal_id, revisionNo);

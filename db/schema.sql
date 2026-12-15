-- claims: what the employee submitted (may be incomplete).
-- bills: a complete, extracted bill; used by duplicate and daily-cap rules.
-- decisions: audit record, one per claim.
CREATE TABLE IF NOT EXISTS claims (
    id           BIGSERIAL PRIMARY KEY,
    employee_id  TEXT        NOT NULL,
    grade        TEXT,
    trip_purpose TEXT,
    manager_note TEXT,
    travel_start DATE,
    travel_end   DATE,
    raw          JSONB       NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (travel_end >= travel_start)
);

CREATE TABLE IF NOT EXISTS bills (
    id          BIGSERIAL     NOT NULL,
    claim_id    BIGINT        NOT NULL REFERENCES claims(id),
    employee_id TEXT          NOT NULL,   -- copied from claims so the daily-cap query needs no join
    vendor      TEXT          NOT NULL,
    bill_no     TEXT          NOT NULL,
    bill_date   DATE          NOT NULL,
    amount      NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    category    TEXT          NOT NULL CHECK (category IN ('meal','cab','hotel','train')),
    gst_no      TEXT,
    status      TEXT          NOT NULL CHECK (status IN ('approve','reject','needs_more_info')),
    -- Keys on a partitioned table must include the partition column.
    PRIMARY KEY (id, bill_date),
    UNIQUE (claim_id, bill_date)
) PARTITION BY RANGE (bill_date);

-- One partition per month; the duplicate and daily-total queries filter on bill_date,
-- so each reads a single partition. Dates outside the range go to bills_other.
DO $$
DECLARE m DATE;
BEGIN
    FOR m IN SELECT generate_series(DATE '2025-01-01', DATE '2027-12-01', INTERVAL '1 month')::DATE LOOP
        EXECUTE format('CREATE TABLE IF NOT EXISTS %I PARTITION OF bills FOR VALUES FROM (%L) TO (%L)',
                       'bills_' || to_char(m, 'YYYY_MM'), m, (m + INTERVAL '1 month')::DATE);
    END LOOP;
END $$;
CREATE TABLE IF NOT EXISTS bills_other PARTITION OF bills DEFAULT;

-- R2: one bill, one claim. Bills still awaiting information may be resubmitted.
-- vendor is last so the same index also finds the bill under another vendor name.
CREATE UNIQUE INDEX IF NOT EXISTS uq_bills_identity
    ON bills (bill_no, bill_date, amount, vendor)
    WHERE status <> 'needs_more_info';

-- R3: meal total per employee per day.
CREATE INDEX IF NOT EXISTS ix_bills_emp_date
    ON bills (employee_id, bill_date);

CREATE TABLE IF NOT EXISTS decisions (
    id         BIGSERIAL PRIMARY KEY,
    claim_id   BIGINT      NOT NULL UNIQUE REFERENCES claims(id),
    decision   TEXT        NOT NULL CHECK (decision IN ('approve','reject','needs_more_info')),
    rule_no    TEXT        NOT NULL,
    reason     TEXT        NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

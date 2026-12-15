-- Kickoff data-layer change: store the manager's note on a claim (rule R8).
-- Safe on a database that already holds claims.
ALTER TABLE claims ADD COLUMN IF NOT EXISTS manager_note TEXT;

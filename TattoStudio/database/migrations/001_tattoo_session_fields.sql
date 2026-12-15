-- Apply once to installations created before session number/status were added.
ALTER TABLE tattoo_sessions
    ADD COLUMN IF NOT EXISTS session_number INTEGER;
ALTER TABLE tattoo_sessions
    ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'Запланирован';

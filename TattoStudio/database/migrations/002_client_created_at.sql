-- Existing clients retain NULL because their original creation date was not stored.
ALTER TABLE clients ADD COLUMN IF NOT EXISTS created_at TIMESTAMP;
ALTER TABLE clients ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;

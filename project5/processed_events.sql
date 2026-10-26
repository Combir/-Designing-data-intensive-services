CREATE TABLE IF NOT EXISTS processed_events (
    event_id    VARCHAR(64) PRIMARY KEY,
    topic       VARCHAR(128) NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Индекс по времени для очистки старых записей[cite: 7]
CREATE INDEX IF NOT EXISTS idx_processed_events_time
    ON processed_events(processed_at);
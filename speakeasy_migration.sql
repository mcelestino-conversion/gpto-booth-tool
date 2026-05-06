CREATE TABLE IF NOT EXISTS speakeasy_carriers (
    id SERIAL PRIMARY KEY,
    password TEXT NOT NULL UNIQUE,
    carrier_name TEXT,
    website_url TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    metadata JSONB,
    date_created TIMESTAMP NOT NULL DEFAULT NOW(),
    date_updated TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_speakeasy_carriers_active
ON speakeasy_carriers (is_active);

CREATE UNIQUE INDEX IF NOT EXISTS uq_speakeasy_carriers_password_lower
ON speakeasy_carriers (LOWER(password));

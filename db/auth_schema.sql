CREATE TABLE IF NOT EXISTS controller_users (
    id BIGSERIAL PRIMARY KEY,

    email TEXT NOT NULL UNIQUE,

    password_hash TEXT NOT NULL,

    role TEXT NOT NULL DEFAULT 'controller'
        CHECK (role = 'controller'),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (email = LOWER(TRIM(email))),
    CHECK (LENGTH(email) > 0),
    CHECK (LENGTH(password_hash) > 0)
);

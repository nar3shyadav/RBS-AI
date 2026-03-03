-- R.B.S.AI Identity Service Schema
-- Initialized automatically when Docker Postgres starts

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS users (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  google_id     VARCHAR(255) UNIQUE NOT NULL,
  email         VARCHAR(255) UNIQUE NOT NULL,
  name          VARCHAR(255) NOT NULL,
  role          VARCHAR(50)  NOT NULL DEFAULT 'AGENT'
                CHECK (role IN ('ADMIN','MANAGER','AGENT','PUBLIC')),
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS folder_role_mappings (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  folder_id     VARCHAR(255) NOT NULL,
  folder_name   VARCHAR(255),
  roles         TEXT[]       NOT NULL,
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  UNIQUE(folder_id)
);

CREATE TABLE IF NOT EXISTS active_model_config (
  id            SERIAL PRIMARY KEY,
  provider      VARCHAR(50)  NOT NULL DEFAULT 'openai'
                CHECK (provider IN ('openai','gemini')),
  model_name    VARCHAR(100) NOT NULL DEFAULT 'gpt-4o-mini',
  updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  updated_by    VARCHAR(255) NOT NULL DEFAULT 'system'
);

-- Insert default model config if empty
INSERT INTO active_model_config (provider, model_name, updated_by)
SELECT 'openai', 'gpt-4o-mini', 'system'
WHERE NOT EXISTS (SELECT 1 FROM active_model_config);

-- Index for fast user lookup by google_id
CREATE INDEX IF NOT EXISTS idx_users_google_id ON users(google_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

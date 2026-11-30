-- VaultProto Seed Data
-- Demo accounts only – no real personal data

-- XOR key=42 encoded passwords:
-- admin123 -> KysrKSorKio=  (decoded via app)
-- user123  -> KystKio=
-- guest123 -> KystKyo=
-- NOTE: passwords encoded by app at runtime; insert pre-encoded values below

INSERT INTO users (full_name, email, password_hash, role) VALUES
    ('Admin User',    'admin@vault.demo', 'KysrKSorKio=', 'admin'),
    ('Standard User', 'user@vault.demo',  'Kyso*',        'user'),
    ('Guest Viewer',  'guest@vault.demo', 'Kyso+',        'guest')
ON CONFLICT (email) DO NOTHING;

-- We use a helper function to insert with correct encoding
-- The actual seed is run via Python seed script (see backend/seed.py)

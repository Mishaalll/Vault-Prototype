"""
VaultProto – Seed script
Inserts demo users and sample secrets (no real personal data).
Run once on first startup via Docker entrypoint.
"""
import psycopg2
import os
import base64
import time

DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://vaultuser:vaultpass@db:5432/vaultdb')

XOR_KEY = 42


def xor_encrypt(text, key=XOR_KEY):
    return base64.b64encode(bytes([ord(c) ^ key for c in text])).decode()


def wait_for_db(url, retries=10, delay=3):
    for i in range(retries):
        try:
            conn = psycopg2.connect(url)
            conn.close()
            print("Database ready.")
            return True
        except Exception as e:
            print(f"Waiting for DB ({i+1}/{retries})... {e}")
            time.sleep(delay)
    return False


def run():
    if not wait_for_db(DATABASE_URL):
        print("Could not connect to database. Exiting.")
        return

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    # Apply schema
    schema_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'schema.sql')
    with open(schema_path) as f:
        cur.execute(f.read())
    conn.commit()
    print("Schema applied.")

    # Seed users
    demo_users = [
        ('Admin User',    'admin@vault.demo', 'admin123', 'admin'),
        ('Standard User', 'user@vault.demo',  'user123',  'user'),
        ('Guest Viewer',  'guest@vault.demo', 'guest123', 'guest'),
    ]
    for full_name, email, password, role in demo_users:
        cur.execute(
            "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s,%s,%s,%s) ON CONFLICT (email) DO NOTHING",
            (full_name, email, xor_encrypt(password), role)
        )
    conn.commit()
    print("Users seeded.")

    # Get admin and user ids
    cur.execute("SELECT id FROM users WHERE email='admin@vault.demo'")
    admin_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM users WHERE email='user@vault.demo'")
    user_id = cur.fetchone()[0]

    # Seed demo secrets (fake data only)
    demo_secrets = [
        ('Demo GitHub Token',   'ghp_DEMO_NOT_REAL_XXXX', 'token',    'Demo token – not real',         admin_id, 'active'),
        ('Demo API Key',        'sk-demo-XXXX-NOT-REAL',  'api_key',  'Sample API key placeholder',    admin_id, 'active'),
        ('Demo DB Password',    'DemoPass!FAKE',          'password', 'Fake password for demo only',   user_id,  'active'),
        ('Old Staging Token',   'OLD-DEMO-TOKEN-FAKE',   'token',    'Archived demo token',           user_id,  'archived'),
        ('Demo Admin Note',     'This is a demo note.',   'note',     'General notes field example',   admin_id, 'active'),
    ]
    for title, value, category, description, owner_id, status in demo_secrets:
        cur.execute(
            """INSERT INTO secrets (title, encrypted_value, category, description, owner_id, status)
               VALUES (%s,%s,%s,%s,%s,%s)
               ON CONFLICT DO NOTHING""",
            (title, xor_encrypt(value), category, description, owner_id, status)
        )
    conn.commit()
    print("Secrets seeded.")
    conn.close()
    print("Seed complete.")


if __name__ == '__main__':
    run()

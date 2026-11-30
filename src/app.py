from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from functools import wraps
import psycopg2
import psycopg2.extras
import os
import base64
import datetime

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-prod')

DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://vaultuser:vaultpass@db:5432/vaultdb')


def get_db():
    if 'db' not in g:
        g.db = psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)
    return g.db


@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


# --- Simple XOR encryption (learning prototype only) ---
def xor_encrypt(text, key=42):
    return base64.b64encode(bytes([ord(c) ^ key for c in text])).decode()


def xor_decrypt(token, key=42):
    try:
        decoded = base64.b64decode(token.encode())
        return ''.join([chr(b ^ key) for b in decoded])
    except Exception:
        return '***error***'


# --- Audit log ---
def log_action(action, entity_name, entity_id=None):
    if 'user_id' in session:
        try:
            db = get_db()
            cur = db.cursor()
            cur.execute(
                "INSERT INTO audit_logs (user_id, action, entity_name, entity_id) VALUES (%s, %s, %s, %s)",
                (session['user_id'], action, entity_name, entity_id)
            )
            db.commit()
        except Exception:
            pass


# --- Auth decorators ---
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Access denied. Admins only.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


# ===================== AUTH =====================

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('login.html')

        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s AND password_hash = %s", (email, xor_encrypt(password)))
        user = cur.fetchone()

        if user:
            session['user_id'] = user['id']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            session['email'] = user['email']
            log_action('LOGIN', 'users', user['id'])
            flash(f"Welcome, {user['full_name']}!", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    log_action('LOGOUT', 'users', session.get('user_id'))
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route('/public')
def public():
    return render_template('public.html')


# ===================== DASHBOARD =====================

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cur = db.cursor()

    if session['role'] == 'admin':
        cur.execute("SELECT COUNT(*) AS cnt FROM secrets WHERE status = 'active'")
        total_secrets = cur.fetchone()['cnt']
        cur.execute("SELECT COUNT(*) AS cnt FROM users")
        total_users = cur.fetchone()['cnt']
        cur.execute("SELECT COUNT(*) AS cnt FROM audit_logs")
        total_logs = cur.fetchone()['cnt']
        cur.execute("SELECT COUNT(*) AS cnt FROM secrets WHERE status = 'archived'")
        archived = cur.fetchone()['cnt']
    else:
        cur.execute("SELECT COUNT(*) AS cnt FROM secrets WHERE owner_id = %s AND status = 'active'", (session['user_id'],))
        total_secrets = cur.fetchone()['cnt']
        total_users = None
        total_logs = None
        cur.execute("SELECT COUNT(*) AS cnt FROM secrets WHERE owner_id = %s AND status = 'archived'", (session['user_id'],))
        archived = cur.fetchone()['cnt']

    cur.execute(
        "SELECT al.*, u.full_name FROM audit_logs al LEFT JOIN users u ON al.user_id = u.id ORDER BY al.created_at DESC LIMIT 5"
    )
    recent_logs = cur.fetchall()

    return render_template('dashboard.html',
                           total_secrets=total_secrets,
                           total_users=total_users,
                           total_logs=total_logs,
                           archived=archived,
                           recent_logs=recent_logs)


# ===================== SECRETS =====================

@app.route('/secrets')
@login_required
def secrets_list():
    db = get_db()
    cur = db.cursor()
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    status_filter = request.args.get('status', 'active').strip()

    query = "SELECT s.*, u.full_name AS owner_name FROM secrets s LEFT JOIN users u ON s.owner_id = u.id WHERE 1=1"
    params = []

    if session['role'] != 'admin':
        query += " AND s.owner_id = %s"
        params.append(session['user_id'])

    if search:
        query += " AND s.title ILIKE %s"
        params.append(f'%{search}%')

    if category:
        query += " AND s.category = %s"
        params.append(category)

    if status_filter:
        query += " AND s.status = %s"
        params.append(status_filter)

    query += " ORDER BY s.created_at DESC"
    cur.execute(query, params)
    secrets = cur.fetchall()

    return render_template('secrets_list.html', secrets=secrets, search=search,
                           category=category, status_filter=status_filter)


@app.route('/secrets/new', methods=['GET', 'POST'])
@login_required
def secret_create():
    if session['role'] == 'guest':
        flash('Guests cannot create secrets.', 'danger')
        return redirect(url_for('secrets_list'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        secret_value = request.form.get('secret_value', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()

        errors = []
        if not title:
            errors.append('Title is required.')
        if len(title) > 120:
            errors.append('Title must be under 120 characters.')
        if not secret_value:
            errors.append('Secret value is required.')
        if not category:
            errors.append('Category is required.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('secret_form.html', action='Create', data=request.form)

        encrypted = xor_encrypt(secret_value)
        db = get_db()
        cur = db.cursor()
        cur.execute(
            "INSERT INTO secrets (title, encrypted_value, category, description, owner_id, status) VALUES (%s, %s, %s, %s, %s, 'active') RETURNING id",
            (title, encrypted, category, description, session['user_id'])
        )
        new_id = cur.fetchone()['id']
        db.commit()
        log_action('CREATE', 'secrets', new_id)
        flash('Secret created successfully.', 'success')
        return redirect(url_for('secrets_list'))

    return render_template('secret_form.html', action='Create', data={})


@app.route('/secrets/<int:secret_id>')
@login_required
def secret_detail(secret_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT s.*, u.full_name AS owner_name FROM secrets s LEFT JOIN users u ON s.owner_id = u.id WHERE s.id = %s", (secret_id,))
    secret = cur.fetchone()

    if not secret:
        flash('Secret not found.', 'danger')
        return redirect(url_for('secrets_list'))

    if session['role'] != 'admin' and secret['owner_id'] != session['user_id']:
        flash('Access denied.', 'danger')
        return redirect(url_for('secrets_list'))

    decrypted = xor_decrypt(secret['encrypted_value'])
    log_action('VIEW', 'secrets', secret_id)
    return render_template('secret_detail.html', secret=secret, decrypted=decrypted)


@app.route('/secrets/<int:secret_id>/edit', methods=['GET', 'POST'])
@login_required
def secret_edit(secret_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM secrets WHERE id = %s", (secret_id,))
    secret = cur.fetchone()

    if not secret:
        flash('Secret not found.', 'danger')
        return redirect(url_for('secrets_list'))

    if session['role'] != 'admin' and secret['owner_id'] != session['user_id']:
        flash('Access denied.', 'danger')
        return redirect(url_for('secrets_list'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        secret_value = request.form.get('secret_value', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()

        errors = []
        if not title:
            errors.append('Title is required.')
        if len(title) > 120:
            errors.append('Title must be under 120 characters.')
        if not category:
            errors.append('Category is required.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('secret_form.html', action='Edit', data=request.form, secret=secret)

        if secret_value:
            encrypted = xor_encrypt(secret_value)
        else:
            encrypted = secret['encrypted_value']

        cur.execute(
            "UPDATE secrets SET title=%s, encrypted_value=%s, category=%s, description=%s, updated_at=NOW() WHERE id=%s",
            (title, encrypted, category, description, secret_id)
        )
        db.commit()
        log_action('EDIT', 'secrets', secret_id)
        flash('Secret updated.', 'success')
        return redirect(url_for('secret_detail', secret_id=secret_id))

    return render_template('secret_form.html', action='Edit', data=secret, secret=secret)


@app.route('/secrets/<int:secret_id>/archive', methods=['POST'])
@login_required
def secret_archive(secret_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM secrets WHERE id = %s", (secret_id,))
    secret = cur.fetchone()

    if not secret:
        flash('Secret not found.', 'danger')
        return redirect(url_for('secrets_list'))

    if session['role'] != 'admin' and secret['owner_id'] != session['user_id']:
        flash('Access denied.', 'danger')
        return redirect(url_for('secrets_list'))

    cur.execute("UPDATE secrets SET status='archived', updated_at=NOW() WHERE id=%s", (secret_id,))
    db.commit()
    log_action('ARCHIVE', 'secrets', secret_id)
    flash('Secret archived.', 'info')
    return redirect(url_for('secrets_list'))


@app.route('/secrets/<int:secret_id>/delete', methods=['POST'])
@login_required
@admin_required
def secret_delete(secret_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM secrets WHERE id = %s", (secret_id,))
    db.commit()
    log_action('DELETE', 'secrets', secret_id)
    flash('Secret permanently deleted.', 'warning')
    return redirect(url_for('secrets_list'))


# ===================== ADMIN =====================

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = cur.fetchall()
    return render_template('admin_users.html', users=users)


@app.route('/admin/users/new', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_user_create():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', '').strip()

        errors = []
        if not full_name:
            errors.append('Full name is required.')
        if not email or '@' not in email:
            errors.append('Valid email is required.')
        if not password or len(password) < 4:
            errors.append('Password must be at least 4 characters.')
        if role not in ('admin', 'user', 'guest'):
            errors.append('Role must be admin, user, or guest.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin_user_form.html', action='Create', data=request.form)

        db = get_db()
        cur = db.cursor()
        try:
            cur.execute(
                "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                (full_name, email, xor_encrypt(password), role)
            )
            db.commit()
            log_action('CREATE_USER', 'users')
            flash('User created.', 'success')
            return redirect(url_for('admin_users'))
        except psycopg2.errors.UniqueViolation:
            db.rollback()
            flash('Email already exists.', 'danger')

    return render_template('admin_user_form.html', action='Create', data={})


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_user_delete(user_id):
    if user_id == session['user_id']:
        flash('Cannot delete your own account.', 'danger')
        return redirect(url_for('admin_users'))
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
    db.commit()
    log_action('DELETE_USER', 'users', user_id)
    flash('User deleted.', 'warning')
    return redirect(url_for('admin_users'))


@app.route('/admin/audit')
@login_required
@admin_required
def admin_audit():
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "SELECT al.*, u.full_name FROM audit_logs al LEFT JOIN users u ON al.user_id = u.id ORDER BY al.created_at DESC LIMIT 100"
    )
    logs = cur.fetchall()
    return render_template('admin_audit.html', logs=logs)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

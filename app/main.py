# app/main.py

import os
import subprocess
import base64
from datetime import datetime

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for
)
from flask_login import (
    LoginManager,
    UserMixin,
    login_required,
    login_user,
    logout_user,
    current_user
)
from flask_cors import CORS

# -----------------------------------------------------------------------------
# App & CORS Setup
# -----------------------------------------------------------------------------
app = Flask(
    __name__,
    static_folder='static',
    template_folder='templates'
)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'super-secret-key')
CORS(app)

# -----------------------------------------------------------------------------
# Flask-Login Setup
# -----------------------------------------------------------------------------
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

# Simple in-memory User class; replace/load from your user store as needed
class User(UserMixin):
    def __init__(self, user_id):
        self.id = user_id

@login_manager.user_loader
def load_user(user_id):
    # TODO: Replace this with real user lookup (database, file, etc.)
    return User(user_id)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        # TODO: Replace with real authentication
        if username == 'admin' and password == 'password':
            user = User(username)
            login_user(user)
            next_page = request.args.get('next') or url_for('index')
            return redirect(next_page)
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# -----------------------------------------------------------------------------
# UI Route
# -----------------------------------------------------------------------------
@app.route('/')
@login_required
def index():
    return render_template('index.html')

# -----------------------------------------------------------------------------
# API: List Snapshots
# -----------------------------------------------------------------------------
@app.route('/api/snapshots', methods=['GET'])
@login_required
def api_snapshots():
    base_dir = 'snapshots'
    if not os.path.isdir(base_dir):
        os.makedirs(base_dir, exist_ok=True)

    snaps = sorted([
        name for name in os.listdir(base_dir)
        if os.path.isdir(os.path.join(base_dir, name))
    ])
    return jsonify({'snapshots': snaps}), 200

# -----------------------------------------------------------------------------
# API: Create Backup
# -----------------------------------------------------------------------------
@app.route('/api/backup', methods=['POST'])
@login_required
def api_backup():
    data = request.get_json(force=True)
    source = data.get('source')
    if not source:
        return jsonify({'error': 'Missing "source" parameter'}), 400

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    snap_name = f'snapshot_{timestamp}'
    dest_dir = os.path.join('snapshots', snap_name)
    os.makedirs(dest_dir, exist_ok=True)

    cmd = ['rdiff-backup', source, dest_dir]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        return jsonify({
            'error': 'Backup failed',
            'stderr': result.stderr.decode()
        }), 500

    return jsonify({'snapshot': snap_name}), 200

# -----------------------------------------------------------------------------
# API: Restore Backup
# -----------------------------------------------------------------------------
@app.route('/api/restore', methods=['POST'])
@login_required
def api_restore():
    data = request.get_json(force=True)
    snap = data.get('snapshot')
    if not snap:
        return jsonify({'error': 'Missing "snapshot" parameter'}), 400

    src_dir = os.path.join('snapshots', snap)
    if not os.path.isdir(src_dir):
        return jsonify({'error': f'Snapshot "{snap}" not found'}), 404

    restore_dir = f'restore_{snap}'
    os.makedirs(restore_dir, exist_ok=True)

    cmd = ['rdiff-backup', '-r', 'now', src_dir, restore_dir]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        return jsonify({
            'error': 'Restore failed',
            'stderr': result.stderr.decode()
        }), 500

    return jsonify({'restore_dir': restore_dir}), 200

# -----------------------------------------------------------------------------
# API: Preview Single File
# -----------------------------------------------------------------------------
@app.route('/api/preview', methods=['POST'])
@login_required
def api_preview():
    data = request.get_json(force=True)
    snap = data.get('snapshot')
    path = data.get('path')
    if not snap or path is None:
        return jsonify({'error': 'Missing "snapshot" or "path" parameter'}), 400

    preview_dir = f'restore_{snap}'
    filepath = os.path.join(preview_dir, path)
    if not os.path.isfile(filepath):
        return jsonify({'error': 'File not found', 'path': filepath}), 404

    with open(filepath, 'rb') as f:
        raw = f.read()
    b64 = base64.b64encode(raw).decode('utf-8')

    return jsonify({
        'content': b64,
        'filename': os.path.basename(path)
    }), 200

# -----------------------------------------------------------------------------
# Run Server
# -----------------------------------------------------------------------------
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000))
    )

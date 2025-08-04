import os
from flask import (
    Flask, render_template, request,
    jsonify, send_file, redirect, url_for
)
from flask_cors import CORS
from flask_login import (
    login_required, login_user,
    logout_user, current_user
)
from modules import backup_mode, job_tasks
from modules.auth import init_auth, User, USERS

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "super-secret-key")
CORS(app)
init_auth(app)

# Ensure our dirs exist
SRC = "/app/source"
BK  = "/app/backup"
RS  = "/app/restore"
JB  = "/app/jobs"
backup_mode.ensure_dirs(SRC, BK, RS, JB)

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username in USERS and USERS[username] == password:
            login_user(User(username))
            next_page = request.args.get('next') or url_for('index')
            return redirect(next_page)
        error = "Invalid credentials"
    return render_template("login.html", error=error)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    return render_template("index.html")

@app.route("/api/snapshots")
@login_required
def api_snapshots():
    snaps = backup_mode.list_snapshots(BK)
    return jsonify([
        {"id": s, "text": s.replace("T"," ").replace("Z","")}
        for s in snaps
    ])

@app.route("/api/files/<snapshot>")
@login_required
def api_files(snapshot):
    files = backup_mode.list_files_in_snapshot(BK, snapshot)
    return jsonify(files)

@app.route("/api/backup", methods=["POST"])
@login_required
def api_run_job():
    cfg = request.get_json() or {}
    try:
        out = backup_mode.backup_file(
            cfg["source"], cfg["destination"],
            options=cfg.get("options"),
            ssh_key=cfg.get("ssh_key")
        )
        return jsonify({"success": True, "output": out})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/restore", methods=["POST"])
@login_required
def api_restore():
    data = request.get_json() or {}
    files    = data.get("files", [])
    snapshot = data.get("snapshot", "now")
    try:
        restored = backup_mode.restore_files(files, BK, RS, snapshot=snapshot)
        return jsonify({"success": True, "restored": restored})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/preview", methods=["POST"])
@login_required
def api_preview():
    data     = request.get_json() or {}
    snap     = data.get("snapshot")
    filename = data.get("filename")
    filepath = os.path.join(f"restore_{snap}", filename)
    content  = backup_mode.preview_file(RS, filepath)
    return jsonify({"content": content})

@app.route("/api/download")
@login_required
def api_download():
    snap     = request.args.get("snapshot")
    filename = request.args.get("file")
    full     = os.path.join(RS, f"restore_{snap}", filename)
    if os.path.exists(full):
        return send_file(full, as_attachment=True)
    return "Not found", 404

@app.route("/api/jobs", methods=["GET"])
@login_required
def api_jobs():
    return jsonify(job_tasks.list_jobs())

@app.route("/api/jobs", methods=["POST"])
@login_required
def api_create_job():
    cfg = request.get_json() or {}
    job = job_tasks.create_job(cfg)
    return jsonify(job), 201

@app.route("/api/jobs/<job_id>", methods=["DELETE"])
@login_required
def api_delete_job(job_id):
    try:
        job_tasks.delete_job(job_id)
        return "", 204
    except Exception as e:
        return jsonify({"error": str(e)}), 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

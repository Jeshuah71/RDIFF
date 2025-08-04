import os
import subprocess

class BackupError(Exception):
    """Exception raised when a backup or restore fails."""
    pass

def ensure_dirs(*dirs):
    """Create directories if they don’t already exist."""
    for d in dirs:
        if not d:
            continue
        os.makedirs(d, exist_ok=True)

def backup(source: str, destination: str, options: list = None, ssh_key: str = None) -> str:
    """
    Perform a backup with rdiff-backup.
    source/destination may be local paths or remote (user@host::/path).
    ssh_key: optional path to private key for SSH access.
    Returns rdiff-backup stdout on success.
    """
    # Only ensure local destination directories
    if "::" not in destination:
        ensure_dirs(destination)

    cmd = ["rdiff-backup"]
    if ssh_key:
        # Tell rdiff-backup how to call ssh when talking to a remote endpoint
        cmd += [
            "--ssh-command",
            f"ssh -i {ssh_key} -o StrictHostKeyChecking=no"
        ]
    if options:
        cmd += options
    cmd += [source, destination]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise BackupError(f"Backup failed: {proc.stderr.strip()}")
    return proc.stdout.strip()

def list_snapshots(backup_dir: str) -> list:
    """
    Return a sorted list of all snapshot timestamps found under
    backup_dir/rdiff-backup-data/*.snapshot
    """
    snaps = []
    base = os.path.join(backup_dir, "rdiff-backup-data")
    if not os.path.isdir(base):
        return snaps
    for fn in os.listdir(base):
        if fn.endswith(".snapshot"):
            snaps.append(fn[:-9])  # strip off ".snapshot"
    return sorted(snaps)

def list_files_in_snapshot(backup_dir: str, snapshot: str) -> list:
    """
    Given a snapshot name (timestamp), walk the restored folder
    backup_dir/<snapshot> and list all file paths relative to that root.
    """
    snap_dir = os.path.join(backup_dir, snapshot)
    files = []
    for root, _, filenames in os.walk(snap_dir):
        for fn in filenames:
            rel = os.path.relpath(os.path.join(root, fn), snap_dir)
            files.append(rel)
    return sorted(files)

def restore(files: list, backup_dir: str, restore_dir: str, snapshot: str = "now") -> list:
    """
    Restore each file in `files` from backup_dir at given snapshot.
    Restored files land under restore_dir/restore_<snapshot>.
    Returns list of restored relative paths.
    """
    folder = f"restore_{snapshot.replace(':','_')}"
    dest_root = os.path.join(restore_dir, folder)
    ensure_dirs(dest_root)

    restored = []
    for fn in files:
        # Full path in backup tree
        src = os.path.join(backup_dir, fn)
        cmd = [
            "rdiff-backup",
            "--force", "-r", snapshot,
            src, dest_root
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise BackupError(f"Restore failed for {fn}: {proc.stderr.strip()}")
        restored.append(os.path.join(folder, fn))
    return restored

def preview(restore_dir: str, filepath: str, max_bytes: int = 100_000) -> str:
    """
    Read up to max_bytes from a restored file (for preview in UI).
    """
    full = os.path.join(restore_dir, filepath)
    try:
        with open(full, "r", encoding="utf-8", errors="ignore") as f:
            return f.read(max_bytes)
    except Exception:
        return "(Cannot preview this file.)"

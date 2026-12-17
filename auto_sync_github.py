"""Watch this repository for changes and automatically commit & push to GitHub."""

from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import time

REPO_DIR = Path(__file__).resolve().parent
POLL_INTERVAL_SEC = 3
DEBOUNCE_SEC = 5

FALLBACK_GIT_PATHS = [
    r"C:\Users\vaibh\AppData\Local\GitHubDesktop\app-4.0.0\resources\app\git\cmd\git.exe",
    r"C:\Users\vaibh\AppData\Local\GitHubDesktop\app-3.7.2\resources\app\git\cmd\git.exe",
    r"C:\Program Files\Git\cmd\git.exe",
]


def find_git() -> str:
    git_bin = shutil.which("git")
    if git_bin:
        return git_bin
    for candidate in FALLBACK_GIT_PATHS:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("Could not locate git.exe")


def run_git(git_bin: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [git_bin, *args],
        cwd=REPO_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def get_status_lines(git_bin: str) -> list[str]:
    res = run_git(git_bin, "status", "--porcelain")
    if res.returncode != 0:
        return []
    return [line for line in res.stdout.splitlines() if line.strip()]


def sync_changes(git_bin: str, changed_lines: list[str]) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    files = [line[3:].strip() for line in changed_lines[:4]]
    summary = ", ".join(files)
    if len(changed_lines) > 4:
        summary += f" (+{len(changed_lines) - 4} more)"

    add_res = run_git(git_bin, "add", "-A")
    if add_res.returncode != 0:
        print(f"[{ts}] git add failed: {add_res.stderr.strip()}", flush=True)
        return

    msg = f"Auto-sync: {summary} ({ts})"
    commit_res = run_git(git_bin, "commit", "-m", msg)
    if commit_res.returncode != 0:
        # Nothing to commit or transient lock
        out = (commit_res.stdout + commit_res.stderr).strip()
        if "nothing to commit" not in out.lower():
            print(f"[{ts}] git commit skipped: {out}", flush=True)
        return

    push_res = run_git(git_bin, "push", "origin", "main")
    if push_res.returncode != 0:
        pull_res = run_git(git_bin, "pull", "--rebase", "--autostash", "origin", "main")
        if pull_res.returncode == 0:
            push_res = run_git(git_bin, "push", "origin", "main")
        else:
            print(f"[{ts}] git pull --rebase failed: {pull_res.stderr.strip()}", flush=True)
            return

    if push_res.returncode == 0:
        print(f"[{ts}] Synced to GitHub -> {msg}", flush=True)
    else:
        print(f"[{ts}] git push failed: {push_res.stderr.strip()}", flush=True)


def main() -> None:
    git_bin = find_git()
    print(f"Watching {REPO_DIR} for changes (using {git_bin})...", flush=True)

    last_snapshot: list[str] = []
    change_detected_at: float | None = None

    while True:
        try:
            current = get_status_lines(git_bin)
            if current:
                if current != last_snapshot:
                    last_snapshot = current
                    change_detected_at = time.monotonic()
                elif change_detected_at is not None and (time.monotonic() - change_detected_at) >= DEBOUNCE_SEC:
                    sync_changes(git_bin, current)
                    last_snapshot = []
                    change_detected_at = None
            else:
                last_snapshot = []
                change_detected_at = None
        except Exception as exc:
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{ts}] Watcher error: {exc}", flush=True)

        time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    main()

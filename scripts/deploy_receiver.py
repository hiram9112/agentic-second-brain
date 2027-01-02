"""Receive, validate, and apply a Second Brain deployment."""

import fcntl
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_PACKAGE_SIZE = 2 * 1024 * 1024

WORKSPACE = Path("/home/ubuntu/.openclaw/workspace-second-brain")
BACKUP_ROOT = Path("/home/ubuntu/backups/agentic-second-brain")
DEPLOYMENT_ROOT = Path("/home/ubuntu/deployments/agentic-second-brain")

CONTAINER = "openclaw-openclaw-gateway-1"
CONTAINER_WORKSPACE = "/home/node/.openclaw/workspace-second-brain"

ALLOWED_FILES = {
    "AGENTS.md",
    "pyproject.toml",
    "uv.lock",
    "conventions/index-conventions.md",
    "conventions/note-conventions.md",
    "scripts/manage_attachment.py",
    "scripts/save_note.py",
    "skills/second-brain-capture/SKILL.md",
    "skills/second-brain-organise/SKILL.md",
    "skills/second-brain-organise/scripts/discard_note.py",
    "skills/second-brain-organise/scripts/finalise_inbox_note.py",
    "skills/second-brain-organise/scripts/rebuild_index.py",
    "skills/second-brain-retrieve/SKILL.md",
}

LEGACY_FILES = {
    "conventions/index-format.md",
    "conventions/note-format.md",
}


def reject_duplicates(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value

    return result


def validate_package(raw: bytes) -> tuple[str, dict[str, bytes]]:
    if len(raw) > MAX_PACKAGE_SIZE:
        raise ValueError("Package exceeds maximum size")

    package = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=reject_duplicates,
    )

    if not isinstance(package, dict) or set(package) != {"commit", "files"}:
        raise ValueError("Invalid package structure")

    commit = package["commit"]

    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Invalid commit identifier")

    files = package["files"]

    if not isinstance(files, dict) or set(files) != ALLOWED_FILES:
        raise ValueError("Missing or unauthorised deployment files")

    validated = {}

    for path, content in files.items():
        if not isinstance(content, str) or not content or "\0" in content:
            raise ValueError("Invalid file content")

        validated[path] = content.encode("utf-8")

    return commit, validated


def checked_target(workspace: Path, name: str) -> Path:
    if name not in ALLOWED_FILES | LEGACY_FILES:
        raise ValueError("Unauthorised deployment path")

    target = workspace / name

    for parent in target.parents:
        if parent == workspace:
            break

        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError(f"Invalid deployment directory: {parent}")

    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError(f"Invalid deployment file: {target}")

    return target


def write_atomic(
    target: Path,
    content: bytes,
    mode: int = 0o600,
) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)

    fd, filename = tempfile.mkstemp(dir=target.parent)
    temporary = Path(filename)

    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), mode & 0o777)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())

        os.replace(temporary, target)

    finally:
        temporary.unlink(missing_ok=True)


def restore_files(
    workspace: Path,
    backup: Path,
    names: set[str],
) -> None:
    for name in sorted(names):
        target = checked_target(workspace, name)
        original = backup / "files" / name

        if original.is_file():
            write_atomic(
                target,
                original.read_bytes(),
                stat.S_IMODE(original.stat().st_mode),
            )
        else:
            target.unlink(missing_ok=True)


def acquire_lock(lock_path: Path):
    handle = lock_path.open("a")

    try:
        fcntl.flock(
            handle,
            fcntl.LOCK_EX | fcntl.LOCK_NB,
        )

    except BlockingIOError as error:
        handle.close()
        raise RuntimeError("Another deployment is running") from error

    except BaseException:
        handle.close()
        raise

    return handle


def run_container(
    *command: str,
    environment: dict[str, str] | None = None,
) -> None:
    arguments = [
        "docker",
        "exec",
        "-w",
        CONTAINER_WORKSPACE,
    ]

    if environment:
        for key, value in environment.items():
            arguments.extend(["-e", f"{key}={value}"])

    arguments.append(CONTAINER)
    arguments.extend(command)

    subprocess.run(arguments, check=True)


def prepare_runtime() -> None:
    environment = {
        "UV_PYTHON_INSTALL_DIR": f"{CONTAINER_WORKSPACE}/.runtime/python",
        "UV_PYTHON_BIN_DIR": f"{CONTAINER_WORKSPACE}/.runtime/bin",
        "UV_CACHE_DIR": f"{CONTAINER_WORKSPACE}/.runtime/cache",
        "UV_PROJECT_ENVIRONMENT": f"{CONTAINER_WORKSPACE}/.venv",
        "UV_LINK_MODE": "copy",
    }

    print("SYNCHRONISING DEPENDENCIES", flush=True)

    run_container(
        ".runtime/bin/uv",
        "sync",
        "--locked",
        "--no-dev",
        "--python",
        "3.12",
        "--managed-python",
        "--no-python-downloads",
        "--no-build",
        "--no-install-project",
        environment=environment,
    )

    print("VALIDATING PYTHON ENVIRONMENT", flush=True)

    run_container(".venv/bin/python", "--version")

    run_container(
        ".venv/bin/python",
        "-B",
        "-c",
        "import yaml; print('PyYAML:', yaml.__version__)",
    )

    run_container("sha256sum", "--version")

    scripts = (
        "scripts/save_note.py",
        "scripts/manage_attachment.py",
        "skills/second-brain-organise/scripts/discard_note.py",
        "skills/second-brain-organise/scripts/finalise_inbox_note.py",
        "skills/second-brain-organise/scripts/rebuild_index.py",
    )

    for script in scripts:
        run_container(
            ".venv/bin/python",
            "-B",
            script,
            "--help",
        )


def deploy(
    workspace: Path,
    backup_root: Path,
    commit: str,
    files: dict[str, bytes],
    prepare_runtime,
) -> Path:
    if workspace.is_symlink() or not workspace.is_dir():
        raise ValueError("Invalid production workspace")

    if backup_root.is_symlink() or not backup_root.is_dir():
        raise ValueError("Invalid backup directory")

    if set(files) != ALLOWED_FILES:
        raise ValueError("Invalid deployment file set")

    names = set(files) | LEGACY_FILES

    targets = {name: checked_target(workspace, name) for name in names}

    venv = workspace / ".venv"

    if venv.is_symlink() or not venv.is_dir():
        raise ValueError("Existing virtual environment required")

    backup = Path(
        tempfile.mkdtemp(
            prefix=f"{commit[:12]}-",
            dir=backup_root,
        )
    )

    present = []

    for name, target in targets.items():
        if target.is_file():
            original = backup / "files" / name
            original.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, original)
            present.append(name)

    (backup / "manifest.json").write_text(
        json.dumps(
            {
                "commit": commit,
                "present": sorted(present),
                "missing": sorted(names - set(present)),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"BACKUP: {backup}", flush=True)

    previous_venv = backup / ".venv"
    venv.rename(previous_venv)

    try:
        print("UPDATING DEPLOYMENT FILES", flush=True)

        for name in sorted(set(files) - {"AGENTS.md"}):
            target = targets[name]

            mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o600

            write_atomic(target, files[name], mode)

        prepare_runtime()

        for name in sorted(LEGACY_FILES):
            targets[name].unlink(missing_ok=True)

        target = targets["AGENTS.md"]

        mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o600

        write_atomic(target, files["AGENTS.md"], mode)

        print("VERIFYING DEPLOYED FILES", flush=True)

        for name, content in files.items():
            if targets[name].read_bytes() != content:
                raise RuntimeError(f"File verification failed: {name}")

    except BaseException:
        print("DEPLOYMENT FAILED: STARTING ROLLBACK", flush=True)

        try:
            try:
                if venv.is_symlink():
                    venv.unlink()
                elif venv.is_dir():
                    shutil.rmtree(venv)
                elif venv.exists():
                    venv.unlink()

                previous_venv.rename(venv)

            finally:
                restore_files(workspace, backup, names)

        except Exception as error:
            raise RuntimeError(
                f"Rollback failed. Manual recovery required: {backup}"
            ) from error

        print("ROLLBACK COMPLETED", flush=True)
        raise

    return backup


def main() -> int:
    try:
        raw = sys.stdin.buffer.read(MAX_PACKAGE_SIZE + 1)
        commit, files = validate_package(raw)

        print(
            f"VALIDATED: {commit} ({len(files)} files)",
            flush=True,
        )

        with acquire_lock(DEPLOYMENT_ROOT / "deploy.lock"):
            backup = deploy(
                WORKSPACE,
                BACKUP_ROOT,
                commit,
                files,
                prepare_runtime,
            )

        print(f"DEPLOYMENT SUCCESSFUL: {commit}")
        print(f"RECOVERY BACKUP: {backup}")

        return 0

    except (
        ValueError,
        RuntimeError,
        OSError,
        RecursionError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

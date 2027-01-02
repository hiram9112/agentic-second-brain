"""Tests for the Second Brain deployment receiver."""

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "deploy_receiver.py"

spec = importlib.util.spec_from_file_location("deploy_receiver", SCRIPT)
receiver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receiver)

COMMIT = "a" * 40


@pytest.fixture
def files():
    return {name: f"New content: {name}".encode() for name in receiver.ALLOWED_FILES}


@pytest.fixture
def environment(tmp_path):
    workspace = tmp_path / "workspace"
    backups = tmp_path / "backups"

    workspace.mkdir()
    backups.mkdir()

    (workspace / ".venv").mkdir()
    (workspace / ".venv" / "old-runtime").write_text("original")

    (workspace / "conventions").mkdir()
    (workspace / "conventions" / "note-format.md").write_text("legacy")

    (workspace / "AGENTS.md").write_text("original instructions")
    (workspace / "USER.md").write_text("private user")
    (workspace / "SOUL.md").write_text("private personality")

    (workspace / "vault").mkdir()
    (workspace / "vault" / "Note.md").write_text("private note")

    return workspace, backups


def make_package(files, commit=COMMIT):
    return json.dumps(
        {
            "commit": commit,
            "files": {name: content.decode() for name, content in files.items()},
        }
    ).encode()


def test_valid_package(files):
    commit, validated = receiver.validate_package(make_package(files))

    assert commit == COMMIT
    assert validated == files


@pytest.mark.parametrize(
    "name",
    [
        "USER.md",
        "SOUL.md",
        "IDENTITY.md",
        "vault/index.md",
        "../AGENTS.md",
        "/etc/passwd",
    ],
)
def test_reject_unauthorised_file(files, name):
    files[name] = b"unauthorised"

    with pytest.raises(ValueError):
        receiver.validate_package(make_package(files))


def test_reject_missing_file(files):
    del files["uv.lock"]

    with pytest.raises(ValueError):
        receiver.validate_package(make_package(files))


def test_reject_invalid_commit(files):
    with pytest.raises(ValueError):
        receiver.validate_package(make_package(files, commit="main"))


def test_reject_duplicate_keys():
    with pytest.raises(ValueError):
        receiver.validate_package(b'{"commit":"first","commit":"second","files":{}}')


def test_reject_oversized_package():
    content = b"x" * (receiver.MAX_PACKAGE_SIZE + 1)

    with pytest.raises(ValueError):
        receiver.validate_package(content)


def test_successful_deployment(environment, files):
    workspace, backups = environment

    def prepare():
        assert (workspace / "AGENTS.md").read_text() == ("original instructions")

        (workspace / ".venv").mkdir()
        (workspace / ".venv" / "new-runtime").write_text("updated")

    backup = receiver.deploy(
        workspace,
        backups,
        COMMIT,
        files,
        prepare,
    )

    for name, content in files.items():
        assert (workspace / name).read_bytes() == content

    assert (workspace / ".venv" / "new-runtime").exists()
    assert (backup / ".venv" / "old-runtime").exists()

    assert not (workspace / "conventions" / "note-format.md").exists()
    assert (backup / "files" / "conventions" / "note-format.md").exists()

    assert (workspace / "USER.md").read_text() == "private user"
    assert (workspace / "SOUL.md").read_text() == "private personality"
    assert (workspace / "vault" / "Note.md").read_text() == "private note"


def test_failed_deployment_restores_previous_state(environment, files):
    workspace, backups = environment

    def prepare():
        (workspace / ".venv").mkdir()
        (workspace / ".venv" / "new-runtime").write_text("updated")

        raise RuntimeError("Simulated deployment failure")

    with pytest.raises(RuntimeError, match="Simulated deployment failure"):
        receiver.deploy(
            workspace,
            backups,
            COMMIT,
            files,
            prepare,
        )

    assert (workspace / "AGENTS.md").read_text() == "original instructions"
    assert (workspace / ".venv" / "old-runtime").exists()
    assert not (workspace / ".venv" / "new-runtime").exists()

    assert not (workspace / "scripts" / "save_note.py").exists()

    assert (workspace / "conventions" / "note-format.md").read_text() == "legacy"

    assert (workspace / "USER.md").read_text() == "private user"
    assert (workspace / "SOUL.md").read_text() == "private personality"
    assert (workspace / "vault" / "Note.md").read_text() == "private note"


def test_reject_symbolic_link(environment, files):
    workspace, backups = environment

    (workspace / "scripts").symlink_to(
        workspace / "vault",
        target_is_directory=True,
    )

    with pytest.raises(ValueError):
        receiver.deploy(
            workspace,
            backups,
            COMMIT,
            files,
            lambda: None,
        )

    assert not (workspace / "vault" / "save_note.py").exists()
    assert (workspace / ".venv" / "old-runtime").exists()
    assert not list(backups.iterdir())


def test_prevent_concurrent_deployments(tmp_path):
    lock = tmp_path / "deploy.lock"

    with (
        receiver.acquire_lock(lock),
        pytest.raises(RuntimeError, match="Another deployment"),
    ):
        receiver.acquire_lock(lock)


def test_discard_script_is_required(files):
    name = "skills/second-brain-organise/scripts/discard_note.py"

    assert name in receiver.ALLOWED_FILES

    del files[name]

    with pytest.raises(ValueError):
        receiver.validate_package(make_package(files))


def test_runtime_checks_discard_script(monkeypatch):
    commands = []

    def record_command(*command, **kwargs):
        commands.append(command)

    monkeypatch.setattr(receiver, "run_container", record_command)

    receiver.prepare_runtime()

    assert (
        ".venv/bin/python",
        "-B",
        "skills/second-brain-organise/scripts/discard_note.py",
        "--help",
    ) in commands

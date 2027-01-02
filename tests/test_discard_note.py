import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "agents/second-brain/skills/second-brain-organise"
    / "scripts/discard_note.py"
)

spec = importlib.util.spec_from_file_location("discard_note", SCRIPT)
discarder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discarder)

SOURCE = "00 - Inbox/ExampleNote.md"
DESTINATION = "trash/ExampleNote.md"
CONTENT = b"---\ntitle: Example\n---\n\n# Example\n\nOriginal text.\n"
DIGEST = hashlib.sha256(CONTENT).hexdigest()


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()

    for name in discarder.notes.PARA_DIRECTORIES:
        (root / name).mkdir()

    (root / "attachments").mkdir()
    return root


def write_note(vault, source=SOURCE, content=CONTENT):
    path = vault / source
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


@pytest.mark.parametrize(
    "source",
    [
        SOURCE,
        "01 - Projects/Topic/ExampleNote.md",
        "02 - Areas/Topic/ExampleNote.md",
        "03 - Resources/Topic/ExampleNote.md",
        "04 - Archives/Topic/ExampleNote.md",
    ],
)
def test_discard_preserves_content_and_unrelated_files(vault, source):
    original = write_note(vault, source)
    unrelated = write_note(vault, "00 - Inbox/UnrelatedNote.md")
    attachment = vault / "attachments" / "Example.pdf"
    attachment.write_bytes(b"Attachment")
    index = vault / "index.md"
    index.write_text("Existing index", encoding="utf-8")

    result = discarder.discard_note(vault, source, DESTINATION)

    target = vault / result["recovery_path"]
    assert result["success"] is True
    assert result["status"] == "discarded"
    assert result["source"] == source
    assert result["sha256"] == DIGEST
    assert target.parent == vault / "trash"
    assert target.name == original.name
    assert target.read_bytes() == CONTENT
    assert not original.exists()
    assert original.parent.is_dir()
    assert unrelated.read_bytes() == CONTENT
    assert attachment.read_bytes() == b"Attachment"
    assert index.read_text(encoding="utf-8") == "Existing index"


def test_repeated_discard_preserves_previous_version(vault):
    write_note(vault)
    first = discarder.discard_note(vault, SOURCE, DESTINATION)

    updated = b"Different content."
    write_note(vault, content=updated)
    second = discarder.discard_note(vault, SOURCE, DESTINATION)

    assert first["recovery_path"] == "trash/ExampleNote.md"
    assert second["recovery_path"] == "trash/ExampleNote-2.md"
    assert (vault / first["recovery_path"]).read_bytes() == CONTENT
    assert (vault / second["recovery_path"]).read_bytes() == updated
    assert not (vault / SOURCE).exists()


def test_initial_digest_failure_preserves_original(vault, monkeypatch):
    original = write_note(vault)

    def failed_digest(path):
        raise OSError("Simulated digest failure")

    monkeypatch.setattr(discarder.attachments, "sha256", failed_digest)

    with pytest.raises(OSError, match="Simulated digest failure"):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert original.read_bytes() == CONTENT
    assert not (vault / "trash").exists()


@pytest.mark.parametrize(
    "source",
    [
        "index.md",
        "attachments/Example.md",
        "trash/Example.md",
        "00 - Inbox/../index.md",
        "00 - Inbox/AGENTS.md",
        "00 - Inbox/Nested/ExampleNote.md",
        "03 - Resources/.HiddenNote.md",
        "03 - Resources/Example.pdf",
        "/tmp/ExampleNote.md",
    ],
)
def test_invalid_source_is_rejected(vault, source):
    original = write_note(vault)

    with pytest.raises(ValueError):
        discarder.discard_note(vault, source, DESTINATION)

    assert original.read_bytes() == CONTENT
    assert not (vault / "trash").exists()


def test_missing_source_is_rejected(vault):
    with pytest.raises(ValueError):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert not (vault / "trash").exists()


@pytest.mark.parametrize("kind", ["file", "parent", "trash"])
def test_symbolic_paths_are_rejected(vault, tmp_path, kind):
    outside = tmp_path / "outside"
    outside.mkdir()
    external = outside / "ExampleNote.md"
    external.write_bytes(CONTENT)
    source = SOURCE

    if kind == "file":
        (vault / SOURCE).symlink_to(external)
    elif kind == "parent":
        (vault / "03 - Resources" / "External").symlink_to(
            outside, target_is_directory=True
        )
        source = "03 - Resources/External/ExampleNote.md"
    else:
        write_note(vault)
        (vault / "trash").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError):
        discarder.discard_note(vault, source, DESTINATION)

    assert external.read_bytes() == CONTENT
    assert list(outside.iterdir()) == [external]
    assert (vault / source).read_bytes() == CONTENT


def test_copy_failure_preserves_original(vault, monkeypatch):
    original = write_note(vault)

    def failed_copy(*args):
        raise OSError("Simulated copy failure")

    monkeypatch.setattr(discarder.attachments, "copy_verified", failed_copy)

    with pytest.raises(OSError, match="Simulated copy failure"):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert original.read_bytes() == CONTENT


def test_corrupt_recovery_preserves_original(vault, monkeypatch):
    original = write_note(vault)

    def corrupt_copy(source, target):
        target.write_bytes(b"Corrupt data")
        return DIGEST, False

    monkeypatch.setattr(discarder.attachments, "copy_verified", corrupt_copy)

    with pytest.raises(OSError, match="Recovery copy verification failed"):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert original.read_bytes() == CONTENT


def test_source_changed_during_copy_is_preserved(vault, monkeypatch):
    original = write_note(vault)
    copy_verified = discarder.attachments.copy_verified

    def change_source(source, target):
        result = copy_verified(source, target)
        source.write_bytes(b"New content")
        return result

    monkeypatch.setattr(discarder.attachments, "copy_verified", change_source)

    with pytest.raises(OSError, match="Note changed during verification"):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert original.read_bytes() == b"New content"


def test_unlink_failure_preserves_both_copies(vault, monkeypatch):
    original = write_note(vault)
    unlink = Path.unlink

    def failed_unlink(path, *args, **kwargs):
        if path == original:
            raise OSError("Simulated removal failure")
        return unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", failed_unlink)

    with pytest.raises(OSError, match="Simulated removal failure"):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert original.read_bytes() == CONTENT
    copies = list((vault / "trash").glob("ExampleNote.md"))
    assert len(copies) == 1
    assert copies[0].read_bytes() == CONTENT


def test_cli_reports_success_and_error(vault, capsys):
    write_note(vault)
    args = [
        "--vault",
        str(vault),
        "--source",
        SOURCE,
        "--destination",
        DESTINATION,
    ]

    assert discarder.main(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "discarded"
    assert (vault / result["recovery_path"]).is_file()

    assert discarder.main(args) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["success"] is False
    assert result["status"] == "error"


def test_same_filename_from_different_directories(vault):
    source = "03 - Resources/Topic/ExampleNote.md"

    write_note(vault)
    write_note(vault, source)

    first = discarder.discard_note(vault, SOURCE, DESTINATION)
    second = discarder.discard_note(vault, source, DESTINATION)

    assert first["recovery_path"] == "trash/ExampleNote.md"
    assert second["recovery_path"] == "trash/ExampleNote-2.md"

    assert (vault / first["recovery_path"]).read_bytes() == CONTENT
    assert (vault / second["recovery_path"]).read_bytes() == CONTENT

    assert not (vault / SOURCE).exists()
    assert not (vault / source).exists()
    assert all(path.is_file() for path in (vault / "trash").iterdir())


def test_occupied_recovery_paths_are_not_replaced(vault, tmp_path):
    write_note(vault)

    trash = vault / "trash"
    trash.mkdir()

    link = trash / "ExampleNote.md"
    link.symlink_to(tmp_path / "missing.md")

    directory = trash / "ExampleNote-2.md"
    directory.mkdir()

    previous = trash / "ExampleNote-3.md"
    previous.write_bytes(b"Previous content")

    result = discarder.discard_note(vault, SOURCE, DESTINATION)

    assert result["recovery_path"] == "trash/ExampleNote-4.md"
    assert link.is_symlink()
    assert directory.is_dir()
    assert previous.read_bytes() == b"Previous content"
    assert (vault / result["recovery_path"]).read_bytes() == CONTENT


def test_concurrent_recovery_collision_preserves_original(vault, monkeypatch):
    original = write_note(vault)
    copy_verified = discarder.attachments.copy_verified

    def occupied_target(source, target):
        target.write_bytes(CONTENT)
        return copy_verified(source, target)

    monkeypatch.setattr(discarder.attachments, "copy_verified", occupied_target)

    with pytest.raises(OSError, match="Unexpected recovery copy"):
        discarder.discard_note(vault, SOURCE, DESTINATION)

    assert original.read_bytes() == CONTENT
    assert (vault / "trash" / "ExampleNote.md").read_bytes() == CONTENT


@pytest.mark.parametrize(
    "destination",
    [
        "03 - Resources/ExampleNote.md",
        "attachments/ExampleNote.md",
        "trash/Nested/ExampleNote.md",
        "trash/../ExampleNote.md",
        "trash/OtherNote.md",
        "/tmp/ExampleNote.md",
        "trash/ExampleNote.pdf",
        "./trash/ExampleNote.md",
    ],
)
def test_invalid_destination_is_rejected(vault, destination):
    original = write_note(vault)

    with pytest.raises(ValueError, match="Destination must"):
        discarder.discard_note(vault, SOURCE, destination)

    assert original.read_bytes() == CONTENT
    assert not (vault / "trash").exists()


def test_cli_requires_explicit_destination(vault):
    original = write_note(vault)

    with pytest.raises(SystemExit) as error:
        discarder.main(
            [
                "--vault",
                str(vault),
                "--source",
                SOURCE,
            ]
        )

    assert error.value.code == 2
    assert original.read_bytes() == CONTENT
    assert not (vault / "trash").exists()

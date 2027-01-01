import importlib.util
import io
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "agents/second-brain/scripts/save_note.py"
)
spec = importlib.util.spec_from_file_location("save_note", SCRIPT)
saver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(saver)

INBOX_NOTE = "00 - Inbox/ExampleNote.md"


def note(
    title="Example note",
    body="Original content.",
    created="2020-01-02",
    updated="2020-01-02",
):
    return (
        f'---\ntitle: "{title}"\ncreated: {created}\nupdated: {updated}\n'
        f"tags: []\nsources: []\n---\n\n# {title}\n\n## Summary\n\n{body}\n"
    )


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()
    for name in saver.PARA_DIRECTORIES:
        (root / name).mkdir()
    (root / "03 - Resources" / "Design").mkdir()
    (root / "attachments").mkdir()
    return root


def invoke(vault, monkeypatch, capsys, text, mode="create", destination=INBOX_NOTE):
    monkeypatch.setattr("sys.stdin", io.StringIO(text))
    code = saver.main(
        ["--vault", str(vault), "--mode", mode, "--destination", destination]
    )
    result = json.loads(capsys.readouterr().out)
    return code, result


def test_create_note(vault, monkeypatch, capsys):
    code, result = invoke(vault, monkeypatch, capsys, note())
    assert code == 0
    assert result == {"success": True, "status": "created", "path": INBOX_NOTE}
    metadata, body = saver.parse_note((vault / INBOX_NOTE).read_text(encoding="utf-8"))
    assert metadata["created"] == date(2020, 1, 2)
    assert metadata["updated"] == date.today()
    assert "Original content." in body


def test_create_permanent_note_with_historical_creation_date(vault):
    destination = "03 - Resources/Design/DesignExampleNote.md"
    assert saver.save_note(vault, "create", destination, note()) == "created"
    assert saver.parse_note((vault / destination).read_text(encoding="utf-8"))[0][
        "created"
    ] == date(2020, 1, 2)


def test_create_rejects_existing_note(vault, monkeypatch, capsys):
    target = vault / INBOX_NOTE
    target.write_text(note(), encoding="utf-8")
    original = target.read_bytes()
    code, result = invoke(vault, monkeypatch, capsys, note(body="Different content."))
    assert code == 2
    assert result["status"] == "error"
    assert target.read_bytes() == original


def test_update_preserves_creation_date_and_permissions(vault, monkeypatch, capsys):
    target = vault / INBOX_NOTE
    target.write_text(note(), encoding="utf-8")
    target.chmod(0o640)
    code, result = invoke(
        vault, monkeypatch, capsys, note(body="Updated content."), mode="update"
    )
    assert code == 0
    assert result["status"] == "updated"
    metadata, body = saver.parse_note(target.read_text(encoding="utf-8"))
    assert metadata["created"] == date(2020, 1, 2)
    assert metadata["updated"] == date.today()
    assert "Updated content." in body
    assert target.stat().st_mode & 0o777 == 0o640


def test_update_rejects_changed_creation_date(vault, monkeypatch, capsys):
    target = vault / INBOX_NOTE
    target.write_text(note(), encoding="utf-8")
    original = target.read_bytes()
    code, result = invoke(
        vault, monkeypatch, capsys, note(created="2020-01-01"), mode="update"
    )
    assert code == 2
    assert result["status"] == "error"
    assert target.read_bytes() == original


def test_update_missing_note_does_not_create_it(vault, monkeypatch, capsys):
    code, result = invoke(vault, monkeypatch, capsys, note(), mode="update")
    assert code == 2
    assert result["status"] == "error"
    assert not (vault / INBOX_NOTE).exists()


def test_update_unchanged_note_does_not_write(vault, monkeypatch, capsys):
    target = vault / INBOX_NOTE
    target.write_text(note(), encoding="utf-8")
    original = target.read_bytes()

    def unexpected_write(*args, **kwargs):
        pytest.fail("An unchanged note must not be rewritten")

    monkeypatch.setattr(saver, "write_atomically", unexpected_write)
    changed_date = note(updated=date.today().isoformat())
    code, result = invoke(vault, monkeypatch, capsys, changed_date, mode="update")
    assert code == 0
    assert result["status"] == "unchanged"
    assert target.read_bytes() == original


@pytest.mark.parametrize(
    "text",
    [
        "No front matter",
        "---\ntitle: Broken\n",
        note().replace("tags: []", "tags: ["),
        note().replace("sources: []\n", ""),
        note().replace("tags: []", "tags: invalid"),
        note().replace("tags: []", "tags: [42]"),
        note().replace("sources: []", "sources: [null]"),
        note().replace("tags: []", "tags: []\ntags: [duplicate]"),
        note().replace("# Example note", "# Different title"),
        note(body=""),
        note(created="2020-02-31"),
        note(created="2020-01-03"),
        note(updated="9999-12-31"),
    ],
)
def test_invalid_note_is_rejected(vault, monkeypatch, capsys, text):
    code, result = invoke(vault, monkeypatch, capsys, text)
    assert code == 2
    assert result["status"] == "error"
    assert not (vault / INBOX_NOTE).exists()


@pytest.mark.parametrize(
    "destination",
    [
        "/tmp/Outside.md",
        "../Outside.md",
        "00 - Inbox/../Outside.md",
        "attachments/ExampleNote.md",
        "ExampleNote.md",
        "03 - Resources/Missing/ExampleNote.md",
        "00 - Inbox/Example Note.md",
        "00 - Inbox/exampleNote.md",
        "00 - Inbox/Example-Note.md",
        "00 - Inbox/AGENTS.md",
        "00 - Inbox/ExampleNote.txt",
    ],
)
def test_invalid_destination_is_rejected(vault, monkeypatch, capsys, destination):
    code, result = invoke(vault, monkeypatch, capsys, note(), destination=destination)
    assert code == 2
    assert result["status"] == "error"
    assert not list(vault.rglob("*.md"))
    assert not (vault / "03 - Resources/Missing").exists()


def test_unicode_filename_and_localised_headings(vault):
    destination = "00 - Inbox/ArquitecturaHexagonal.md"
    text = note(title="Arquitectura hexagonal", body="Contenido de ejemplo.")
    text = text.replace("## Summary", "## Resumen")
    assert saver.save_note(vault, "create", destination, text) == "created"
    assert "Contenido de ejemplo." in (vault / destination).read_text(encoding="utf-8")
    assert saver.save_note(vault, "create", "00 - Inbox/知识笔记.md", text) == "created"


def test_symbolic_destination_is_rejected(vault, tmp_path, monkeypatch, capsys):
    outside = tmp_path / "Outside.md"
    outside.write_text("Outside vault", encoding="utf-8")
    (vault / INBOX_NOTE).symlink_to(outside)
    code, result = invoke(vault, monkeypatch, capsys, note(), mode="update")
    assert code == 2
    assert result["status"] == "error"
    assert outside.read_text(encoding="utf-8") == "Outside vault"


def test_symbolic_parent_is_rejected(vault, tmp_path, monkeypatch, capsys):
    outside = tmp_path / "outside"
    outside.mkdir()
    (vault / "03 - Resources" / "Link").symlink_to(outside, target_is_directory=True)
    code, result = invoke(
        vault,
        monkeypatch,
        capsys,
        note(),
        destination="03 - Resources/Link/ExampleNote.md",
    )
    assert code == 2
    assert result["status"] == "error"
    assert not list(outside.iterdir())


def test_update_invalid_existing_note_is_rejected(vault, monkeypatch, capsys):
    target = vault / INBOX_NOTE
    target.write_text("Invalid existing note", encoding="utf-8")
    code, result = invoke(vault, monkeypatch, capsys, note(), mode="update")
    assert code == 2
    assert result["status"] == "error"
    assert target.read_text(encoding="utf-8") == "Invalid existing note"


@pytest.mark.parametrize("mode, method", [("create", "link"), ("update", "replace")])
def test_failed_write_preserves_previous_state(
    vault, monkeypatch, capsys, mode, method
):
    target = vault / INBOX_NOTE
    if mode == "update":
        target.write_text(note(), encoding="utf-8")

    def failed_write(*args):
        raise OSError("Simulated write failure")

    monkeypatch.setattr(saver.os, method, failed_write)
    code, result = invoke(
        vault, monkeypatch, capsys, note(body="New content."), mode=mode
    )
    assert code == 2
    assert result["status"] == "error"
    if mode == "update":
        assert target.read_text(encoding="utf-8") == note()
    else:
        assert not target.exists()
    assert not list(target.parent.glob(".note-*"))


def test_cli_reads_markdown_from_standard_input(vault):
    process = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--vault",
            str(vault),
            "--mode",
            "create",
            "--destination",
            INBOX_NOTE,
        ],
        input=note(),
        text=True,
        capture_output=True,
        check=False,
    )
    assert process.returncode == 0
    assert json.loads(process.stdout)["status"] == "created"
    assert (vault / INBOX_NOTE).is_file()


@pytest.mark.parametrize(
    "mode, body, expected_status",
    [
        ("create", "Original content.", "created"),
        ("update", "Updated content.", "updated"),
        ("update", "Original content.", "unchanged"),
    ],
)
def test_cli_reads_input_file(vault, mode, body, expected_status):
    target = vault / INBOX_NOTE
    if mode == "update":
        target.write_text(note(), encoding="utf-8")

    draft = vault.parent / ".note-draft-test.md"
    draft.write_text(note(body=body), encoding="utf-8")

    process = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--vault",
            str(vault),
            "--mode",
            mode,
            "--destination",
            INBOX_NOTE,
            "--input-file",
            draft.name,
        ],
        stdin=subprocess.DEVNULL,
        text=True,
        capture_output=True,
        check=False,
    )

    assert process.returncode == 0
    assert json.loads(process.stdout)["status"] == expected_status
    assert body in target.read_text(encoding="utf-8")
    assert not draft.exists()


def test_invalid_input_file_is_preserved(vault, capsys):
    draft = vault.parent / ".note-draft-invalid.md"
    draft.write_text("Invalid note", encoding="utf-8")

    code = saver.main(
        [
            "--vault",
            str(vault),
            "--mode",
            "create",
            "--destination",
            INBOX_NOTE,
            "--input-file",
            draft.name,
        ]
    )

    assert code == 2
    assert json.loads(capsys.readouterr().out)["status"] == "error"
    assert draft.read_text(encoding="utf-8") == "Invalid note"
    assert not (vault / INBOX_NOTE).exists()


@pytest.mark.parametrize(
    "filename",
    ["AGENTS.md", "../Outside.md", "vault/ExampleNote.md"],
)
def test_unauthorised_input_file_is_rejected(vault, capsys, filename):
    code = saver.main(
        [
            "--vault",
            str(vault),
            "--mode",
            "create",
            "--destination",
            INBOX_NOTE,
            "--input-file",
            filename,
        ]
    )

    assert code == 2
    assert json.loads(capsys.readouterr().out)["status"] == "error"
    assert not (vault / INBOX_NOTE).exists()


def test_symbolic_input_file_is_rejected(vault, capsys):
    original = vault.parent / "Original.md"
    original.write_text(note(), encoding="utf-8")

    draft = vault.parent / ".note-draft-link.md"
    draft.symlink_to(original)

    code = saver.main(
        [
            "--vault",
            str(vault),
            "--mode",
            "create",
            "--destination",
            INBOX_NOTE,
            "--input-file",
            draft.name,
        ]
    )

    assert code == 2
    assert json.loads(capsys.readouterr().out)["status"] == "error"
    assert draft.is_symlink()
    assert original.read_text(encoding="utf-8") == note()
    assert not (vault / INBOX_NOTE).exists()


def test_draft_cleanup_failure_preserves_success(vault, monkeypatch, capsys):
    draft = vault.parent / ".note-draft-cleanup.md"
    draft.write_text(note(), encoding="utf-8")
    original_unlink = Path.unlink

    def fail_draft_unlink(path, *args, **kwargs):
        if path == draft:
            raise OSError("Simulated cleanup failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", fail_draft_unlink)

    code = saver.main(
        [
            "--vault",
            str(vault),
            "--mode",
            "create",
            "--destination",
            INBOX_NOTE,
            "--input-file",
            draft.name,
        ]
    )

    result = json.loads(capsys.readouterr().out)

    assert code == 0
    assert result["status"] == "created"
    assert "warning" in result
    assert draft.exists()
    assert (vault / INBOX_NOTE).is_file()

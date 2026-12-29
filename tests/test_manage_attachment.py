import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "agents/second-brain/scripts/manage_attachment.py"
)
spec = importlib.util.spec_from_file_location("manage_attachment", SCRIPT)
manager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manager)

PENDING = "attachments/Reference.png"
CLASSIFIED = "attachments/Resources/Reference.png"
CONTENT = b"\x89PNG\r\n\x1a\noriginal bytes"
DIGEST = hashlib.sha256(CONTENT).hexdigest()


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()
    for name in manager.PARA_DIRECTORIES:
        (root / name).mkdir()
    (root / "03 - Resources" / "Design").mkdir()
    (root / "attachments").mkdir()
    for category in manager.CATEGORIES:
        (root / "attachments" / category).mkdir()
    return root


@pytest.fixture
def pending(vault):
    source = vault / PENDING
    source.write_bytes(CONTENT)
    return source


def note(vault, body, *, name="ReferenceNote.md", area="03 - Resources/Design"):
    path = vault / area / name
    path.write_text(body, encoding="utf-8")
    return path


def invoke(vault, mode, source, capsys, category=None):
    args = ["--vault", str(vault), "--mode", mode, "--source", str(source)]
    if category is not None:
        args.extend(["--category", category])
    code = manager.main(args)
    return code, json.loads(capsys.readouterr().out)


def prepare(vault):
    return manager.manage_attachment(vault, "prepare-move", PENDING, "Resources")


def finalise(vault):
    return manager.manage_attachment(vault, "finalise-move", PENDING, "Resources")


def test_store_preserves_source_content_and_filename(vault, tmp_path, capsys):
    source = tmp_path / "Reference.png"
    source.write_bytes(CONTENT)
    code, result = invoke(vault, "store", source, capsys)
    assert code == 0
    assert result == {
        "success": True,
        "status": "stored",
        "path": PENDING,
        "sha256": DIGEST,
    }
    assert source.read_bytes() == (vault / PENDING).read_bytes() == CONTENT


def test_store_reuses_identical_file_without_rewriting(vault, pending, tmp_path):
    source = tmp_path / pending.name
    source.write_bytes(CONTENT)
    timestamp = pending.stat().st_mtime_ns
    result = manager.manage_attachment(vault, "store", str(source))
    assert result["status"] == "reused"
    assert pending.stat().st_mtime_ns == timestamp


def test_store_reuses_already_retained_classified_file(vault):
    target = vault / CLASSIFIED
    target.write_bytes(CONTENT)
    result = manager.manage_attachment(vault, "store", str(target))
    assert result["status"] == "reused"
    assert result["path"] == CLASSIFIED
    assert not (vault / PENDING).exists()


def test_store_conflict_preserves_both_files(vault, pending, tmp_path, capsys):
    source = tmp_path / pending.name
    source.write_bytes(b"different content")
    code, result = invoke(vault, "store", source, capsys)
    assert code == 2
    assert result["status"] == "error"
    assert source.read_bytes() == b"different content"
    assert pending.read_bytes() == CONTENT


def test_store_rejects_vault_note_as_attachment(vault):
    source = note(vault, "# Original note")
    with pytest.raises(ValueError):
        manager.manage_attachment(vault, "store", str(source))
    assert not (vault / "attachments" / source.name).exists()


@pytest.mark.parametrize("filename", [".hidden.png", "A#B.png", "A|B.png", "A[B].png"])
def test_store_rejects_ambiguous_filename(vault, tmp_path, filename):
    source = tmp_path / filename
    source.write_bytes(CONTENT)
    with pytest.raises(ValueError):
        manager.manage_attachment(vault, "store", str(source))


def test_store_supports_unicode_and_spaces(vault, tmp_path):
    source = tmp_path / "Referencia gráfica 1.png"
    source.write_bytes(CONTENT)
    result = manager.manage_attachment(vault, "store", str(source))
    assert result["path"] == "attachments/Referencia gráfica 1.png"
    assert (vault / result["path"]).read_bytes() == CONTENT


def test_store_does_not_create_attachment_directory(vault, tmp_path):
    for category in manager.CATEGORIES:
        (vault / "attachments" / category).rmdir()
    (vault / "attachments").rmdir()
    source = tmp_path / "Reference.png"
    source.write_bytes(CONTENT)
    with pytest.raises(ValueError):
        manager.manage_attachment(vault, "store", str(source))
    assert not (vault / "attachments").exists()


def test_prepare_move_copies_without_deleting_source(vault, pending):
    result = prepare(vault)
    assert result["status"] == "prepared"
    assert result["path"] == CLASSIFIED
    assert result["sha256"] == DIGEST
    assert pending.read_bytes() == (vault / CLASSIFIED).read_bytes() == CONTENT


def test_prepare_move_reuses_identical_destination(vault, pending):
    target = vault / CLASSIFIED
    target.write_bytes(CONTENT)
    timestamp = target.stat().st_mtime_ns
    assert prepare(vault)["status"] == "prepared"
    assert target.stat().st_mtime_ns == timestamp
    assert pending.exists()


def test_prepare_move_does_not_overwrite_conflicting_destination(vault, pending):
    target = vault / CLASSIFIED
    target.write_bytes(b"unrelated")
    with pytest.raises(ValueError):
        prepare(vault)
    assert pending.read_bytes() == CONTENT
    assert target.read_bytes() == b"unrelated"


def test_prepare_move_uses_only_existing_categories(vault, pending):
    target = (vault / CLASSIFIED).parent
    target.rmdir()
    with pytest.raises(ValueError):
        prepare(vault)
    assert not target.exists()
    assert pending.exists()


@pytest.mark.parametrize(
    "source",
    [
        "../Reference.png",
        "/tmp/Reference.png",
        "attachments/../Reference.png",
        "attachments/Other/Reference.png",
        "attachments/Resources/nested/Reference.png",
        "attachments//Reference.png",
        "attachments/..",
        "03 - Resources/Reference.png",
    ],
)
def test_relocation_rejects_unauthorised_sources(vault, pending, source):
    with pytest.raises(ValueError):
        manager.manage_attachment(vault, "prepare-move", source, "Resources")
    assert pending.exists()
    assert not (vault / CLASSIFIED).exists()


def test_relocation_rejects_same_category(vault):
    (vault / CLASSIFIED).write_bytes(CONTENT)
    with pytest.raises(ValueError):
        manager.manage_attachment(vault, "prepare-move", CLASSIFIED, "Resources")


def test_relocation_between_existing_categories(vault):
    source = vault / CLASSIFIED
    source.write_bytes(CONTENT)
    target = "attachments/Archives/Reference.png"
    note(vault, f"![[{target}]]")
    manager.manage_attachment(vault, "prepare-move", CLASSIFIED, "Archives")
    assert source.exists()
    result = manager.manage_attachment(vault, "finalise-move", CLASSIFIED, "Archives")
    assert result["path"] == target
    assert not source.exists()
    assert (vault / target).read_bytes() == CONTENT


@pytest.mark.parametrize(
    "body",
    [
        f"![[{CLASSIFIED}]]",
        f"[[{CLASSIFIED}|Reference]]",
        f"---\nsources:\n  - {CLASSIFIED}\n---\n# Source note",
    ],
)
def test_finalise_move_when_verified(vault, pending, body):
    prepare(vault)
    note(vault, body)
    result = finalise(vault)
    assert result["status"] == "finalised"
    assert not pending.exists()
    assert (vault / CLASSIFIED).read_bytes() == CONTENT


def test_finalise_refuses_missing_destination(vault, pending):
    note(vault, f"![[{CLASSIFIED}]]")
    with pytest.raises(ValueError):
        finalise(vault)
    assert pending.exists()


def test_finalise_refuses_changed_destination(vault, pending):
    prepare(vault)
    note(vault, f"![[{CLASSIFIED}]]")
    (vault / CLASSIFIED).write_bytes(b"different bytes")
    with pytest.raises(ValueError):
        finalise(vault)
    assert pending.read_bytes() == CONTENT


@pytest.mark.parametrize(
    "old_reference",
    [
        f"![[{PENDING}]]",
        f"---\nsources: [{PENDING}]\n---\n# Old",
        "[[Reference.png]]",
        "[[attachments%2FReference.png]]",
        "[[REFERENCE.PNG]]",
    ],
)
def test_finalise_preserves_shared_or_ambiguous_references(
    vault, pending, old_reference
):
    prepare(vault)
    note(vault, f"![[{CLASSIFIED}]]")
    note(vault, old_reference, name="OldNote.md", area="00 - Inbox")
    with pytest.raises(ValueError, match="Original or ambiguous"):
        finalise(vault)
    assert pending.read_bytes() == (vault / CLASSIFIED).read_bytes() == CONTENT


@pytest.mark.parametrize(
    "body",
    ["No reference", f"```md\n![[{CLASSIFIED}]]\n```", f"`![[{CLASSIFIED}]]`"],
)
def test_finalise_requires_actual_destination_reference(vault, pending, body):
    prepare(vault)
    note(vault, body)
    with pytest.raises(ValueError, match="No note"):
        finalise(vault)
    assert pending.exists()


def test_finalise_fails_closed_if_note_cannot_be_read(vault, pending):
    prepare(vault)
    note(vault, f"![[{CLASSIFIED}]]")
    (vault / "00 - Inbox" / "Unreadable.md").write_bytes(b"\xff\xfe")
    with pytest.raises(ValueError):
        finalise(vault)
    assert pending.exists()


def test_finalise_fails_closed_on_missing_para_root(vault, pending):
    prepare(vault)
    note(vault, f"![[{CLASSIFIED}]]")
    (vault / "02 - Areas").rmdir()
    with pytest.raises(ValueError):
        finalise(vault)
    assert pending.exists()


def test_rejects_symbolic_source(vault, tmp_path):
    external = tmp_path / "original.png"
    external.write_bytes(CONTENT)
    link = tmp_path / "Reference.png"
    link.symlink_to(external)
    with pytest.raises(ValueError):
        manager.manage_attachment(vault, "store", str(link))
    assert not (vault / PENDING).exists()


def test_rejects_symbolic_destination(vault, pending, tmp_path):
    external = tmp_path / "original.png"
    external.write_bytes(CONTENT)
    (vault / CLASSIFIED).symlink_to(external)
    with pytest.raises(ValueError):
        prepare(vault)
    assert external.read_bytes() == CONTENT
    assert pending.exists()


def test_rejects_symbolic_category(vault, pending, tmp_path):
    target = (vault / CLASSIFIED).parent
    target.rmdir()
    target.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        prepare(vault)
    assert not (tmp_path / pending.name).exists()


def test_finalise_refuses_symbolic_para_note(vault, pending, tmp_path):
    prepare(vault)
    note(vault, f"![[{CLASSIFIED}]]")
    external = tmp_path / "External.md"
    external.write_text("# external", encoding="utf-8")
    (vault / "00 - Inbox" / "External.md").symlink_to(external)
    with pytest.raises(ValueError):
        finalise(vault)
    assert pending.exists()


def test_copy_failure_preserves_original_and_cleans_temporary(
    vault, pending, monkeypatch
):
    def fail_copy(*args, **kwargs):
        raise OSError("simulated copy failure")

    monkeypatch.setattr(manager.shutil, "copyfileobj", fail_copy)
    with pytest.raises(OSError, match="simulated"):
        prepare(vault)
    assert pending.read_bytes() == CONTENT
    assert list((vault / CLASSIFIED).parent.iterdir()) == []


def test_cli_json_failure(vault, pending, capsys):
    code, result = invoke(vault, "finalise-move", PENDING, capsys, "Resources")
    assert code == 2
    assert result["success"] is False
    assert result["status"] == "error"
    assert pending.exists()


def test_cli_stores_file(vault, tmp_path):
    source = tmp_path / "Reference.png"
    source.write_bytes(CONTENT)
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--vault",
            str(vault),
            "--mode",
            "store",
            "--source",
            str(source),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout)["path"] == PENDING
    assert (vault / PENDING).read_bytes() == CONTENT


def test_finalise_detects_yaml_escaped_reference(vault, pending):
    prepare(vault)
    note(vault, f"![[{CLASSIFIED}]]")
    note(
        vault,
        '---\nsources: ["attachments/\\u0052eference.png"]\n---\n# Old',
        name="OldNote.md",
        area="00 - Inbox",
    )
    with pytest.raises(ValueError, match="Original or ambiguous"):
        finalise(vault)
    assert pending.exists()


@pytest.mark.parametrize(
    "body", [f"<!-- ![[{CLASSIFIED}]] -->", f"%% [[{CLASSIFIED}]] %%"]
)
def test_finalise_does_not_count_commented_destination(vault, pending, body):
    prepare(vault)
    note(vault, body)
    with pytest.raises(ValueError, match="No note"):
        finalise(vault)
    assert pending.exists()


@pytest.mark.parametrize("body", [f"\\[[{CLASSIFIED}]]", f"    [[{CLASSIFIED}]]"])
def test_finalise_does_not_count_escaped_or_indented_code_wikilink(
    vault, pending, body
):
    prepare(vault)
    note(vault, body)
    with pytest.raises(ValueError, match="No note"):
        finalise(vault)
    assert pending.exists()


@pytest.mark.parametrize(
    "old_reference",
    [
        "[[attachments/Original]]",
        "[[Original]]",
        "[[attachments/Original|Alias]]",
        "[[attachments/Original#Heading]]",
        "[Old](attachments/Original)",
        "---\nsources: [attachments/Original]\n---\n# Old",
    ],
)
def test_finalise_preserves_extensionless_markdown_references(vault, old_reference):
    source = "attachments/Original.md"
    destination = "attachments/Resources/Original.md"
    (vault / source).write_text("# Original", encoding="utf-8")
    manager.manage_attachment(vault, "prepare-move", source, "Resources")
    note(vault, f"![[{destination}]]")
    note(vault, old_reference, name="Shared.md", area="02 - Areas")

    with pytest.raises(ValueError, match="Original or ambiguous"):
        manager.manage_attachment(vault, "finalise-move", source, "Resources")

    assert (vault / source).read_bytes() == (vault / destination).read_bytes()


def test_finalise_allows_explicit_new_extensionless_reference(vault):
    source = "attachments/Original.md"
    destination = "attachments/Resources/Original.md"
    (vault / source).write_text("# Original", encoding="utf-8")
    manager.manage_attachment(vault, "prepare-move", source, "Resources")
    # The required full destination link establishes the target. An additional,
    # unambiguous extensionless link to that same destination is not an old link.
    note(vault, f"![[{destination}]]\n[[attachments/Resources/Original]]")
    result = manager.manage_attachment(vault, "finalise-move", source, "Resources")
    assert result["status"] == "finalised"
    assert not (vault / source).exists()
    assert (vault / destination).read_text(encoding="utf-8") == "# Original"

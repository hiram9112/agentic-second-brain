import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "agents/second-brain/skills/second-brain-organise"
    / "scripts/rebuild_index.py"
)

spec = importlib.util.spec_from_file_location("rebuild_index", SCRIPT)
indexer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(indexer)


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()

    for name in indexer.PARA_DIRECTORIES:
        (root / name).mkdir()

    return root


def test_empty_vault(vault):
    content, directories, notes = indexer.build_index(vault)

    assert content == (
        "# Second Brain — Index\n\n"
        "## 00 - Inbox\n\n"
        "Information awaiting processing.\n\n"
        "## 01 - Projects\n\n"
        "## 02 - Areas\n\n"
        "## 03 - Resources\n\n"
        "## 04 - Archives\n"
    )

    assert directories == 0
    assert notes == 0


def test_hierarchy_and_sorting(vault):
    resources = vault / "03 - Resources"

    (resources / "Design").mkdir()
    (resources / "Empty").mkdir()

    (resources / "Design" / "Zebra.md").touch()
    (resources / "Design" / "Alpha.md").touch()

    content, directories, notes = indexer.build_index(vault)

    assert ("- Design/\n  - Alpha\n  - Zebra\n- Empty/\n") in content

    assert directories == 2
    assert notes == 2


def test_inbox_is_excluded(vault):
    (vault / "00 - Inbox" / "PendingNote.md").touch()

    content, _, notes = indexer.build_index(vault)

    assert "PendingNote" not in content
    assert notes == 0


def test_attachments_contents_are_excluded(vault):
    attachments = vault / "attachments"
    attachments.mkdir()

    for name in ("Projects", "Areas", "Resources", "Archives"):
        (attachments / name).mkdir()

    (attachments / "PendingImage.png").touch()
    (attachments / "Resources" / "Reference.pdf").touch()
    (attachments / "Projects" / "AttachedDocument.md").touch()

    content, directories, notes = indexer.build_index(vault)

    assert content.endswith("## Auxiliary Directories\n\n- attachments/\n")
    assert "AttachedDocument" not in content
    assert "PendingImage" not in content
    assert "Reference.pdf" not in content
    assert directories == 0
    assert notes == 0


def test_hidden_and_operational_files_are_excluded(vault):
    resources = vault / "03 - Resources"

    (resources / ".HiddenNote.md").touch()
    (resources / ".obsidian").mkdir()
    (resources / "AGENTS.md").touch()
    (resources / "MEMORY.md").touch()
    (resources / "Reference.pdf").touch()
    (resources / "Example.png").touch()
    (resources / "ValidNote.md").touch()

    content, _, notes = indexer.build_index(vault)

    assert "ValidNote" in content

    for name in (
        "HiddenNote",
        ".obsidian",
        "AGENTS",
        "MEMORY",
        "Reference",
        "Example",
    ):
        assert name not in content

    assert notes == 1


def test_rebuild_updates_outdated_index(vault, capsys):
    index = vault / "index.md"
    index.write_text("Old index", encoding="utf-8")

    assert indexer.main(["--vault", str(vault)]) == 0

    result = json.loads(capsys.readouterr().out)

    assert result["status"] == "updated"
    assert index.read_text(encoding="utf-8") == indexer.build_index(vault)[0]


def test_check_does_not_write(vault, capsys):
    index = vault / "index.md"

    assert indexer.main(["--vault", str(vault), "--check"]) == 1
    assert not index.exists()

    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "outdated"

    index.write_text("Old index", encoding="utf-8")

    assert indexer.main(["--vault", str(vault), "--check"]) == 1
    assert index.read_text(encoding="utf-8") == "Old index"


def test_current_index_is_not_rewritten(vault, monkeypatch, capsys):
    index = vault / "index.md"
    index.write_text(indexer.build_index(vault)[0], encoding="utf-8")

    def unexpected_write(*args):
        pytest.fail("A current index must not be rewritten")

    monkeypatch.setattr(indexer, "write_atomically", unexpected_write)

    assert indexer.main(["--vault", str(vault)]) == 0

    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "unchanged"

    assert indexer.main(["--vault", str(vault), "--check"]) == 0

    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "valid"


def test_missing_para_directory(vault):
    missing = vault / "04 - Archives"
    missing.rmdir()

    assert indexer.main(["--vault", str(vault)]) == 2
    assert not missing.exists()
    assert not (vault / "index.md").exists()


def test_unexpected_root_directory(vault):
    unexpected = vault / "Unexpected"
    unexpected.mkdir()

    assert indexer.main(["--vault", str(vault)]) == 2
    assert unexpected.exists()
    assert not (vault / "index.md").exists()


def test_symbolic_links_are_not_followed(vault, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "ExternalNote.md").touch()

    link = vault / "03 - Resources" / "ExternalDirectory"
    link.symlink_to(outside, target_is_directory=True)

    content, _, _ = indexer.build_index(vault)

    assert "ExternalDirectory" not in content
    assert "ExternalNote" not in content


def test_symbolic_index_is_rejected(vault, tmp_path):
    external = tmp_path / "external.md"
    external.write_text("Outside vault", encoding="utf-8")

    (vault / "index.md").symlink_to(external)

    assert indexer.main(["--vault", str(vault)]) == 2
    assert external.read_text(encoding="utf-8") == "Outside vault"


def test_write_failure_preserves_previous_index(vault, monkeypatch):
    index = vault / "index.md"
    index.write_text("Previous index", encoding="utf-8")

    def failed_replace(*args):
        raise OSError("Simulated write failure")

    monkeypatch.setattr(indexer.os, "replace", failed_replace)

    assert indexer.main(["--vault", str(vault)]) == 2
    assert index.read_text(encoding="utf-8") == "Previous index"
    assert not list(vault.glob(".index-*"))


@pytest.mark.parametrize("names", [("trash",), ("attachments", "trash")])
def test_auxiliary_directories_are_listed_without_contents(vault, names):
    for name in names:
        directory = vault / name / "Nested"
        directory.mkdir(parents=True)
        (directory / "ExcludedNote.md").touch()

    content, directories, notes = indexer.build_index(vault)

    expected = "## Auxiliary Directories\n\n" + "\n".join(
        f"- {name}/" for name in names
    )
    assert content.endswith(expected + "\n")
    assert "Nested" not in content
    assert "ExcludedNote" not in content
    assert directories == 0
    assert notes == 0


@pytest.mark.parametrize("name", ["attachments", "trash"])
@pytest.mark.parametrize("kind", ["file", "symlink"])
def test_invalid_auxiliary_directory(vault, tmp_path, name, kind):
    path = vault / name

    if kind == "file":
        path.touch()
    else:
        outside = tmp_path / "outside"
        outside.mkdir()
        path.symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="Invalid auxiliary directory"):
        indexer.build_index(vault)

    assert not (vault / "index.md").exists()

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "agents/second-brain/skills/second-brain-organise/scripts/finalise_inbox_note.py"
)
spec = importlib.util.spec_from_file_location("finalise_inbox_note", SCRIPT)
finaliser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(finaliser)

SOURCE = "00 - Inbox/Example.md"
DESTINATION = "03 - Resources/Design/DesignExample.md"
ATTACHMENT = "attachments/Resources/Example.png"


def note(title="Example", body="Retained content.", sources=(), created="2020-01-02"):
    return (
        f'---\ntitle: "{title}"\ncreated: {created}\nupdated: {created}\n'
        f"tags: []\nsources: {json.dumps(list(sources), ensure_ascii=False)}\n"
        f"---\n\n# {title}\n\n## Summary\n\n{body}\n"
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()
    for name in finaliser.notes.PARA_DIRECTORIES:
        (root / name).mkdir()
    (root / "03 - Resources" / "Design").mkdir()
    (root / "attachments").mkdir()
    for category in finaliser.attachments.CATEGORIES:
        (root / "attachments" / category).mkdir()
    (root / SOURCE).write_text(note(), encoding="utf-8")
    (root / DESTINATION).write_text(note("Design example"), encoding="utf-8")
    return root


def finalise(
    vault,
    source=SOURCE,
    destination=DESTINATION,
    source_hash=None,
    destination_hash=None,
):
    return finaliser.finalise_inbox_note(
        vault,
        source,
        destination,
        source_hash if source_hash is not None else digest(vault / SOURCE),
        destination_hash
        if destination_hash is not None
        else digest(vault / DESTINATION),
    )


def test_finalise_removes_only_verified_inbox_note(vault):
    original_target = (vault / DESTINATION).read_bytes()
    other = vault / "00 - Inbox/Another.md"
    other.write_text(note("Another"), encoding="utf-8")
    index = vault / "index.md"
    index.write_text("# Index", encoding="utf-8")
    attachment = vault / ATTACHMENT
    attachment.write_bytes(b"attachment")

    result = finalise(vault)

    assert result == {
        "success": True,
        "status": "finalised",
        "source": SOURCE,
        "destination": DESTINATION,
    }
    assert not (vault / SOURCE).exists()
    assert (vault / DESTINATION).read_bytes() == original_target
    assert other.exists()
    assert index.read_text(encoding="utf-8") == "# Index"
    assert attachment.read_bytes() == b"attachment"


def test_finalise_accepts_consolidated_note_with_its_own_creation_date(vault):
    (vault / DESTINATION).write_text(
        note("Design example", created="2019-01-01"), encoding="utf-8"
    )
    assert finalise(vault)["status"] == "finalised"
    assert not (vault / SOURCE).exists()


@pytest.mark.parametrize("value", ["", "abc", "g" * 64, "a" * 65])
@pytest.mark.parametrize("argument", ["source_hash", "destination_hash"])
def test_rejects_invalid_sha256(vault, value, argument):
    with pytest.raises(ValueError, match="SHA-256"):
        finalise(vault, **{argument: value})
    assert (vault / SOURCE).exists()


@pytest.mark.parametrize("changed", [SOURCE, DESTINATION])
def test_rejects_note_modified_since_verification(vault, changed):
    source_hash = digest(vault / SOURCE)
    destination_hash = digest(vault / DESTINATION)
    path = vault / changed
    path.write_text(
        path.read_text(encoding="utf-8") + "\nNew information.\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="changed since verification"):
        finalise(vault, source_hash=source_hash, destination_hash=destination_hash)
    assert (vault / SOURCE).exists()


@pytest.mark.parametrize("changed", [SOURCE, DESTINATION])
def test_rejects_changes_during_verification(vault, changed, monkeypatch):
    original_sha256 = finaliser.attachments.sha256

    def sha256(path):
        if path == vault / changed:
            path.write_text(
                path.read_text(encoding="utf-8") + "\nChanged during checks.\n",
                encoding="utf-8",
            )
        return original_sha256(path)

    monkeypatch.setattr(finaliser.attachments, "sha256", sha256)
    with pytest.raises(ValueError, match="changed during verification"):
        finalise(vault)
    assert (vault / SOURCE).exists()


@pytest.mark.parametrize(
    "source",
    [
        DESTINATION,
        "00 - Inbox/../Example.md",
        "../Example.md",
        "/tmp/Example.md",
        "00 - Inbox/index.md",
        "00 - Inbox/Nested/Example.md",
        "attachments/Example.md",
    ],
)
def test_rejects_unauthorised_source(vault, source):
    with pytest.raises(ValueError):
        finalise(vault, source=source)
    assert (vault / SOURCE).exists()
    assert (vault / DESTINATION).exists()


@pytest.mark.parametrize(
    "destination",
    [
        SOURCE,
        "00 - Inbox/Other.md",
        "03 - Resources/../Example.md",
        "/tmp/Example.md",
        "index.md",
        "attachments/Example.md",
        "03 - Resources/index.md",
    ],
)
def test_rejects_unauthorised_destination(vault, destination):
    with pytest.raises(ValueError):
        finalise(vault, destination=destination)
    assert (vault / SOURCE).exists()


def test_missing_destination_preserves_source(vault):
    destination_hash = digest(vault / DESTINATION)
    (vault / DESTINATION).unlink()
    with pytest.raises(ValueError):
        finalise(vault, destination_hash=destination_hash)
    assert (vault / SOURCE).exists()


def test_missing_source_preserves_destination(vault):
    source_hash = digest(vault / SOURCE)
    (vault / SOURCE).unlink()
    original = (vault / DESTINATION).read_bytes()
    with pytest.raises(ValueError):
        finalise(vault, source_hash=source_hash)
    assert (vault / DESTINATION).read_bytes() == original


@pytest.mark.parametrize("path", [SOURCE, DESTINATION])
@pytest.mark.parametrize(
    "content",
    [
        "# Missing front matter",
        note(created="2999-01-01"),
        note().replace("# Example", "# Wrong"),
        "---\ninvalid: [\n---\n# Bad",
    ],
)
def test_invalid_note_preserves_source(vault, path, content):
    (vault / path).write_text(content, encoding="utf-8")
    with pytest.raises((ValueError, TypeError, finaliser.yaml.YAMLError)):
        finalise(vault)
    assert (vault / SOURCE).exists()


@pytest.mark.parametrize("path", [SOURCE, DESTINATION])
def test_rejects_symbolic_notes(vault, tmp_path, path):
    target = tmp_path / "Outside.md"
    target.write_bytes((vault / path).read_bytes())
    (vault / path).unlink()
    (vault / path).symlink_to(target)
    with pytest.raises(ValueError):
        finalise(vault)
    assert (vault / SOURCE).exists()
    assert target.exists()


def test_rejects_symbolic_destination_directory(vault, tmp_path):
    directory = (vault / DESTINATION).parent
    outside = tmp_path / "Outside"
    directory.rename(outside)
    directory.symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        finalise(vault)
    assert (vault / SOURCE).exists()


def test_rejects_same_file_hardlink(vault):
    (vault / DESTINATION).unlink()
    os.link(vault / SOURCE, vault / DESTINATION)
    with pytest.raises(ValueError, match="separate note files"):
        finalise(vault)
    assert (vault / SOURCE).exists()
    assert (vault / DESTINATION).exists()


@pytest.mark.parametrize(
    "reference",
    [
        ATTACHMENT,
        "attachments/Resources/Missing file.pdf",
        "attachments/Resources/../Example.png",
        "attachments/Unknown/Example.png",
        "attachments/Resources/nested/Example.png",
        "attachments/Resources/",
    ],
)
def test_missing_or_invalid_registered_attachment_preserves_source(vault, reference):
    (vault / DESTINATION).write_text(
        note("Design example", "Content", [reference]), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        finalise(vault)
    assert (vault / SOURCE).exists()


def test_valid_attachment_references_and_external_sources(vault):
    (vault / ATTACHMENT).write_bytes(b"attachment")
    (vault / DESTINATION).write_text(
        note(
            "Design example",
            f"![[{ATTACHMENT}|200]]",
            [ATTACHMENT, "https://example.com", "Owner's idea"],
        ),
        encoding="utf-8",
    )
    assert finalise(vault)["status"] == "finalised"
    assert (vault / ATTACHMENT).read_bytes() == b"attachment"


def test_code_examples_do_not_require_real_attachment(vault):
    (vault / DESTINATION).write_text(
        note(
            "Design example",
            f"Example syntax: `![[{ATTACHMENT}]]`.\n\n```markdown\n![[{ATTACHMENT}]]\n```\n\n```html\n<!--\n```",
        ),
        encoding="utf-8",
    )
    assert finalise(vault)["status"] == "finalised"


def test_symbolic_attachment_preserves_source(vault, tmp_path):
    external = tmp_path / "Example.png"
    external.write_bytes(b"external")
    (vault / ATTACHMENT).symlink_to(external)
    (vault / DESTINATION).write_text(
        note("Design example", f"![[{ATTACHMENT}]]", [ATTACHMENT]), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        finalise(vault)
    assert (vault / SOURCE).exists()
    assert external.read_bytes() == b"external"


def test_unlink_failure_preserves_original(vault, monkeypatch):
    def fail_unlink(self, *args, **kwargs):
        raise OSError("Simulated unlink failure")

    monkeypatch.setattr(Path, "unlink", fail_unlink)
    with pytest.raises(OSError, match="Simulated"):
        finalise(vault)
    assert (vault / SOURCE).exists()
    assert (vault / DESTINATION).exists()


def args(vault, source_hash=None):
    return [
        "--vault",
        str(vault),
        "--source",
        SOURCE,
        "--destination",
        DESTINATION,
        "--source-sha256",
        source_hash or digest(vault / SOURCE),
        "--destination-sha256",
        digest(vault / DESTINATION),
    ]


def test_cli_returns_structured_error(vault, capsys):
    assert finaliser.main(args(vault, "0" * 64)) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["success"] is False
    assert result["status"] == "error"
    assert (vault / SOURCE).exists()


def test_cli_executes_from_workspace(vault):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *args(vault)],
        capture_output=True,
        text=True,
        check=True,
        cwd=SCRIPT.parents[3],
    )
    assert json.loads(result.stdout)["status"] == "finalised"
    assert not (vault / SOURCE).exists()


def test_capture_organise_and_index_flow(vault, tmp_path):
    (vault / SOURCE).unlink()
    (vault / DESTINATION).unlink()
    external = tmp_path / "Example.png"
    external.write_bytes(b"original content")
    stored = finaliser.attachments.manage_attachment(vault, "store", str(external))
    pending = stored["path"]
    assert (
        finaliser.notes.save_note(
            vault, "create", SOURCE, note(body=f"![[{pending}]]", sources=[pending])
        )
        == "created"
    )
    source_hash = digest(vault / SOURCE)
    prepared = finaliser.attachments.manage_attachment(
        vault, "prepare-move", pending, "Resources"
    )
    assert prepared["path"] == ATTACHMENT
    assert (
        finaliser.notes.save_note(
            vault,
            "create",
            DESTINATION,
            note("Design example", f"![[{ATTACHMENT}]]", [ATTACHMENT]),
        )
        == "created"
    )
    destination_hash = digest(vault / DESTINATION)

    with pytest.raises(ValueError, match="Original or ambiguous"):
        finaliser.attachments.manage_attachment(
            vault, "finalise-move", pending, "Resources"
        )
    assert (vault / pending).exists()

    assert (
        finalise(vault, source_hash=source_hash, destination_hash=destination_hash)[
            "status"
        ]
        == "finalised"
    )
    assert (
        finaliser.attachments.manage_attachment(
            vault, "finalise-move", pending, "Resources"
        )["status"]
        == "finalised"
    )
    assert not (vault / SOURCE).exists()
    assert not (vault / pending).exists()
    assert (vault / ATTACHMENT).read_bytes() == external.read_bytes()
    assert digest(vault / DESTINATION) == destination_hash

    indexed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT.with_name("rebuild_index.py")),
            "--vault",
            str(vault),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(indexed.stdout)["status"] == "updated"
    assert "DesignExample" in (vault / "index.md").read_text(encoding="utf-8")


def test_multiple_registered_attachments_are_verified(vault):
    second = "attachments/Resources/Second.pdf"
    (vault / ATTACHMENT).write_bytes(b"first")
    (vault / second).write_bytes(b"second")
    (vault / DESTINATION).write_text(
        note(
            "Design example",
            f"![[{ATTACHMENT}]]\n[[{second}]]",
            [ATTACHMENT, second, "https://example.com"],
        ),
        encoding="utf-8",
    )
    assert finalise(vault)["status"] == "finalised"
    assert (vault / ATTACHMENT).read_bytes() == b"first"
    assert (vault / second).read_bytes() == b"second"


def test_one_missing_attachment_blocks_finalisation_of_collection(vault):
    (vault / ATTACHMENT).write_bytes(b"first")
    (vault / DESTINATION).write_text(
        note(
            "Design example",
            "Content",
            [ATTACHMENT, "attachments/Resources/Missing.pdf"],
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        finalise(vault)
    assert (vault / SOURCE).exists()
    assert (vault / ATTACHMENT).read_bytes() == b"first"


def test_registered_source_attachment_must_be_in_destination_registry(vault):
    (vault / ATTACHMENT).write_bytes(b"original")
    (vault / SOURCE).write_text(
        note(body=f"![[{ATTACHMENT}]]", sources=[ATTACHMENT]), encoding="utf-8"
    )
    # The body link alone cannot satisfy the mandatory metadata registry.
    (vault / DESTINATION).write_text(
        note("Design example", f"![[{ATTACHMENT}]]"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="Incoming attachment not preserved"):
        finalise(vault)
    assert (vault / SOURCE).exists()


def test_missing_registered_incoming_attachment_blocks_finalisation(vault):
    (vault / SOURCE).write_text(note(sources=[ATTACHMENT]), encoding="utf-8")
    (vault / DESTINATION).write_text(
        note("Design example", sources=[ATTACHMENT]), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        finalise(vault)
    assert (vault / SOURCE).exists()


def test_matching_name_with_different_content_is_not_preserved(vault):
    original = "attachments/Example.png"
    (vault / original).write_bytes(b"incoming")
    (vault / ATTACHMENT).write_bytes(b"different file")
    (vault / SOURCE).write_text(note(sources=[original]), encoding="utf-8")
    (vault / DESTINATION).write_text(
        note("Design example", sources=[ATTACHMENT]), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="Incoming attachment not preserved"):
        finalise(vault)
    assert (vault / SOURCE).exists()
    assert (vault / original).read_bytes() == b"incoming"
    assert (vault / ATTACHMENT).read_bytes() == b"different file"


def test_extend_collection_preserves_existing_and_new_sources_and_attachments(vault):
    existing = "attachments/Resources/Existing.png"
    incoming = "attachments/Example.png"
    shared = "attachments/Areas/Shared.pdf"
    (vault / existing).write_bytes(b"prior reference")
    (vault / incoming).write_bytes(b"new reference")
    (vault / shared).write_bytes(b"shared reference")
    (vault / DESTINATION).write_text(
        note(
            "Design example",
            "### Entrance\n\n- Existing animation [1].\n" + f"![[{existing}]]",
            ["https://example.com/entrance", existing],
        ),
        encoding="utf-8",
    )
    (vault / SOURCE).write_text(
        note(sources=["https://example.com/hover", incoming, shared]), encoding="utf-8"
    )
    source_hash = digest(vault / SOURCE)
    prepared = finaliser.attachments.manage_attachment(
        vault, "prepare-move", incoming, "Resources"
    )
    assert prepared["path"] == ATTACHMENT
    merged_sources = [
        "https://example.com/entrance",
        existing,
        "https://example.com/hover",
        ATTACHMENT,
        shared,
    ]
    merged_body = (
        "### Entrance\n\n- Existing animation [1] [2].\n" + f"![[{existing}]]\n\n"
        "### Hover\n\n- New animation [3] [4] [5].\n"
        + f"![[{ATTACHMENT}]]\n[[{shared}]]\n\n"
        "## Sources\n\n[1] Entrance reference\n\n```\nhttps://example.com/entrance\n```\n\n"
        f"[2] [[{existing}]]\n\n[3] Hover reference\n\n```\nhttps://example.com/hover\n```\n\n"
        f"[4] [[{ATTACHMENT}]]\n\n[5] [[{shared}]]"
    )
    assert (
        finaliser.notes.save_note(
            vault,
            "update",
            DESTINATION,
            note("Design example", merged_body, merged_sources),
        )
        == "updated"
    )
    assert finalise(vault, source_hash=source_hash)["status"] == "finalised"
    assert (
        finaliser.attachments.manage_attachment(
            vault, "finalise-move", incoming, "Resources"
        )["status"]
        == "finalised"
    )
    metadata, body = finaliser.notes.parse_note(
        (vault / DESTINATION).read_text(encoding="utf-8")
    )
    assert metadata["sources"] == merged_sources
    assert "Existing animation [1] [2]" in body
    assert "New animation [3] [4] [5]" in body
    assert (vault / existing).read_bytes() == b"prior reference"
    assert (vault / ATTACHMENT).read_bytes() == b"new reference"
    assert (vault / shared).read_bytes() == b"shared reference"
    assert not (vault / incoming).exists()

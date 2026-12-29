"""Remove a processed Inbox note after validating its verified permanent destination."""

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

# Shared workspace scripts are deployed alongside the skills, not installed packages.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import manage_attachment as attachments
import save_note as notes

INBOX = "00 - Inbox"


def expected_digest(value: str) -> str:
    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError(
            "Expected SHA-256 must contain exactly 64 hexadecimal characters"
        )
    return value.lower()


def verified_note(path: Path, expected: str) -> dict:
    content = attachments.regular_file(path).read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"Note changed since verification: {path.name}")
    metadata, _ = notes.parse_note(content.decode("utf-8"))
    today = date.today()
    if metadata["created"] > today or metadata["updated"] > today:
        raise ValueError(f"Note dates cannot be in the future: {path.name}")
    return metadata


def registered_attachments(vault: Path, metadata: dict) -> dict[str, Path]:
    """Resolve retained files from the mandatory sources registry only."""
    return {
        reference: attachments.existing_attachment(vault, reference)
        for reference in sorted(set(metadata["sources"]))
        if reference.startswith("attachments/")
    }


def verify_attachment_transfer(vault: Path, original: dict, destination: dict) -> None:
    """Require every registered incoming attachment to remain represented."""
    incoming = registered_attachments(vault, original)
    retained = registered_attachments(vault, destination)
    for reference, source in incoming.items():
        if reference in retained:
            continue
        # Relocation preserves the original filename and exact content. Both
        # copies still exist until manage_attachment finalises the move.
        candidates = [path for path in retained.values() if path.name == source.name]
        source_hash = attachments.sha256(source) if candidates else None
        if not any(attachments.sha256(path) == source_hash for path in candidates):
            raise ValueError(
                f"Incoming attachment not preserved in destination sources: {reference}"
            )


def finalise_inbox_note(
    vault: Path,
    source: str,
    destination: str,
    source_sha256: str,
    destination_sha256: str,
) -> dict:
    vault = attachments.directory(vault)
    source_digest = expected_digest(source_sha256)
    destination_digest = expected_digest(destination_sha256)
    original = notes.validate_destination(vault, source)
    target = notes.validate_destination(vault, destination)
    if Path(source).parts[0] != INBOX:
        raise ValueError("Source must be a note directly inside Inbox")
    if Path(destination).parts[0] == INBOX:
        raise ValueError("Destination must be a permanent PARA note outside Inbox")
    original = attachments.regular_file(original)
    target = attachments.regular_file(target)
    if original.samefile(target):
        raise ValueError("Source and destination must be separate note files")

    source_metadata = verified_note(original, source_digest)
    destination_metadata = verified_note(target, destination_digest)
    verify_attachment_transfer(vault, source_metadata, destination_metadata)

    # Recheck the exact bytes immediately before the single destructive action.
    # The caller must not run concurrent vault-writing operations.
    if attachments.sha256(original) != source_digest:
        raise ValueError("Inbox note changed during verification; original preserved")
    if attachments.sha256(target) != destination_digest:
        raise ValueError("Destination changed during verification; original preserved")
    original.unlink()
    return {
        "success": True,
        "status": "finalised",
        "source": source,
        "destination": destination,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--destination", required=True)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--destination-sha256", required=True)
    args = parser.parse_args(argv)

    try:
        result = finalise_inbox_note(
            args.vault,
            args.source,
            args.destination,
            args.source_sha256,
            args.destination_sha256,
        )
        exit_code = 0
    except (OSError, ValueError, TypeError, yaml.YAMLError) as error:
        result = {"success": False, "status": "error", "message": str(error)}
        exit_code = 2

    print(json.dumps(result, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

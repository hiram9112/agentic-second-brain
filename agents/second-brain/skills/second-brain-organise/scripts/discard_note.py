"""Recoverably discard a verified Markdown note from the Second Brain vault."""

import argparse
import json
import re
import sys
from pathlib import Path

# Shared workspace scripts are deployed alongside the skills.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import manage_attachment as attachments
import save_note as notes

TRASH_DIRECTORY = "trash"


def discard_note(vault: Path, source: str, source_sha256: str) -> dict:
    vault = attachments.directory(vault)
    if not re.fullmatch(r"[0-9a-fA-F]{64}", source_sha256):
        raise ValueError(
            "Expected SHA-256 must contain exactly 64 hexadecimal characters"
        )
    expected = source_sha256.lower()

    original = attachments.regular_file(notes.validate_destination(vault, source))
    if attachments.sha256(original) != expected:
        raise ValueError("Note changed since verification; original preserved")

    trash = vault / TRASH_DIRECTORY
    trash.mkdir(exist_ok=True)
    trash = attachments.directory(trash)

    target = trash / original.name
    counter = 2

    while target.exists() or target.is_symlink():
        target = trash / f"{original.stem}-{counter}{original.suffix}"
        counter += 1

    recovery_path = target.relative_to(vault).as_posix()

    try:
        digest, reused = attachments.copy_verified(original, target)

        # The recovery copy must be new and match the verified source before
        # removing the original. Do not run concurrent vault-writing operations.
        if reused or digest != expected:
            raise ValueError("Unexpected recovery copy; original preserved")
        if attachments.sha256(target) != expected:
            raise ValueError("Recovery copy verification failed; original preserved")
        if attachments.sha256(original) != expected:
            raise ValueError("Note changed during verification; original preserved")

        original.unlink()

        if original.exists() or original.is_symlink():
            raise OSError("Original path still exists after discard")
        if attachments.sha256(target) != expected:
            raise OSError("Recovery copy verification failed after discard")
    except (OSError, ValueError) as error:
        raise OSError(
            f"{error}; inspect source and recovery path: {recovery_path}"
        ) from error

    return {
        "success": True,
        "status": "discarded",
        "source": source,
        "recovery_path": recovery_path,
        "sha256": expected,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--source-sha256", required=True)
    args = parser.parse_args(argv)

    try:
        result = discard_note(args.vault, args.source, args.source_sha256)
        exit_code = 0
    except (OSError, ValueError, TypeError) as error:
        result = {"success": False, "status": "error", "message": str(error)}
        exit_code = 2

    print(json.dumps(result, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

"""Generate or check the Second Brain vault index."""

import argparse
import json
import os
import stat
import tempfile
from pathlib import Path

PARA_DIRECTORIES = (
    "00 - Inbox",
    "01 - Projects",
    "02 - Areas",
    "03 - Resources",
    "04 - Archives",
)

AUXILIARY_DIRECTORIES = ("attachments", "trash")

OPERATIONAL_FILES = {
    "AGENTS.md",
    "SOUL.md",
    "USER.md",
    "USER.example.md",
    "IDENTITY.md",
    "MEMORY.md",
    "SKILL.md",
    "index.md",
}


def validate_layout(vault: Path) -> None:
    if vault.is_symlink() or not vault.is_dir():
        raise ValueError(f"Invalid vault: {vault}")

    for name in PARA_DIRECTORIES:
        directory = vault / name
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"Missing or invalid PARA directory: {name}")

    for name in AUXILIARY_DIRECTORIES:
        directory = vault / name
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"Invalid auxiliary directory: {name}")

    allowed = {*PARA_DIRECTORIES, *AUXILIARY_DIRECTORIES, *OPERATIONAL_FILES}

    for entry in vault.iterdir():
        if entry.name.startswith(".") or entry.name in allowed:
            continue

        if entry.is_symlink() or entry.is_dir() or entry.suffix.lower() == ".md":
            raise ValueError(f"Unexpected vault root entry: {entry.name}")


def directory_entries(directory: Path, depth: int = 0) -> tuple[list[str], int, int]:
    lines = []
    directories = notes = 0

    entries = sorted(
        directory.iterdir(),
        key=lambda p: (p.name.casefold(), p.name),
    )

    for entry in entries:
        if entry.name.startswith(".") or entry.is_symlink():
            continue

        prefix = "  " * depth + "- "

        if entry.is_dir():
            lines.append(f"{prefix}{entry.name}/")

            children, child_directories, child_notes = directory_entries(
                entry, depth + 1
            )

            lines.extend(children)
            directories += 1 + child_directories
            notes += child_notes

        elif (
            entry.is_file()
            and entry.suffix.lower() == ".md"
            and entry.name not in OPERATIONAL_FILES
        ):
            lines.append(f"{prefix}{entry.stem}")
            notes += 1

    return lines, directories, notes


def build_index(vault: Path) -> tuple[str, int, int]:
    validate_layout(vault)

    sections = ["# Second Brain — Index"]
    directories = notes = 0

    for name in PARA_DIRECTORIES:
        section = f"## {name}"

        if name == "00 - Inbox":
            section += "\n\nInformation awaiting processing."

        else:
            entries, directory_count, note_count = directory_entries(vault / name)

            if entries:
                section += "\n\n" + "\n".join(entries)

            directories += directory_count
            notes += note_count

        sections.append(section)

    auxiliary = [
        f"- {name}/" for name in AUXILIARY_DIRECTORIES if (vault / name).is_dir()
    ]
    if auxiliary:
        sections.append("## Auxiliary Directories\n\n" + "\n".join(auxiliary))

    return "\n\n".join(sections) + "\n", directories, notes


def write_atomically(index: Path, content: bytes) -> None:
    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=index.parent,
            prefix=".index-",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

        if index.exists():
            temporary.chmod(stat.S_IMODE(index.stat().st_mode))

        os.replace(temporary, index)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--check", action="store_true")

    args = parser.parse_args(argv)

    try:
        content, directories, notes = build_index(args.vault)
        expected = content.encode("utf-8")
        index = args.vault / "index.md"

        if index.is_symlink() or (index.exists() and not index.is_file()):
            raise ValueError("Invalid index file")

        matches = index.exists() and index.read_bytes() == expected

        if args.check:
            status = "valid" if matches else "outdated"

        elif matches:
            status = "unchanged"

        else:
            write_atomically(index, expected)

            if index.read_bytes() != expected:
                raise OSError("Index verification failed")

            status = "updated"

        success = status != "outdated"

        print(
            json.dumps(
                {
                    "success": success,
                    "status": status,
                    "directories": directories,
                    "notes": notes,
                },
                ensure_ascii=False,
            )
        )

        return 0 if success else 1

    except (OSError, ValueError) as error:
        print(
            json.dumps(
                {
                    "success": False,
                    "status": "error",
                    "message": str(error),
                },
                ensure_ascii=False,
            )
        )

        return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Create or update a validated Markdown note in the Second Brain vault."""

import argparse
import json
import os
import re
import stat
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

import yaml

PARA_DIRECTORIES = {
    "00 - Inbox",
    "01 - Projects",
    "02 - Areas",
    "03 - Resources",
    "04 - Archives",
}
OPERATIONAL_FILES = {
    "agents.md",
    "soul.md",
    "user.md",
    "user.example.md",
    "identity.md",
    "memory.md",
    "skill.md",
    "index.md",
}
METADATA_KEYS = ("title", "created", "updated", "tags", "sources")


class NoteLoader(yaml.SafeLoader):
    """Reject duplicate metadata keys rather than silently discarding values."""

    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise TypeError("Metadata keys must be strings")
            if key in mapping:
                raise ValueError(f"Duplicate metadata key: {key}")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def parse_date(value: object, key: str) -> date:
    if type(value) is date:
        return value
    if not isinstance(value, str):
        raise TypeError(f"{key} must be a YYYY-MM-DD date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{key} must be a YYYY-MM-DD date") from error
    if parsed.isoformat() != value:
        raise ValueError(f"{key} must be a YYYY-MM-DD date")
    return parsed


def parse_note(text: str) -> tuple[dict, str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        raise ValueError("Missing YAML front matter")

    end = next(
        (i for i in range(1, len(lines)) if lines[i].rstrip("\r\n") == "---"),
        None,
    )
    if end is None:
        raise ValueError("Unclosed YAML front matter")

    metadata = yaml.load("".join(lines[1:end]), Loader=NoteLoader)
    if not isinstance(metadata, dict) or set(metadata) != set(METADATA_KEYS):
        raise ValueError("Required metadata: " + ", ".join(METADATA_KEYS))

    title = metadata["title"]
    if not isinstance(title, str) or not title.strip() or title != title.strip():
        raise ValueError("title must be a non-empty descriptive string")
    if len(title.splitlines()) != 1:
        raise ValueError("title must occupy one line")

    for key in ("tags", "sources"):
        value = metadata[key]
        if not isinstance(value, list) or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            raise ValueError(f"{key} must be a list of non-empty strings")

    metadata["created"] = parse_date(metadata["created"], "created")
    metadata["updated"] = parse_date(metadata["updated"], "updated")
    if metadata["created"] > metadata["updated"]:
        raise ValueError("updated cannot precede created")

    body = "".join(lines[end + 1 :]).strip("\r\n") + "\n"
    body_lines = body.splitlines()
    if not body_lines or body_lines[0] != f"# {title}":
        raise ValueError("The main Markdown heading must match title")
    if not any(
        line.strip() and not line.lstrip().startswith("#") for line in body_lines[1:]
    ):
        raise ValueError("The note must contain content beyond its headings")

    return metadata, body


def validate_destination(vault: Path, destination: str) -> Path:
    if vault.is_symlink() or not vault.is_dir():
        raise ValueError(f"Invalid vault: {vault}")

    relative = Path(destination)
    if (
        relative.is_absolute()
        or "\\" in destination
        or any(
            part in ("", ".", "..") or part.startswith(".")
            for part in destination.split("/")
        )
        or len(relative.parts) < 2
        or relative.parts[0] not in PARA_DIRECTORIES
    ):
        raise ValueError("Destination must be a relative path inside PARA")

    if relative.parts[0] == "00 - Inbox" and len(relative.parts) != 2:
        raise ValueError("Inbox notes must be stored directly in Inbox")

    if (
        relative.suffix != ".md"
        or relative.name.casefold() in OPERATIONAL_FILES
        or not relative.stem
        or relative.stem[0].islower()
        or not all(unicodedata.category(char)[0] in "LMN" for char in relative.stem)
    ):
        raise ValueError("Invalid note filename: use UpperCamelCase and .md")

    parent = vault
    for part in relative.parts[:-1]:
        parent /= part
        if parent.is_symlink() or not parent.is_dir():
            raise ValueError(f"Missing or invalid destination directory: {parent}")

    target = parent / relative.name
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("Destination is not a regular note file")
    return target


def render_note(metadata: dict, body: str) -> bytes:
    ordered = {key: metadata[key] for key in METADATA_KEYS}
    front_matter = yaml.safe_dump(ordered, allow_unicode=True, sort_keys=False)
    return f"---\n{front_matter}---\n\n{body}".encode()


def write_atomically(target: Path, content: bytes, *, create: bool) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=target.parent,
            prefix=".note-",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

        if create:
            mask = os.umask(0)
            os.umask(mask)
            temporary.chmod(0o666 & ~mask)
            # Atomically publish the note without replacing an existing file.
            os.link(temporary, target)
        else:
            temporary.chmod(stat.S_IMODE(target.stat().st_mode))
            os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def save_note(vault: Path, mode: str, destination: str, text: str) -> str:
    target = validate_destination(vault, destination)
    metadata, body = parse_note(text)
    today = date.today()

    if metadata["created"] > today or metadata["updated"] > today:
        raise ValueError("Note dates cannot be in the future")

    if mode == "create":
        if target.exists():
            raise ValueError("Note already exists; use update only for the same note")
        status = "created"
    elif mode == "update":
        if not target.is_file():
            raise ValueError("Cannot update a note that does not exist")
        previous, previous_body = parse_note(target.read_text(encoding="utf-8"))
        if metadata["created"] != previous["created"]:
            raise ValueError("The original creation date must be preserved")
        if (
            all(
                metadata[key] == previous[key]
                for key in METADATA_KEYS
                if key != "updated"
            )
            and body == previous_body
        ):
            return "unchanged"
        if previous["updated"] > today:
            raise ValueError("The current date precedes the existing modification date")
        status = "updated"
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    metadata["updated"] = today
    expected = render_note(metadata, body)
    write_atomically(target, expected, create=mode == "create")
    if target.read_bytes() != expected:
        raise OSError("Note verification failed")
    return status


def read_draft(vault: Path, name: str) -> tuple[Path, str]:
    if not re.fullmatch(r"\.note-draft-[a-zA-Z0-9_-]+\.md", name):
        raise ValueError("Input file must be a .note-draft-<id>.md filename")

    draft = vault.parent / name
    if draft.is_symlink() or not draft.is_file():
        raise ValueError("Input draft is missing or is not a regular file")
    return draft, draft.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--mode", choices=("create", "update"), required=True)
    parser.add_argument("--destination", required=True)
    parser.add_argument(
        "--input-file",
        help="Workspace-root .note-draft-<id>.md filename (defaults to stdin)",
    )
    args = parser.parse_args(argv)

    try:
        draft = None
        if args.input_file is None:
            text = sys.stdin.read()
        else:
            draft, text = read_draft(args.vault, args.input_file)

        status = save_note(args.vault, args.mode, args.destination, text)
        result = {"success": True, "status": status, "path": args.destination}

        if draft is not None:
            try:
                draft.unlink()
            except OSError as error:
                result["warning"] = f"Note verified; draft cleanup failed: {error}"

        exit_code = 0
    except (OSError, ValueError, TypeError, yaml.YAMLError) as error:
        result = {"success": False, "status": "error", "message": str(error)}
        exit_code = 2

    print(json.dumps(result, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

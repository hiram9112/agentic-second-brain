"""Store and safely relocate explicitly retained Second Brain attachments."""

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import unquote

import yaml

CATEGORIES = ("Projects", "Areas", "Resources", "Archives")
PARA_DIRECTORIES = (
    "00 - Inbox",
    "01 - Projects",
    "02 - Areas",
    "03 - Resources",
    "04 - Archives",
)
CHUNK_SIZE = 1024 * 1024


def real_path(path: Path) -> Path:
    """Reject traversal and symbolic links, including parent components."""
    path = path.absolute()
    if ".." in path.parts or any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError(f"Invalid or symbolic path: {path}")
    return path


def directory(path: Path) -> Path:
    path = real_path(path)
    if not path.is_dir():
        raise ValueError(f"Missing or invalid directory: {path}")
    return path


def regular_file(path: Path) -> Path:
    path = real_path(path)
    if not path.is_file():
        raise ValueError(f"Missing or non-regular file: {path}")
    return path


def validate_filename(name: str) -> None:
    # These characters make a vault-relative Obsidian wikilink ambiguous.
    if (
        not name
        or name.startswith(".")
        or name != name.strip()
        or any(c in "[/\\]#|%" or not c.isprintable() for c in name)
    ):
        raise ValueError(f"Invalid attachment filename: {name!r}")


def existing_attachment(vault: Path, source: str) -> Path:
    parts = source.split("/")
    if (
        len(parts) not in (2, 3)
        or parts[0] != "attachments"
        or (len(parts) == 3 and parts[1] not in CATEGORIES)
    ):
        raise ValueError("Source must be a vault-relative attachment path")
    validate_filename(parts[-1])
    return regular_file(vault.joinpath(*parts))


def destination_path(vault: Path, name: str, category: str | None) -> Path:
    validate_filename(name)
    if category is not None and category not in CATEGORIES:
        raise ValueError("Invalid attachment category")
    parent = vault / "attachments"
    if category is not None:
        parent /= category
    target = directory(parent) / name
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("Destination is not a regular attachment file")
    return target


def sha256(path: Path) -> str:
    with regular_file(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def copy_verified(source: Path, target: Path) -> tuple[str, bool]:
    """Return the verified digest and whether an identical file was reused."""
    digest = sha256(source)
    if target.exists():
        if sha256(target) != digest or sha256(source) != digest:
            raise ValueError("Destination already contains a different file")
        return digest, True

    temporary = None
    try:
        with (
            source.open("rb") as original,
            tempfile.NamedTemporaryFile(
                mode="wb", dir=target.parent, prefix=".attachment-", delete=False
            ) as handle,
        ):
            temporary = Path(handle.name)
            shutil.copyfileobj(original, handle, length=CHUNK_SIZE)
            handle.flush()
            os.fsync(handle.fileno())

        if sha256(temporary) != digest or sha256(source) != digest:
            raise OSError("Source changed or attachment copy failed verification")

        mask = os.umask(0)
        os.umask(mask)
        temporary.chmod(0o666 & ~mask)
        # Publish without replacing a destination created concurrently.
        try:
            os.link(temporary, target)
        except FileExistsError:
            if sha256(target) != digest or sha256(source) != digest:
                raise ValueError(
                    "Destination already contains a different file"
                ) from None
            return digest, True

        if sha256(target) != digest or sha256(source) != digest:
            raise OSError("Attachment verification failed; original preserved")
        return digest, False
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def note_files(vault: Path):
    """Inspect all PARA notes and root Markdown files, without following symlinks."""

    def walk(parent: Path):
        for entry in parent.iterdir():
            if entry.is_symlink():
                raise ValueError(
                    f"Cannot verify references through symbolic path: {entry}"
                )
            if entry.is_dir():
                yield from walk(entry)
            elif entry.suffix.lower() == ".md":
                yield regular_file(entry)

    for name in PARA_DIRECTORIES:
        yield from walk(directory(vault / name))
    for entry in vault.iterdir():
        if entry.suffix.lower() == ".md":
            yield regular_file(entry)


def normalise_reference(text: str) -> str:
    # Decode URL-encoded and Markdown-escaped spellings conservatively.
    return unicodedata.normalize("NFC", unquote(text.replace("\\", ""))).casefold()


def note_parts(text: str) -> tuple[list[str], str]:
    lines = text.splitlines()
    sources = []
    if lines and lines[0] == "---":
        end = next((i for i in range(1, len(lines)) if lines[i] == "---"), None)
        if end is None:
            raise ValueError("Cannot verify unclosed note front matter")
        metadata = yaml.safe_load("\n".join(lines[1:end]))
        if isinstance(metadata, dict) and "sources" in metadata:
            sources = metadata["sources"]
            if not isinstance(sources, list) or not all(
                isinstance(s, str) for s in sources
            ):
                raise ValueError("Cannot verify invalid note sources")
        lines = lines[end + 1 :]
    return sources, "\n".join(lines)


def contains_wikilink(body: str, destination: str) -> bool:
    target = re.compile(
        r"(?<!\\)\[\[" + re.escape(destination) + r"(?:\|[^\]\n]*)?\]\]"
    )
    # Comments and code examples do not establish an active reference.
    body = re.sub(r"<!--.*?(?:-->|$)|%%.*?(?:%%|$)", "", body, flags=re.DOTALL)
    fence = None
    for line in body.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if marker:
            run, tail = marker.groups()
            if fence is None:
                fence = run
                continue
            if run[0] == fence[0] and len(run) >= len(fence) and not tail.strip():
                fence = None
                continue
        if fence is None and not line.startswith(("    ", "\t")):
            line = re.sub(r"(`+).*?\1", "", line)
            if target.search(line):
                return True
    return False


def contains_extensionless_reference(
    text: str, sources: list[str], source: Path, destination: str
) -> bool:
    """Detect ambiguous Obsidian links to Markdown attachments without .md."""
    if source.suffix.casefold() != ".md":
        return False

    stem = normalise_reference(source.stem)
    new_path = normalise_reference(Path(destination).with_suffix("").as_posix())

    def ambiguous(path: str) -> bool:
        path = path.strip()
        return path != new_path and path.rsplit("/", 1)[-1] == stem

    # A short or old-path wikilink may still resolve to the original file.
    # Inspect literal references conservatively, including aliases and fragments.
    normalised = normalise_reference(text)
    for match in re.finditer(r"\[\[([^\]\n|#]+)(?:[|#][^\]\n]*)?\]\]", normalised):
        if ambiguous(match.group(1)):
            return True

    # Markdown links can also omit the extension, including URL-encoded paths.
    for match in re.finditer(r"\]\(\s*<?([^\n)>]+)", normalised):
        target = match.group(1).split("#", 1)[0].strip()
        if ambiguous(target):
            return True

    return any(ambiguous(normalise_reference(value)) for value in sources)


def verify_references(vault: Path, source: Path, target: Path) -> None:
    old_name = normalise_reference(source.name)
    destination = target.relative_to(vault).as_posix()
    new_path = normalise_reference(destination)
    found_destination = False
    for note in note_files(vault):
        text = note.read_text(encoding="utf-8-sig")
        sources, body = note_parts(text)
        # Allow the explicit new path, but treat any remaining occurrence of
        # the old filename (including ambiguous short links) as a blocker.
        # Inspect parsed sources as well, since YAML can escape characters.
        for value in (text, *sources):
            unverified = normalise_reference(value).replace(new_path, "")
            if old_name in unverified:
                raise ValueError(
                    f"Original or ambiguous attachment reference: {note.relative_to(vault)}"
                )
        if contains_extensionless_reference(text, sources, source, destination):
            raise ValueError(
                f"Original or ambiguous attachment reference: {note.relative_to(vault)}"
            )
        if destination in sources or contains_wikilink(body, destination):
            found_destination = True
    if not found_destination:
        raise ValueError("No note contains a verified reference to the destination")


def manage_attachment(
    vault: Path, mode: str, source: str, category: str | None = None
) -> dict:
    vault = directory(vault)
    directory(vault / "attachments")

    if mode == "store":
        if category is not None:
            raise ValueError("Store only writes directly into attachments/")
        original = regular_file(Path(source))
        if original.is_relative_to(vault):
            target = existing_attachment(vault, original.relative_to(vault).as_posix())
            digest, status = sha256(target), "reused"
        else:
            target = destination_path(vault, original.name, None)
            digest, reused = copy_verified(original, target)
            status = "reused" if reused else "stored"
    elif mode in ("prepare-move", "finalise-move"):
        if category is None:
            raise ValueError("Relocation requires an existing PARA attachment category")
        original = existing_attachment(vault, source)
        target = destination_path(vault, original.name, category)
        if original == target:
            raise ValueError("Source and destination are the same attachment")

        if mode == "prepare-move":
            digest, _ = copy_verified(original, target)
            status = "prepared"
        else:
            digest = sha256(original)
            if sha256(target) != digest:
                raise ValueError("Destination content differs from original")
            verify_references(vault, original, target)
            if sha256(original) != digest or sha256(target) != digest:
                raise OSError(
                    "Attachment changed during verification; original preserved"
                )
            original.unlink()
            status = "finalised"
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    return {
        "success": True,
        "status": status,
        "path": target.relative_to(vault).as_posix(),
        "sha256": digest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument(
        "--mode", choices=("store", "prepare-move", "finalise-move"), required=True
    )
    parser.add_argument("--source", required=True)
    parser.add_argument("--category", choices=CATEGORIES)
    args = parser.parse_args(argv)

    try:
        result = manage_attachment(args.vault, args.mode, args.source, args.category)
        exit_code = 0
    except (OSError, ValueError, TypeError, yaml.YAMLError) as error:
        result = {"success": False, "status": "error", "message": str(error)}
        exit_code = 2

    print(json.dumps(result, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

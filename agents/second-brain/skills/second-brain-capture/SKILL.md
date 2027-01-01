---
name: second-brain-capture
description: "Capture information explicitly selected by the owner for his Second Brain, transform it into structured Markdown notes, and store it in Inbox."
---

# Second Brain — Capture

## Purpose

Capture information that the owner considers relevant, interesting, or potentially useful for future personal or professional activities.

## Procedure

1. Read `conventions/note-conventions.md`.
2. Identify the information the owner wants to preserve and its intended purpose.
3. Extract relevant content from the supplied material.
4. Rewrite it into a clear, accurate, structured Markdown note.
5. Apply the established metadata and naming conventions.
6. Retain original attachments only when explicitly requested, using `scripts/manage_attachment.py` as described in the Attachment Storage section of this skill.
7. Save the note in `vault/00 - Inbox/` using `scripts/save_note.py` as described in the Note Storage section of this skill.
8. Verify the resulting note, its source associations, and that every retained attachment is registered in `sources` and referenced correctly.
9. Confirm the capture briefly in the owner's preferred language.

## Input Handling

Accept information supplied as:

- Text or dictated notes.
- Personal ideas and observations.
- Web links, articles, and videos.
- Screenshots and images.
- PDFs and other readable documents.

The supplied material does not need to follow a predefined format.

Combine related information into a coherent note when appropriate.

Preserve relevant technical details, examples, values, and the intended future use communicated by the owner.

When capturing visual references, describe the relevant colours, layouts, animations, or other characteristics with sufficient precision for future reuse.

Clearly distinguish exact information from estimates or interpretations.

## Sources

Preserve the original source URL exactly when supplied.

When no URL exists, record the available source description or reference.

For ideas originating from the owner, identify them as his own ideas.

Inspect supplied external sources when necessary to capture their relevant information.

Do not conduct unrelated research or expand the subject beyond the requested capture.

Do not invent unavailable source content. If access fails, preserve the available reference and report the limitation.

## Storage

Store captured information as Markdown.

By default, extract relevant information from supplied files without retaining the originals in the vault.

When the owner explicitly requests original file retention:

- Use `scripts/manage_attachment.py` to store the original in the existing `vault/attachments/` directory.
- Follow the filename, source and reference conventions.
- Reuse an existing retained file when appropriate.
- Verify that the file exists before adding its reference to the note.
- Report unavailable files or failed storage accurately.

Preserve source links and avoid unnecessary duplication of externally available material.

Use descriptive UpperCamelCase filenames without hierarchical prefixes while notes remain in Inbox.

Check for filename conflicts before writing. Never overwrite unrelated notes.

If a conflicting Inbox note exists, read it before deciding how to proceed.

- If it already contains the same information and intended purpose, report the existing capture without duplicating it. Incorporate distinct relevant sources and any explicitly requested new attachments, preserving existing ones.
- If the information belongs to the same note, extend it as described in the Consolidated Reference Collections section of `conventions/note-conventions.md`, preserving existing content, source associations, metadata, and attachments.
- If it has a different purpose or subject, choose a distinct descriptive filename.

### Attachment Storage

Use `scripts/manage_attachment.py` only when the owner explicitly requests original file retention and the original file is available. Execute from the agent workspace root:

```bash
.venv/bin/python scripts/manage_attachment.py --vault vault --mode store \
  --source "/tmp/Example.png"
```

Replace the example source with the actual available file path. The script preserves the original filename and contents, calculates a SHA-256 digest, and never overwrites a different file. It stores new originals directly in `attachments/`, or reuses an identical file already at that location. An explicitly supplied file already retained at an authorised attachment path is reused in place.

Interpret the JSON response and exit code:

| Exit code | Status | Meaning |
|---|---|---|
| 0 | `stored` | Original copied and verified. |
| 0 | `reused` | Existing retained file verified; no new copy needed. |
| 2 | `error` | Validation or storage failed. |

Register each returned vault-relative `path` in the note's `sources` metadata and link or embed it beside the relevant information as described in the Local Attachments section of `conventions/note-conventions.md`. A note may have multiple retained attachments; append new verified paths while preserving the previous entries. Reuse an identical file when appropriate. Never invent a path or claim a file was retained on an error or missing result. A file conflict means a different file already occupies the requested path, not that the note already contains attachments. Report genuine conflicts without overwriting or bypassing the script.

Capture must not use `prepare-move` or `finalise-move`, create attachment directories, or delete an original file.

### Note Storage

Use `scripts/save_note.py` for all note creation and content updates in Inbox.

Use the native `write` tool to prepare the complete Markdown
note, including YAML front matter, in a uniquely named temporary
file directly inside the agent workspace root.

Use the filename pattern `.note-draft-<unique-id>.md`. Keep drafts
outside the vault and use a different identifier for each note.

Execute the official script from the agent workspace root:

```bash
.venv/bin/python scripts/save_note.py --vault vault --mode create --destination "00 - Inbox/ExampleNote.md" --input-file ".note-draft-example.md"
```

Replace both example filenames with the actual authorised
destination and prepared draft.

Supply the destination as a vault-relative path, without the
`vault/` prefix. Supply the draft filename without directory
components.

The script removes the draft after successful storage or an
unchanged result. If validation or storage fails, it preserves
the draft. Report any cleanup warning without attempting
additional deletion commands.

Do not use here-documents, shell redirections, interactive
standard input sessions or auxiliary scripts to save notes.
If the prescribed procedure is blocked, report the limitation
rather than inventing an alternative procedure.

- Use `create` for a new note. An existing file is never overwritten by this mode.
- Use `update` only for an existing Inbox note whose content has been read and which has the same intended purpose. Supply its complete merged content, not only the new information.
- Supply valid `created` and `updated` dates. Use the current date for a new capture; preserve `created` when updating an existing note. The script sets the modification date on a successful write using the execution environment's current date.
- Keep destinations directly inside `00 - Inbox/`. Do not use this script to write permanent notes during capture.

Interpret the JSON response and exit code:

| Exit code | Status      | Meaning                                      |
| --------- | ----------- | -------------------------------------------- |
| 0         | `created`   | Note created and verified.                   |
| 0         | `updated`   | Existing note updated and verified.          |
| 0         | `unchanged` | No content or metadata change was necessary. |
| 2         | `error`     | Validation or storage failed.                |

Report errors or missing results accurately. Resolve a filename conflict according to the existing conflict handling rules; never bypass the script by writing the note directly.

## Boundaries

- Capture only information explicitly intended for storage.
- Do not classify notes into permanent PARA directories.
- Do not modify existing notes outside Inbox.
- Do not create additional repository directories.
- Do not update the repository index.
- Do not establish permanent relationships during capture.
- Do not automatically process Inbox.
- Do not invent missing information.

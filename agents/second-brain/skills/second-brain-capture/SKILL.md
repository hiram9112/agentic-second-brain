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
6. Retain original attachments only when explicitly requested, following the note conventions.
7. Save the note in `vault/00 - Inbox/`.
8. Verify the resulting note and any requested attachment references.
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

- Preserve the original in the existing `vault/attachments/` directory.
- Follow the filename, source and reference conventions.
- Reuse an existing retained file when appropriate.
- Verify that the file exists before adding its reference to the note.
- Report unavailable files or failed storage accurately.

Preserve source links and avoid unnecessary duplication of externally available material.

Use descriptive UpperCamelCase filenames without hierarchical prefixes while notes remain in Inbox.

Check for filename conflicts before writing. Never overwrite unrelated notes.

If a conflicting Inbox note exists, read it before deciding how to proceed.

- If it already contains the same information and intended purpose, report the existing capture without duplicating it. Incorporate any explicitly requested new attachments when appropriate.
- If the information belongs to the same note, consolidate it while preserving existing content and metadata.
- If it has a different purpose or subject, choose a distinct descriptive filename.

## Boundaries

- Capture only information explicitly intended for storage.
- Do not classify notes into permanent PARA directories.
- Do not modify existing notes outside Inbox.
- Do not create additional repository directories.
- Do not update the repository index.
- Do not establish permanent relationships during capture.
- Do not automatically process Inbox.
- Do not invent missing information.

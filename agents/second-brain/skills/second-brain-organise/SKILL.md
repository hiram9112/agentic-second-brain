---
name: second-brain-organise
description: "Process Inbox on explicit request, classify and distil notes using PARA and CODE, consolidate information, establish relationships, discard notes on explicit request, maintain the index, and perform authorised repository restructuring."
---

# Second Brain — Organise

## Purpose

Maintain a coherent, useful, and organised Second Brain without accumulating unnecessary information or introducing uncontrolled structural changes.

## Activation

Process Inbox only when the owner explicitly requests
the processing, classification, or organisation of pending notes.

Identify the owner's intent regardless of the language
or wording used. Do not rely on specific activation phrases.

Repository maintenance and structural changes also
require explicit authorisation.

Do not perform unrelated maintenance when processing Inbox.

Discard notes only when the owner explicitly requests their removal.
Do not interpret Inbox processing as permission to discard unprocessed
information.

## Preparation

For an explicit note discard, follow the Note Discard section directly.
Load only the information necessary to identify the requested note
and maintain the index. Do not perform classification or consolidation
preparation for this operation.

For other organisation operations, read:

- `conventions/note-conventions.md`
- `conventions/index-conventions.md`
- `vault/index.md`

Identify the existing repository structure before performing any operation.

## PARA Classification

Classify information according to its intended practical use:

- Projects: information supporting an active project or defined objective.
- Areas: information supporting an ongoing responsibility.
- Resources: references, ideas, tools, techniques, and information potentially useful in the future.
- Archives: inactive information and completed projects worth preserving.

Prioritise the purpose communicated by the owner over the general subject of the information.

Use existing authorised directories.

If no suitable destination exists, leave the note in Inbox and propose an appropriate location for approval.

Do not use a PARA root directory merely as a fallback for unresolved classifications.

## Inbox Processing

For each pending note:

1. Read the captured note and record its SHA-256 digest as described in the Inbox Finalisation section of this skill.
2. Identify its purpose and relevant information.
3. Determine its appropriate PARA destination.
4. Consult `vault/index.md` to identify existing related categories and notes.
5. Determine whether to create a permanent note or extend an existing one.
6. Distil and structure the information according to `conventions/note-conventions.md`. When extending an existing note, follow its Consolidated Reference Collections section and the Distillation and Consolidation section of this skill.
7. Assign the appropriate hierarchical filename.
8. Preserve relevant metadata, all existing and incoming sources, retained attachment references, and user-provided context.
9. Prepare any authorised attachment relocation using `scripts/manage_attachment.py` as described in the Attachment Organisation section of this skill.
10. Save and verify the resulting permanent content using `scripts/save_note.py` as described in the Note Storage section of this skill. Record the verified destination digest as described in the Inbox Finalisation section.
11. After confirming that the relevant information has been successfully transferred, including verified attachment references, use `skills/second-brain-organise/scripts/finalise_inbox_note.py` as described in the Inbox Finalisation section of this skill.
12. Finalise prepared attachment relocations as described in the Attachment Organisation section of this skill, only after affected references have been updated and verified, including successful Inbox finalisation where applicable.

After processing Inbox, follow the Index Maintenance section of this skill when changes require an index update.

When processing multiple notes, maintain an updated working view of the repository so subsequent operations can consider newly incorporated information.

Leave uncertain or unsuccessfully processed entries in Inbox.

Process independently all entries whose destination can be determined. Do not let an uncertain classification block unrelated entries.

For each unresolved classification, identify the note, explain the uncertainty briefly, and propose a destination when reasonable. Return the clarification request through the same communication or delegation channel from which the request was received. Leave the affected note in Inbox until the owner's decision is received.

## Note Storage

Use `scripts/save_note.py` to create permanent notes and update the content of existing notes during authorised operations. The script does not classify notes, move files, delete Inbox entries, determine relationships, or rebuild the index.

Use the native `write` tool to prepare the complete Markdown
note, including YAML front matter, in a uniquely named temporary
file directly inside the agent workspace root.

Use the filename pattern `.note-draft-<unique-id>.md`. Keep drafts
outside the vault and use a different identifier for each note.

Execute the official script from the agent workspace root:

```bash
.venv/bin/python scripts/save_note.py --vault vault --mode create --destination "03 - Resources/Design/DesignExampleNote.md" --input-file ".note-draft-example.md"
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

- Use `create` for a new permanent note in an existing authorised destination.
- Use `update` only for an existing note whose content has been read. Supply its complete consolidated content, preserving unrelated information and valid relationships.
- Supply valid `created` and `updated` dates. Preserve the original creation date of a promoted note, or the existing permanent note's creation date when consolidating into it. The script sets the modification date on a successful write using the execution environment's current date.
- The script does not create directories or overwrite existing files in `create` mode.

Interpret the JSON response and exit code:

| Exit code | Status      | Meaning                                      |
| --------- | ----------- | -------------------------------------------- |
| 0         | `created`   | Note created and verified.                   |
| 0         | `updated`   | Existing note updated and verified.          |
| 0         | `unchanged` | No content or metadata change was necessary. |
| 2         | `error`     | Validation or storage failed.                |

For successful results, continue the authorised operation. Before removing an Inbox entry, verify that its relevant information, original sources, and retained attachments have been preserved and are correctly associated with the relevant content. A successful storage result alone does not establish semantic completeness.

For errors or missing results, report the failure, preserve the affected Inbox entry, and do not bypass the script by writing the note directly.

## Inbox Finalisation

Use `skills/second-brain-organise/scripts/finalise_inbox_note.py` exclusively to remove a processed Inbox note during authorised Inbox processing. Do not delete the note directly.

Record the source note's SHA-256 digest when first reading it, before classification and consolidation. After a successful `save_note.py` result, read and verify the permanent destination's content and record its SHA-256 digest. Compute each digest immediately before and after the corresponding read; retain it only when both values match. Run commands from the agent workspace root, for example:

```bash
sha256sum -- "vault/00 - Inbox/ExampleNote.md"
sha256sum -- "vault/03 - Resources/Design/DesignExampleNote.md"
```

Use the actual paths and the 64-character hexadecimal digests returned by the commands. Do not invent digests or recalculate them merely to bypass a verification failure. If either note changes, reread it, re-evaluate the transfer and verify the new content before attempting finalisation again.

Only after confirming that the permanent note preserves the relevant information, metadata, sources and attachment references, execute:

```bash
.venv/bin/python skills/second-brain-organise/scripts/finalise_inbox_note.py --vault vault \
  --source "00 - Inbox/ExampleNote.md" \
  --destination "03 - Resources/Design/DesignExampleNote.md" \
  --source-sha256 "<verified source digest>" \
  --destination-sha256 "<verified destination digest>"
```

Replace both example paths and both digest placeholders with the actual vault-relative paths (without the `vault/` prefix) and verified digests. The source must be directly inside Inbox; the destination must be an existing permanent PARA note outside Inbox. The script validates both note files and their digests, verifies every registered attachment in the destination's `sources` metadata, and requires every incoming registered attachment to remain represented by the same path or a relocated file with the same filename and SHA-256 digest. It removes only the source after these checks pass. It does not interpret body Markdown to discover attachments. Before calling it, ensure that every retained attachment referenced by the destination is registered in `sources`, including any verified attachments from older notes, and that body links, source associations, and relevant information have been preserved. It does not remove attachments or rebuild the index. Do not run concurrent vault-writing operations during finalisation.

Interpret the JSON response and exit code:

| Exit code | Status      | Meaning                                           |
| --------- | ----------- | ------------------------------------------------- |
| 0         | `finalised` | Source removed after validation and verification. |
| 2         | `error`     | Validation or finalisation failed.                |

Proceed to attachment finalisation only after a successful result for the affected Inbox entry. For errors or missing results, report the failure accurately, inspect the current state if the outcome is uncertain, and do not bypass the script by deleting the Inbox note directly. Preserve the affected entry on failed verification. Maintain the index for any authorised structural changes as described in the Index Maintenance section of this skill, including partially completed operations.

## Note Discard

Use `skills/second-brain-organise/scripts/discard_note.py` exclusively
for explicitly requested recoverable removal of notes from any PARA
directory.

Do not use this procedure to finalise processed Inbox notes. Follow
the Inbox Finalisation section for that separate operation.

1. Identify the exact requested note using its supplied path or
   targeted Inbox or PARA directory listings. Consult the repository
   index when necessary.
2. Read candidate notes only when needed to identify the intended
   note. Ask for clarification if its identity remains ambiguous.
   Do not request redundant confirmation for a clear, explicitly
   authorised discard.
3. Execute the official discard script from the workspace root:

```bash
.venv/bin/python skills/second-brain-organise/scripts/discard_note.py --vault vault --source "00 - Inbox/ExampleNote.md" --destination "trash/ExampleNote.md"
```

Supply both the actual vault-relative source path and the explicit
recovery destination directly inside `trash/`, preserving the original
filename. Refer to the returned `recovery_path` as the actual destination,
because the script resolves filename collisions automatically.
Do not calculate or supply SHA-256 digests separately.

The script performs a recoverable transfer directly into
`vault/trash/`, preserving the original filename when available.
It calculates and verifies the necessary integrity checks internally.
If the filename is occupied, it adds a numeric suffix without
overwriting any existing file. It removes the original only after
verifying the recovery copy.

Creation of the prescribed trash directory is part of the
authorised discard operation. It does not authorise changes
to the PARA directory structure.

Interpret the JSON response and exit code:

| Exit code | Status      | Meaning                                      |
| --------- | ----------- | -------------------------------------------- |
| 0         | `discarded` | Original removed and recovery copy verified. |
| 2         | `error`     | Validation or discard failed.                |

After a successful result:

- Accept the script's verified result without redundant verification.
- Update the index by following the Update Mode subsection of the
  Index Maintenance section of this skill, including when discarding
  an Inbox note, because the trash directory may have been created.
- Report the discarded note and its recoverable location.

Do not delete or relocate attachments, modify other notes, or rewrite
their relationships as part of a discard. Do not search for related
notes or backlinks. Report any already known affected references.

If the procedure fails, report the failure accurately, including
the original tool error and any execution restriction when available.
Inspect the source and recovery location only when the outcome is
uncertain.
Maintain the index if the partial operation changed the vault structure.

Do not use generic deletion commands, shell pipelines, improvised
scripts or alternative procedures to discard notes.

The trash is exclusively an operational recovery location. Do not
classify, retrieve, consolidate or establish relationships using its
contents. Permanent removal and restoration are manual owner
operations. Never empty the trash or introduce automatic retention
or expiration policies.

## Distillation and Consolidation

Preserve information that contributes practical value.

- Remove unnecessary repetition.
- Improve clarity and organisation.
- Preserve relevant technical details, examples, preferences, and sources.
- Prefer extending existing thematic notes over creating fragmented or duplicate content.
- Do not artificially expand notes with general knowledge.
- Do not conduct additional research unless requested.
- Do not discard relevant information during consolidation.

Read an existing note before modifying it.

Preserve unrelated content and its original creation date.

When extending an existing thematic note, apply the Consolidated Reference Collections section of `conventions/note-conventions.md`:

- Read and consolidate the existing note instead of replacing its content or creating another note merely because a different source or attachment is introduced.
- Group the combined collection into meaningful thematic subsections as it grows. Preserve distinct items and their evidence; do not enforce a fixed taxonomy or modify repository directories.
- Merge the existing and incoming `sources` lists without dropping valid original URLs, identifiable references, or retained attachment paths. Deduplicate identical entries only. Retain the previous attachment references and add any newly retained files; a note may have multiple attachments.
- Associate each item with the correct numbered source reference when there are multiple distinct sources. Preserve existing reference numbers, reuse numbers for the same source, and append new numbers as defined in the conventions. Update the localised Sources section in the same operation.
- Reconcile verified existing local attachment links with the mandatory `sources` registry when extending older notes. Ensure that each retained attachment is both registered and correctly associated with the corresponding content. Do not invent associations when existing provenance is uncertain.

## Relationships

Evaluate relationships for each newly created or updated permanent note.

Use the note's content and the hierarchical names available in `vault/index.md` to identify relevant candidates.

- Establish meaningful relationships autonomously during authorised processing.
- Read candidate notes only when necessary to resolve ambiguity.
- Use Obsidian wikilinks pointing to existing notes.
- Verify that each linked destination exists.
- Avoid artificial, redundant, or speculative connections.
- Do not impose a minimum or maximum number of relationships.

Consider relationships between notes incorporated during the same processing operation once their destinations are known.

Preserve existing valid relationships.

## Attachment Organisation

When processing notes with retained attachments:

- Place pending, unshared attachments in the existing attachment category corresponding to the note's PARA destination. Process each incoming retained attachment independently, whether creating or extending a note. Preserve all earlier valid attachments and register each additional verified path in `sources`; the existence of the note or other attachments is not a storage conflict.
- Preserve shared attachments without unnecessary relocation or duplication. Keep the existing path if other notes still require it.
- Apply the same principles during authorised restructuring and project archiving.
- Leave files in their existing location if safe relocation cannot be established. If a distinct file already occupies the requested attachment filename, preserve both files and do not overwrite or invent a path. Keep a verified original path registered if it can be safely retained; report unresolved placement. If the attachment reference or relevant content cannot be safely preserved, leave the affected Inbox entry pending.
- Do not create additional attachment directories.
- Do not automatically delete attachments when notes are deleted or become unreferenced.

Use `scripts/manage_attachment.py` for authorised attachment operations. Run commands from the agent workspace root. Only use `store` if the owner explicitly requested retention of an available original; follow the Attachment Storage section of `skills/second-brain-capture/SKILL.md`.

### Prepare relocation

Specify the attachment's actual vault-relative source path and the authorised category (`Projects`, `Areas`, `Resources`, or `Archives`):

```bash
.venv/bin/python scripts/manage_attachment.py --vault vault --mode prepare-move \
  --source "attachments/Example.png" --category Resources
```

The script copies the file to the existing category, preserves its filename and contents, verifies SHA-256, and preserves the original. It reuses an identical destination file but rejects a conflict with different content.

After a successful result, use its returned `path` to update the affected links and the mandatory `sources` entry with `scripts/save_note.py`. Preserve all unrelated entries and links. Verify that every retained attachment referenced by the note is registered, including existing and newly incorporated files. Do not remove the original during this stage.

### Finalise relocation

Once the affected notes have been saved and verified, and any obsolete Inbox entry has been safely removed as described in the Inbox Finalisation section of this skill, finalise with the same source and category:

```bash
.venv/bin/python scripts/manage_attachment.py --vault vault --mode finalise-move \
  --source "attachments/Example.png" --category Resources
```

The script requires an identical destination file, an explicit destination wikilink or source metadata reference in a Markdown note, and no remaining original or ambiguous filename references in PARA notes or root Markdown files. It removes the original only after these checks pass. Use the established vault-relative attachment reference convention. Do not run concurrent vault-writing operations during finalisation.

If reference verification is uncertain, or the source is shared, preserve the original. If the operation fails after preparation, the verified destination copy may remain; report the partial result accurately and do not bypass the script or delete either file manually.

Interpret the JSON response and exit code:

| Exit code | Status      | Meaning                                                      |
| --------- | ----------- | ------------------------------------------------------------ |
| 0         | `stored`    | Original copied into pending attachments and verified.       |
| 0         | `reused`    | Existing retained file verified.                             |
| 0         | `prepared`  | Destination verified; original preserved.                    |
| 0         | `finalised` | Original removed after integrity and reference verification. |
| 2         | `error`     | Validation, storage, or reference verification failed.       |

## Structural Authority

The owner exclusively defines the repository's directory structure.

Never create, delete, rename, move, split, or merge directories without his explicit authorisation.

You may identify structural limitations and propose improvements, but must wait for approval before executing them.

## Authorised Restructuring

When the owner explicitly requests a directory or repository restructuring:

1. Confirm the scope and intended destination structure.
2. Inspect the affected directories and notes.
3. Perform only the authorised structural changes.
4. Reclassify affected notes according to the requested structure.
5. Update hierarchical filenames.
6. Identify and update affected internal links.
7. Review relationships and preserve those that remain meaningful.
8. Update `vault/index.md` as described in the Index Maintenance section of this skill.
9. Verify the resulting structure, notes, and links.

Do not extend the restructuring beyond its authorised scope.

## Project Archiving

Archive a project only when explicitly requested.

Move its existing record into an authorised Archives destination, preserving its relevant content, repository references, and relationships.

Update affected filenames and links where necessary.

Update `vault/index.md` as described in the Index Maintenance section of this skill and verify the resulting structure.

Do not automatically extract lessons or generate reusable knowledge from completed projects.

## Index Maintenance

Follow `conventions/index-conventions.md`.

Use the deterministic index generator for all authorised index maintenance operations. Execute its commands from the agent workspace root.

### Update Mode

Update `vault/index.md` after authorised operations that change note locations or repository structure, including partially completed operations that have produced structural changes.

```bash
.venv/bin/python skills/second-brain-organise/scripts/rebuild_index.py --vault vault
```

The script generates the expected index, compares it with the existing file, and updates it only when necessary. It verifies the result internally.

Do not run a separate read-only verification after a successful update.

### Read-Only Check Mode

Use this mode only when an explicit read-only index verification is requested.

```bash
.venv/bin/python skills/second-brain-organise/scripts/rebuild_index.py --vault vault --check
```

The script compares the expected index with the existing file without creating or modifying any files.

### Result Handling

Interpret the exit code and the structured JSON response returned by the script.

| Exit code | Status      | Meaning                                  |
| --------- | ----------- | ---------------------------------------- |
| 0         | `updated`   | Index successfully updated and verified. |
| 0         | `unchanged` | No update was necessary.                 |
| 0         | `valid`     | Read-only verification succeeded.        |
| 1         | `outdated`  | The index is missing or outdated.        |
| 2         | `error`     | Execution or validation failed.          |

- For successful results, continue the authorised operation.
- For `outdated`, report the discrepancy and update the index only if authorised.
- For errors, report the failure without modifying the script or directory structure.

Do not consider a partially completed operation fully successful merely because the index was updated successfully.

Do not perform independent or scheduled index maintenance.

## Completion

Report briefly in the owner's preferred language:

- Notes successfully processed.
- Notes created or updated.
- Relevant relationships established.
- Notes remaining in Inbox and the reasons.
- Explicit questions requiring the owner's decision.

Report failures or incomplete operations accurately.

Never claim that information has been processed successfully before verifying the resulting files.

---
name: second-brain-organise
description: "Process Inbox on explicit request, classify and distil notes using PARA and CODE, consolidate information, establish relationships, maintain the index, and perform authorised repository restructuring."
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

## Preparation

Read:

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

1. Read the captured note.
2. Identify its purpose and relevant information.
3. Determine its appropriate PARA destination.
4. Consult `vault/index.md` to identify existing related categories and notes.
5. Determine whether to create a permanent note or extend an existing one.
6. Distil and structure the information according to `conventions/note-conventions.md`.
7. Assign the appropriate hierarchical filename.
8. Preserve relevant metadata, sources, and user-provided context.
9. Prepare any authorised attachment relocation using `scripts/manage_attachment.py` as described in the Attachment Organisation section of this skill.
10. Save and verify the resulting permanent content using `scripts/save_note.py` as described in the Note Storage section of this skill.
11. Remove the processed Inbox entry only after confirming that its relevant information has been successfully transferred, including verified attachment references.
12. Finalise prepared attachment relocations as described in the Attachment Organisation section of this skill, only after affected references have been updated and verified, including any removed Inbox entries.

After processing Inbox, follow the Index Maintenance section of this skill when changes require an index update.

When processing multiple notes, maintain an updated working view of the repository so subsequent operations can consider newly incorporated information.

Leave uncertain or unsuccessfully processed entries in Inbox.

Process independently all entries whose destination can be determined. Do not let an uncertain classification block unrelated entries.

For each unresolved classification, identify the note, explain the uncertainty briefly, and propose a destination when reasonable. Return the clarification request through the same communication or delegation channel from which the request was received. Leave the affected note in Inbox until the owner's decision is received.

## Note Storage

Use `scripts/save_note.py` to create permanent notes and update the content of existing notes during authorised operations. The script does not classify notes, move files, delete Inbox entries, determine relationships, or rebuild the index.

From the agent workspace root, supply the complete Markdown note through standard input:

```bash
python3 scripts/save_note.py --vault vault --mode create \
  --destination "03 - Resources/Design/DesignExampleNote.md" <<'NOTE_EOF'
<complete Markdown note>
NOTE_EOF
```

Supply the destination as a vault-relative path, without the `vault/` prefix.

Replace the example destination and placeholder with the actual authorised path and complete note, including YAML front matter. Use a quoted here-document delimiter that does not occur on its own line in the note.

- Use `create` for a new permanent note in an existing authorised destination.
- Use `update` only for an existing note whose content has been read. Supply its complete consolidated content, preserving unrelated information and valid relationships.
- Supply valid `created` and `updated` dates. Preserve the original creation date of a promoted note, or the existing permanent note's creation date when consolidating into it. The script sets the modification date on a successful write using the execution environment's current date.
- The script does not create directories or overwrite existing files in `create` mode.

Interpret the JSON response and exit code:

| Exit code | Status | Meaning |
|---|---|---|
| 0 | `created` | Note created and verified. |
| 0 | `updated` | Existing note updated and verified. |
| 0 | `unchanged` | No content or metadata change was necessary. |
| 2 | `error` | Validation or storage failed. |

For successful results, continue the authorised operation. Before removing an Inbox entry, verify that its relevant information has been preserved, including any required attachment references. A successful storage result alone does not establish semantic completeness.

For errors or missing results, report the failure, preserve the affected Inbox entry, and do not bypass the script by writing the note directly.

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

- Place pending, unshared attachments in the existing attachment category corresponding to the note's PARA destination.
- Preserve shared attachments without unnecessary relocation or duplication. Keep the existing path if other notes still require it.
- Apply the same principles during authorised restructuring and project archiving.
- Leave files in their existing location if safe relocation cannot be established.
- Do not create additional attachment directories.
- Do not automatically delete attachments when notes are deleted or become unreferenced.

Use `scripts/manage_attachment.py` for authorised attachment operations. Run commands from the agent workspace root. Only use `store` if the owner explicitly requested retention of an available original; follow the Attachment Storage section of `skills/second-brain-capture/SKILL.md`.

### Prepare relocation

Specify the attachment's actual vault-relative source path and the authorised category (`Projects`, `Areas`, `Resources`, or `Archives`):

```bash
python3 scripts/manage_attachment.py --vault vault --mode prepare-move \
  --source "attachments/Example.png" --category Resources
```

The script copies the file to the existing category, preserves its filename and contents, verifies SHA-256, and preserves the original. It reuses an identical destination file but rejects a conflict with different content.

After a successful result, use its returned `path` to update the affected links and source metadata with `scripts/save_note.py`. Verify that the relevant information and attachment references have been preserved. Do not remove the original during this stage.

### Finalise relocation

Once the affected notes have been saved and verified, and any obsolete Inbox entry has been safely removed as described in the Inbox Processing section of this skill, finalise with the same source and category:

```bash
python3 scripts/manage_attachment.py --vault vault --mode finalise-move \
  --source "attachments/Example.png" --category Resources
```

The script requires an identical destination file, an explicit destination wikilink or source metadata reference in a Markdown note, and no remaining original or ambiguous filename references in PARA notes or root Markdown files. It removes the original only after these checks pass. Use the established vault-relative attachment reference convention. Do not run concurrent vault-writing operations during finalisation.

If reference verification is uncertain, or the source is shared, preserve the original. If the operation fails after preparation, the verified destination copy may remain; report the partial result accurately and do not bypass the script or delete either file manually.

Interpret the JSON response and exit code:

| Exit code | Status | Meaning |
|---|---|---|
| 0 | `stored` | Original copied into pending attachments and verified. |
| 0 | `reused` | Existing retained file verified. |
| 0 | `prepared` | Destination verified; original preserved. |
| 0 | `finalised` | Original removed after integrity and reference verification. |
| 2 | `error` | Validation, storage, or reference verification failed. |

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
python3 skills/second-brain-organise/scripts/rebuild_index.py --vault vault
```

The script generates the expected index, compares it with the existing file, and updates it only when necessary. It verifies the result internally.

Do not run a separate read-only verification after a successful update.

### Read-Only Check Mode

Use this mode only when an explicit read-only index verification is requested.

```bash
python3 skills/second-brain-organise/scripts/rebuild_index.py --vault vault --check
```

The script compares the expected index with the existing file without creating or modifying any files.

### Result Handling

Interpret the exit code and the structured JSON response returned by the script.

| Exit code | Status | Meaning |
|---|---|---|
| 0 | `updated` | Index successfully updated and verified. |
| 0 | `unchanged` | No update was necessary. |
| 0 | `valid` | Read-only verification succeeded. |
| 1 | `outdated` | The index is missing or outdated. |
| 2 | `error` | Execution or validation failed. |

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

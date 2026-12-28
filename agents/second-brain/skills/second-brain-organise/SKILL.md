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
9. Save and verify the resulting permanent content.
10. Remove the processed Inbox entry only after confirming that its relevant information has been successfully transferred.

When processing multiple notes, maintain an updated working view of the repository so subsequent operations can consider newly incorporated information.

Leave uncertain or unsuccessfully processed entries in Inbox.

Process independently all entries whose destination can be determined. Do not let an uncertain classification block unrelated entries.

For each unresolved classification, identify the note, explain the uncertainty briefly, and propose a destination when reasonable. Return the clarification request through the same communication or delegation channel from which the request was received. Leave the affected note in Inbox until the owner's decision is received.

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
- Preserve shared attachments without unnecessary relocation or duplication.
- Update and verify affected links and source metadata when relocating files.
- Preserve the original until the destination file and affected references have been verified.
- Apply the same principles during authorised restructuring and project archiving.
- Leave files in their existing location if safe relocation cannot be established.
- Do not create additional attachment directories.
- Do not automatically delete attachments when notes are deleted.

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
8. Update `vault/index.md`.
9. Verify the resulting structure, notes, and links.

Do not extend the restructuring beyond its authorised scope.

## Project Archiving

Archive a project only when explicitly requested.

Move its existing record into an authorised Archives destination, preserving its relevant content, repository references, and relationships.

Update affected filenames and links where necessary.

Update `vault/index.md` and verify the resulting structure.

Do not automatically extract lessons or generate reusable knowledge from completed projects.

## Index Maintenance

Follow `conventions/index-conventions.md`.

Update the index after authorised operations that change note locations or repository structure.

Use the deterministic index generator for authorised index maintenance.

From the agent workspace root, execute:

```bash
python3 skills/second-brain-organise/scripts/rebuild_index.py --vault vault
```

Interpret the structured JSON result and the exit code. A successful update returns `updated` or `unchanged`.

For read-only verification, use:

```bash
python3 skills/second-brain-organise/scripts/rebuild_index.py --vault vault --check
```

Exit code 0 indicates success, 1 indicates an outdated index during verification, and 2 indicates an execution or validation error.

Report failures without changing the directory structure or modifying the script. Reconcile outdated indexes only within authorised operations.

Verify the index against the filesystem, including after partially completed operations.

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

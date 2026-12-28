# Index Conventions

## Purpose

Maintain a lightweight hierarchical map of the Second Brain repository to facilitate navigation, information retrieval, classification, and identification of relationships between notes.

## Location

The index must be stored at `vault/index.md`.

## Structure

Use Markdown headings for the main PARA directories and nested lists for their contents.

Example:

```markdown
# Second Brain — Índice

## 00 - Inbox

Información pendiente de procesar.

## 01 - Projects

- ProyectoA/
- ProyectoB/

## 02 - Areas

- DesarrolloProfesional/

## 03 - Resources

- Desarrollo de software/
  - Design/
    - DesarrolloDeSoftwareDesignAccessibility
    - DesarrolloDeSoftwareDesignAnimations
    - DesarrolloDeSoftwareDesignColors

## 04 - Archives

- ProyectoFinalizado/
```

## Formatting Rules

- Preserve the actual directory hierarchy.
- Use exact directory and note names.
- Represent directories with a trailing `/`.
- Preserve complete hierarchical UpperCamelCase note names.
- Omit the `.md` extension.
- Sort entries alphabetically within each directory.
- Do not include descriptions, summaries, metadata, or wikilinks.
- Do not include individual Inbox entries, attachments, hidden files, or operational files.
- Exclude the entire `vault/attachments/` directory and its contents from the index. It is an auxiliary storage location, not part of the PARA hierarchy.

## Structural Authority

Follow the structural authority rules defined in AGENTS.md.

## Index Maintenance

Update the index as part of authorised operations that change the repository structure or the location and existence of notes outside Inbox.

Content-only modifications do not require index updates.

During batch processing, keep track of changes so newly created or moved notes can be considered when classifying subsequent entries and establishing relationships.

When performing explicitly authorised directory restructuring:

- Follow the structure defined by the owner.
- Reclassify affected notes as requested.
- Update hierarchical filenames.
- Review affected relationships and preserve those that remain meaningful.
- Update the index.
- Verify the resulting structure and links.

Do not perform autonomous maintenance or structural changes.

The filesystem remains the source of truth. If the index is outdated, report the discrepancy and reconcile it within an authorised operation or upon explicit request.

Do not read note contents merely to update the index.

## Usage

Consult the index before searching broadly across the repository, selecting classification destinations, or identifying potential relationships between notes.

Use note names and their hierarchical context to identify relevant candidates.

Read individual notes only when their contents are necessary to complete the requested operation or resolve ambiguity.

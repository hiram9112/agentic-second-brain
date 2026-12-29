# Note Conventions

## General Principles

All Second Brain notes must be written in Markdown, compatible with Obsidian, and follow a consistent structure.

Write in the owner's preferred language defined in USER.md while preserving original technical terminology, product names, and identifiers.

Prioritise clarity, accuracy, readability, and practical usefulness.

## Standard Note Format

Localise note titles, content and section headings to the owner's preferred language. Keep metadata keys and technical identifiers unchanged.

The following template uses English for illustration.

Include the Sources section when external URLs exist or when numbered references are needed to distinguish multiple sources.
Include the Relationships section only when meaningful relationships exist.

````markdown
---
title: "Descriptive title"
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags: []
sources:
  - https://example.com
---

# Descriptive title

## Summary

Brief description of the information and its relevance.

## Content

Structured information using paragraphs, lists,
tables, code blocks, and subsections as appropriate.

## Sources

Example source — External publication

```
https://example.com
```

## Relationships

- [[RelatedNoteName]]
````

## Metadata

- `title`: descriptive human-readable note title, consistent with the main heading.
- `created`: original creation date.
- `updated`: date of the latest content modification.
- `tags`: relevant cross-cutting labels. Do not duplicate the directory hierarchy unnecessarily.
- `sources`: a flat, deduplicated list of original URLs, identifiable source references, and vault-relative paths to every retained attachment referenced by the note. Keep actual reference values unchanged; do not prefix them with reference numbers.

Use absolute dates in `YYYY-MM-DD` format.

Keep empty lists when no tags or sources apply. Never invent metadata.

## Naming Conventions

Use UpperCamelCase (PascalCase) for all information note filenames.

Permanent note filenames must concatenate their parent directory names and descriptive subject, excluding the main PARA directory.

Example:

```text
03 - Resources/
└── Software development/
    └── Design/
        └── SoftwareDevelopmentDesignColors.md
```

Rules:

- Capitalise the beginning of each word.
- Do not use spaces, hyphens, or separators.
- Preserve established technical names and terminology.
- Use sufficiently descriptive subject names.
- Keep filenames consistent with their actual hierarchical location.
- Use natural, human-readable titles in the metadata and main heading.

Inbox notes use descriptive UpperCamelCase filenames without hierarchical prefixes because their final destination has not yet been established.

Assign the permanent hierarchical filename when processing the note into its authorised destination.

When an authorised structural change affects a note's hierarchy, update its filename, affected links, and index accordingly.

## Writing and Content

- Preserve the meaning, relevant details, and intended purpose of the information supplied by the owner.
- Rewrite unclear or unstructured input into coherent and readable content.
- Use subsections when a note contains multiple related items.
- Preserve relevant quantities, identifiers, examples, code snippets, links, and visual references.
- Distinguish verified information from interpretations and estimates.
- Associate individual items with their corresponding sources when consolidating multiple references.
- Avoid unnecessary explanations, repetition, and unrelated information.

The content structure may adapt to the subject without changing the general note format.

Use Markdown formatting, tables, code blocks, highlights, and Obsidian callouts when they improve readability. Avoid excessive decorative formatting and preserve compatibility with plain Markdown.

Use external image references where useful. Retain original files only when explicitly requested.

## Local Attachments

Attachments are optional supporting files, not information notes.

- Store an original file only upon the owner's explicit request.
- Use `vault/attachments/` for attachments associated with pending Inbox notes.
- Use the existing `Projects`, `Areas`, `Resources`, and `Archives` subdirectories within `attachments/` for classified attachments.
- Do not reproduce the internal PARA directory hierarchy inside the attachments directory.
- Preserve the original file and its extension. Never overwrite an unrelated file.
- Reference verified local files through their vault-relative paths.
- Register every retained attachment referenced by the note in `sources`, using its exact verified vault-relative path. This is mandatory even when the file is also embedded or linked in the body. Preserve existing external URLs and other sources.
- A note may have any number of attachments. When extending it, retain existing valid attachment references and add newly authorised files without replacing the existing list. Reuse an identical file if appropriate; do not confuse a note consolidation with a filename conflict between attachments.
- Keep each attachment associated with the relevant item or subsection in the body. When relocating it, replace the old path in both `sources` and affected links only after verifying the destination.
- Embed images when useful, for example `![[attachments/Resources/Example.png]]`.
- Link to other files, for example `[[attachments/Resources/Reference.pdf]]`.
- Update affected references and source metadata when an attachment is relocated.
- Preserve shared attachments without unnecessary duplication or relocation.
- Do not automatically delete unreferenced attachments.
- Never claim that an original file has been retained if it was unavailable or its storage could not be verified.

## External Sources

- Preserve original external URLs in the sources metadata.
- Include a localised Sources section in the note body when external URLs exist.
- Provide a descriptive label for each source.
- Place each URL in its own plain fenced code block to enable copying.
- Preserve original URLs accurately and associate them with the relevant content.
- Never invent sources or claim verification that did not occur.
- Omit this section only when neither external URLs nor numbered references are needed.

Example:

````markdown
## Sources

Example source — External publication

```
https://example.com
```
````

## Consolidated Reference Collections

Extend an existing note when new information serves the same practical purpose. A collection may grow to contain multiple items, sources, and retained attachments. Do not create a separate note merely because a new source or attachment is introduced.

- Group related items into meaningful subsections as the collection grows. Derive categories from the information itself; do not impose a fixed taxonomy or create additional repository directories for note subsections.
- Preserve existing relevant items, sources, metadata, attachments, and relationships. Add new information without overwriting previously retained references. Merge genuinely duplicate items or exact source values while preserving all distinct evidence.
- When a note combines multiple distinct sources, assign each source a stable numeric reference, such as `[1]`, `[2]`, and `[3]`. Place the appropriate reference beside each item or statement that it supports; use multiple references when useful. Never imply that a source supports unrelated content.
- In the localised Sources section, map each number to one descriptive source entry and its exact URL, retained attachment link, or identifiable source reference. Keep each external URL in its own plain fenced code block. For a retained attachment, use its verified vault-relative wikilink; it may additionally be embedded next to the relevant item.
- Keep the YAML `sources` list flat, deduplicated, and unnumbered. Numbered labels belong to the body, not the metadata. Every numbered source must correspond to an actual entry in `sources`.
- When extending an already numbered collection, reuse existing numbers for the same source and append new numbers after the highest existing number. Do not renumber references merely because items are reorganised. If an existing note was not numbered, assign numbers when introducing the multi-source format, preserving known associations.
- If the association of existing content with a source is uncertain, preserve the reference and acknowledge the uncertainty rather than inventing a connection. Single-source notes do not require numeric references.

Example (illustrative excerpts of a single thematic note):

````markdown
---
title: "Animation and interaction references"
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags: []
sources:
  - https://example.com/entrance
  - https://example.com/hover
  - attachments/Resources/ScrollReference.png
---

# Animation and interaction references

## Summary

Visual references for future interface designs.

## Content

### Entrance animations

- Staggered reveal of content cards [1].

### Hover effects

- Subtle expansion of a link underline [2].

### Scroll interactions

- Progressive reveal of a section as it enters the viewport [3].
  ![[attachments/Resources/ScrollReference.png]]

## Sources

**[1] Entrance animation reference**

```
https://example.com/entrance
```

**[2] Hover effect reference**

```
https://example.com/hover
```

**[3] Retained scroll interaction reference**

[[attachments/Resources/ScrollReference.png]]
````

## Hexadecimal Colour Values

- Always format HEX colour values as inline code in Markdown paragraphs, lists, and tables.
- This prevents Obsidian from interpreting them as tags.
- Do not add backticks inside HTML attributes or existing code blocks.

Example: `#04183B`, `#2C92E5`, `#ED1F9E`.

## Visual Colour Palettes

- Include a visual representation in notes documenting colour palettes.
- Use raw HTML with inline CSS, outside code blocks.
- Use exact HEX values and preserve the original colour order.
- Include colour names, HEX values and relevant usage information alongside the visual representation.
- Do not require plugins, scripts, external stylesheets or additional files.
- Do not add palettes to unrelated notes.

HTML example:

~~~html
<div style="display:flex;gap:8px;flex-wrap:wrap;">
  <div style="width:100px;height:70px;background-color:#04183B;border-radius:6px;"></div>
  <div style="width:100px;height:70px;background-color:#2C92E5;border-radius:6px;"></div>
  <div style="width:100px;height:70px;background-color:#ED1F9E;border-radius:6px;"></div>
</div>
~~~

## Relationships

Use Obsidian wikilinks to reference existing related notes.

- Consult `index.md` to identify potential relationships.
- Establish relationships autonomously during authorised note processing when they provide practical or contextual value.
- Use filenames and hierarchical context to identify candidates.
- Read candidate notes only when necessary to resolve ambiguity.
- Use path-qualified links when filenames are ambiguous.
- Never link to nonexistent notes.
- Do not require reciprocal links.
- Do not force relationships when none are useful.

Omit the localised Relationships section when no meaningful relationships exist.

Preserve existing valid links and update affected incoming links when moving or renaming notes.

## Updates

When updating an existing note:

- Preserve its original creation date.
- Update the modification date when its content changes.
- Maintain relevant sources, metadata, attachments, and relationships; reconcile older notes by registering their existing verified retained attachments in `sources` when updating them.
- Preserve existing information unless its correction or removal has been authorised.
- Avoid duplicate content.

These conventions apply to all information notes, including Inbox entries. Repository indexes, agent instructions, and other operational files follow their own conventions.

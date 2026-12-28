# Note Conventions

## General Principles

All Second Brain notes must be written in Markdown, compatible with Obsidian, and follow a consistent structure.

Write in the owner's preferred language defined in USER.md while preserving original technical terminology, product names, and identifiers.

Prioritise clarity, accuracy, readability, and practical usefulness.

## Standard Note Format

Localise note titles, content and section headings to the owner's preferred language. Keep metadata keys and technical identifiers unchanged.

The following template uses English for illustration.

Include the Sources section only when external URLs exist.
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
- `sources`: original URLs, identifiable source references, or vault-relative paths to retained source files.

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
- Include retained source file paths in the sources metadata where applicable, preserving existing external source URLs.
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
- Omit this section when no external URLs exist.

Example:

````markdown
## Sources

Example source — External publication

```
https://example.com
```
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
- Maintain relevant sources, metadata, and relationships.
- Preserve existing information unless its correction or removal has been authorised.
- Avoid duplicate content.

These conventions apply to all information notes, including Inbox entries. Repository indexes, agent instructions, and other operational files follow their own conventions.

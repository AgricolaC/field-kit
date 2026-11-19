---
name: knowledge-rename
description: Batch-rename attachments (PDFs, images) by Author-Year_Title or context.
disable-model-invocation: true
---


# Attachment Renaming Protocol

Standardize attachment filenames (PDFs, images, office documents) according to Obsidian vault conventions and update all referencing Wikilinks across affected notes.

---

## 1. Naming Conventions

### 1.A Source Documents (PDFs, Office Documents)
Schema: `Author-Year_Title.ext`
- **Author**: Lead author's surname.
- **Year**: Four-digit publication year (`YYYY`).
- **Title**: Descriptive short title, words hyphen-separated.
- *Example*: `Ahrens-2017_Das-Zettelkasten-Prinzip.pdf`

### 1.B Images & Diagrams
Schema: `Context-Description.ext`
- **Primary**: Derived from embedding note title and structural section.
- **Fallback**: Multimodal visual content description.
- *Example*: `Agentic-AI-Architecture-Diagram.png`

---

## 2. Workflows

### Single File Renaming
1. User requests renaming an active attachment or embedded file.
2. Read the file content or enclosing note context.
3. Infer the canonical standard name.
4. Present proposed name to user.
5. Upon confirmation, rename the file with the host's file tools, search Markdown notes for every link to the full old filename with its extension (`old-name.pdf`), whether it is a wikilink or embed (`[[old-name.pdf]]`, `![[old-name.pdf]]`, `[[Folder/old-name.pdf]]`) or a Markdown link (`](old-name.pdf)` or a path ending in it), and update all matching references.

### Batch Renaming
1. User requests batch renaming across the attachments folder.
2. List the files in the attachments directory using the host's file tools.
3. For each non-standard or hash-named attachment:
   - If embedded in a note: derive name from enclosing context.
   - If PDF/doc: extract author, year, title metadata from document header.
   - If image: derive descriptive label from visual context.
4. Present old-to-new proposal table.
5. Upon user confirmation, execute the batch renames with the host's file tools, search Markdown notes for every link to the full old filename with its extension (`old-name.pdf`), whether it is a wikilink or embed (`[[old-name.pdf]]`, `![[old-name.pdf]]`, `[[Folder/old-name.pdf]]`) or a Markdown link (`](old-name.pdf)` or a path ending in it), and update all matching references.

---

## 3. Invariants & Rules

1. **User Gate**: Always present the proposal table and obtain confirmation before mutating filenames.
2. **Link Preservation**: Search for every link to the full old filename with its extension (wikilinks, embeds, folder-prefixed links and Markdown links) and update each one whenever an attachment is renamed so links in notes remain unbroken.
3. **Character Sanitization**: Disallow invalid filename characters (`?`, `!`, `/`, `\`, `*`, `"`, `<`, `>`). Replace spaces with hyphens.

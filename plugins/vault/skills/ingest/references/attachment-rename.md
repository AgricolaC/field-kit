# Attachment Renaming Protocol

Standardize attachment filenames (PDFs, images, office documents) to consistent vault conventions and keep every referencing wikilink or markdown link intact.

---

## 1. Naming Conventions

### 1.A Source Documents (PDFs, Office Documents)
Schema: `Author-Year_Title.ext`
- **Author:** Lead author's surname (or organization when no individual author exists).
- **Year:** Four-digit publication year (`YYYY`).
- **Title:** Short descriptive title, words hyphen-separated.
- *Example:* `Author-2024_Short-Document-Title.pdf`

### 1.B Images & Diagrams
Schema: `Context-Description.ext`
- **Primary:** Derived from the enclosing note title and section heading.
- **Fallback:** Concise visual content description.
- *Example:* `Agentic-Architecture-Overview.png`

---

## 2. Workflows

### Single File Renaming
1. Inspect the attachment metadata or the note that embeds it.
2. Derive the canonical name and search the vault for all inbound references (`grep -rn "<old_filename>" "<vault_path>"`).
3. Present the proposed rename plus the list of referencing notes to update.
4. Upon operator confirmation:
   - Rename the file on disk (`mv` / `git mv`).
   - Update all referencing wikilinks (`![[old]]` -> `![[new]]`) and markdown links (`(attachments/old)` -> `(attachments/new)`) in the referencing notes.
   - Verify link health via `vault_cli.py lint --vault "<vault_path>" --json`.

### Batch Renaming
1. List files in the vault's attachment directory (from `.obsidian/app.json` `attachmentFolderPath` or `00_Inbox/attachments/`).
2. For each non-standard or hash-named attachment:
   - Check inbound embeds across vault notes to derive enclosing context.
   - For PDFs/docs, inspect document header/metadata for author, year, and title.
   - For images, derive a descriptive label from visual context.
3. Present an old-to-new proposal table including referencing note counts and **halt for confirmation**.
4. Upon confirmation, apply the renames and inbound link updates atomically, then run:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --json
   ```

---

## 3. Invariants

1. **Confirmation Gate:** Always present the proposal table before renaming files or editing inbound links.
2. **Zero Broken References:** Never rename an attachment without updating every referencing note and checking `vault_cli.py lint`.
3. **Filename Sanitization:** Strip invalid characters (`?`, `!`, `/`, `\`, `*`, `"`, `<`, `>`, `:`) and replace spaces with hyphens.

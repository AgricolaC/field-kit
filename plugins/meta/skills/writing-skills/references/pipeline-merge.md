# Multi-Skill Semantic Reconciliation & Merge

Operational protocol for merging two or more overlapping skills into a unified, high-cohesion Topology C module while preserving all inbound links and domain invariants.

---

## 1. Trigger & Scope

Use when:
- Multiple skills address the same domain surface (e.g., multiple books on systems dynamics, overlapping test frameworks, or fragmented frontend practices).
- Skill fragmentation increases context routing ambiguity and cognitive search cost.
- Consolidating thin or partial skills into a single authoritative deep module.

---

## 2. Invariants for Multi-Skill Consolidation

1. **Topology C Ceiling:** The consolidated root `SKILL.md` must not exceed 150 lines. Auxiliary procedures and reference theories must be factored into sibling files (`cheatsheet.md`, `patterns.md`, `glossary.md`, `references/`).
2. **Inbound Link Preservation:** Before deleting deprecated skill directories, sweep the entire repository for references to their slugs and update all links to point to the new consolidated destination.
3. **Glossary Union & Terminology Disambiguation:** Reconcile conflicting terminology into a single canonical `glossary.md`. Identify and document anti-synonyms.
4. **Mechanical Script Consolidation:** Merge any overlapping CLI scripts in `scripts/`, retaining complete test suites in `scripts/tests/`.

---

## 3. The 5-Stage Merge Workflow

```
[2+ Overlapping Skills] ──> Stage 1: Surface Inventory & Mechanism Matrix
                                 │
                                 ▼
                            Stage 2: Author Consolidated Topology C Module
                                 │
                                 ▼
                            Stage 3: Repository-Wide Inbound Reference Sweep
                                 │
                                 ▼
                            Stage 4: Retire Deprecated Slugs
                                 │
                                 ▼
                            Stage 5: Deterministic CI & Link Verification
```

### Stage 1: Surface Inventory & Mechanism Matrix
1. List all source skills to be merged: `Skill A`, `Skill B`, etc.
2. Build an internal mechanism matrix:
   - Identify unique invariants from each skill.
   - Identify common patterns and deduplicate them.
   - Identify unique code scripts or CLI tools.

### Stage 2: Author Consolidated Topology C Module
Scaffold the target skill directory:
```
plugins/<target-plugin>/skills/<unified-slug>/
├── SKILL.md          # Unified router & core workflow (<= 150 lines)
├── cheatsheet.md     # Merged 1-page quick reference & heuristics
├── patterns.md       # Consolidated code & implementation patterns
├── glossary.md       # Unified domain terms and anti-synonyms
├── references/       # In-depth reference files from all source skills
└── scripts/          # Merged tools and unit tests
```
If the merged skill is text-derived, update the `provenance` block in frontmatter with comma-separated sources:
```yaml
provenance:
  mode: research-synthesis
  grounded: false
  source: "Author A (Year), Author B (Year)"
```

### Stage 3: Repository-Wide Inbound Reference Sweep
Search across the entire repository for all occurrences of the deprecated slugs:
```bash
git grep -n "old-slug-a"
git grep -n "old-slug-b"
```
Update all occurrences:
- Markdown links (`[old-slug-a](...)` $\to$ `[unified-slug](...)`).
- Mentions in `plugins/shelf/reading-list.md`.
- Router skill mappings in `core:flow` or functional routers.
- Documentation and specs referencing the old slugs.

### Stage 4: Retire Deprecated Slugs
Delete the deprecated skill directories:
```bash
rm -rf plugins/<plugin>/skills/<old-slug-a>
rm -rf plugins/<plugin>/skills/<old-slug-b>
```

### Stage 5: Deterministic CI & Link Verification
Run repository gates to ensure zero broken links, clean manifests, and valid provenance:
```bash
fk-run bin check-manifests
fk-run bin check-provenance
fk-run bin check-agent-rules
```
Confirm all tests pass and zero orphaned links remain.

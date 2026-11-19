---
name: relational-mesh
description: "Manage personal relationships, contact cards, touchpoint cadences, and meeting backlink mesh. Explicit-only; invoke with /relational-mesh <person>."
disable-model-invocation: true
---

# Relational Mesh Protocol

Operational protocol for managing contacts, meeting rollups, cadences, and relational graph hygiene in `50_Personal/People/`.

---

## 1. Core Principles & Seam Architecture

1. **Zero-Friction Invariant:** The machine absorbs 100% of backlink indexing and interaction rollups. Never manually copy-paste meeting notes or timestamps into person markdown files.
2. **Single Source of Truth:** Interaction logs live where the interaction occurred (`40_Journal/` for daily encounters or `30_Academic Operations/` / `60_Projects/` for formal meetings).
3. **Automated Cadence Alerts:** Cadences (`cadence: <N>`) are audited deterministically via `python3 .understory/scripts/horizon.py`.

---

## 2. Interaction Logging Convention

To link an interaction or meeting to any person note, add their wikilink to the frontmatter of the journal or meeting note:

```yaml
---
type: meeting # or journal
date: 2026-10-07
project: "Master Thesis"
people:
  - "[[Elena Rossi]]"
  - "[[Prof. Marco Bianchi]]"
summary: "Finalized simulation parameters for battery degradation model."
---
```

*Note:* Both `people: []` and `attendees: []` are supported by the Dataview backlink query in `50_Personal/People/<Name>.md`.

---

## 3. Contact Intake Protocol

When adding a new person to the vault:

1. **Path:** `50_Personal/People/<Name>.md`.
2. **Creation:** Create `50_Personal/People/<Name>.md` directly with the frontmatter schema below.
3. **Frontmatter Invariants:**
   - `type: person`
   - `orbit`: `0` (Public/Parasocial), `1` (Functional/Advisory), `2` (Peer/Circle), `3` (Core/Domestic).
   - `resolution`: `alpha` (Surface), `beta` (Behavioral sample), `gamma` (Longitudinal).
   - `relationship-type`: `partner`, `immediate-family`, `close-friend`, `academic-peer`, `faculty-advisor`, `collaborator`, `extended-network`, `mentor`.
   - `cadence`: integer days (default: `partner: 1`, `family: 2`, `close-friend: 14`, `academic-peer: 14`, `faculty-advisor: 21`, `extended-network: 30`).
   - `last-contact`: `YYYY-MM-DD`.
4. **Embedded Dataview Queries:** Include these blocks in the body of `50_Personal/People/<Name>.md` to surface interactions and tasks automatically:

   ```dataview
   TABLE date, project, summary
   WHERE contains(people, this.file.link) OR contains(attendees, this.file.link)
   SORT date DESC
   ```

   ```dataview
   TASK
   WHERE !completed AND (contains(text, this.file.name) OR contains(tags, "#discuss/" + lower(replace(this.file.name, " ", "-"))))
   ```

---

## 4. Agendas & `#discuss/<person>` Tasks

To tag an actionable topic or question for your next conversation with someone, add a markdown task anywhere in the vault with their name or tag:

```markdown
- [ ] Review chapter 3 methodology assumptions [[Prof. Marco Bianchi]]
- [ ] Discuss apartment lease renewal #discuss/elena-rossi due 2026-10-15
```

The person note's embedded Dataview query automatically surfaces incomplete tasks matching their name or `#discuss/<kebab-name>`.

---

## 5. Touchpoint Recalibration

When reviewing cadences or preparing for a check-in:
1. Run `python3 .understory/scripts/horizon.py` to identify stale contacts (`days_since_contact > cadence`).
2. Open `50_Personal/People/<Name>.md` to inspect the Dataview interaction rollup and open agenda tasks.
3. If deep behavioral attunement or communication calibration is needed, load the [dimensional profiler](references/dimensional-profiler/index.md) and follow its playbooks.

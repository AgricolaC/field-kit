# Interview branches

One branch per repository type. Each adds questions the foundation cannot ask.
Offer candidates; record the selection. Skip any branch question the human
waves off — a skipped question is a section that does not appear.

## Library or package
- Who consumes this, and what breaks for them when the interface changes?
- What is the public surface, and what is deliberately internal?
- Which runtime and version floor must it hold?

## Application or service
- What is the deploy path, and what does a rollback cost?
- Which data is irreplaceable if a migration goes wrong?
- What must stay available while it is being changed?

## CLI or developer tool
- What does it do when invoked wrong, and does it fail closed?
- Which files or directories does it write, and where?
- Is it safe to run twice?

## Research, notes, or knowledge base
- What makes an entry finished rather than in progress?
- How are entries found later — search, links, folders?
- What entries must remain immutable against agent edits?

## Agent tooling, skills, or prompts
- What does a regression look like, given output varies run to run?
- Which behaviours are contracts, and which are current defaults?
- How is a change verified without a deterministic test?

## Prototype or spike
- What question is this answering, and what happens to it once answered?
- What is deliberately not built?

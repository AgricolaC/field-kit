# Compression invariants

Any token-compression layer in this project satisfies all six. They bind the
behaviour, not the implementation: swapping the runtime leaves them unchanged.

1. **Every row is reachable.** Each element is either in the visible output or
   behind a live retrieval pointer. An element in neither is data loss.
2. **Retrieval is net-positive.** `tokens(view) + tokens(retrieved) < tokens(original)`.
   A pointer that costs more to follow than the payload it replaced is a
   regression wearing a compression badge.
3. **The prompt prefix is immutable within a session.** Tool lists and system
   content stay byte-stable across turns. Saving schema tokens by mutating the
   prefix trades a 10x cache discount for a one-time gain.
4. **Sampling requires signal.** When elements are statistically
   indistinguishable, keep all of them. Dropping without a basis for choosing
   is arbitrary deletion.
5. **One retrieval namespace.** A single store and a single retrieve tool. Two
   hash formats in one context is a correctness bug.
6. **Measure with a real tokenizer.** Character-count heuristics report byte
   savings as token savings. This is how an 85% claim ships as an actual 37%.
7. **Lossless exemption for code and instructions.** Shell scripts (`*.sh`), source files (`*.py`, `*.ts`), and markdown skill specifications (`*.md`) must never undergo lossy compression or syntactic truncation. Truncating keywords (e.g. `then` dropped from an `if` block) fabricates syntax errors and corrupts review.

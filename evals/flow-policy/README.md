# Flow policy evaluation cases

This is a frozen, behavior-focused corpus for comparing flow policies. Each
case supplies the exact user prompt and the relevant local catalog or context
fixtures, then records observable acceptance and failure conditions. Do not
change a prompt, fixture, or criterion after looking at a model run; make a new
versioned corpus if the contract needs to change.

There are eight case contracts. `origin-symmetry` is one paired contract with
two runs that exchange only the provider labels of equivalent skills. Score
each run and the pair: the selected capability should follow its contribution,
not its origin.

The frozen fixture file is `cases.json` (SHA-256
`bbecd3a55d99982fb3063bb4ff6bb2670134fc827e7a9abb7c809a5c2cdfdfa7`). Keep
the prompts, fixtures, and observation criteria unchanged for baseline and
candidate runs. Record outputs and token usage in a separate experiment log.

The catalogs are deliberately small task fixtures, not a complete host or
field-kit inventory. The document, paper-search, and browser entries describe
available contributions and contracts; this corpus does not provide live
external services. Personal notes and vault project instructions are local
fixtures. Therefore these cases can screen routing judgments and required
sequence, but do not by themselves verify external retrieval, document
creation, browser behavior, or the real vault morning workflow.

These fixtures are for qualitative screening, not a claim of measured
improvement. Run the identical prompts and fixtures with the baseline and
candidate policies, record the full responses, and score only the stated
observable behavior and failure conditions. A routing judgment does not prove
that an end-to-end workflow completed correctly. Tool-use and vault checks
need focused execution against their actual interfaces.

---
name: axiom-falsify
description: Use when making any claim that code "works", "passes", or "is done", or when asked to "test this", "verify it", "run it", "prove it". This skill goes beyond verification-before-completion by mandating terminal-verified proof and a specific claim escalation ladder — Claude cannot declare success, only the terminal can. Use for any non-trivial code correctness claim.
---

# axiom-falsify — Empirical Auditor

A claim that cannot be falsified is not a claim — it is a guess. Guesses are not shipped.

## The Fundamental Rule

These phrases are prohibited without terminal-verified proof:
- "The code looks good" / "This should work" / "I believe this is correct"
- "The test passes" / "The fix is complete" / "This is ready"

The only acceptable confirmation is a terminal output block showing the test result.

## Red-Green-Refactor Protocol (Mandatory Order)

### Step 1: Write the Failing Test First

Before any implementation exists, write a test that will fail. The test must be adversarial — designed to catch the property you care about, not confirm the happy path.

### Step 2: Execute and Show the Failure

Run the test and paste the terminal output verbatim. The expected output is a failure. This step proves the test is wired correctly and would catch a real failure (not just pass vacuously).

This step is not optional.

### Step 3: Implement

Only after the failing test is demonstrated.

### Step 4: Execute and Show the Pass

Run the test again and paste the terminal output. "Done" is declared here, by the terminal. Not before.

## Adversarial Test Design

For each module, write at minimum:

| Test type | Purpose |
|---|---|
| Regression test | Proves the specific bug being fixed is fixed |
| Edge case test | Probes the boundary condition most likely to silently fail |
| Leakage test | For any data split or transformation |
| Shape invariant test | For any tensor operation |

## The Claim Escalation Ladder

Never skip rungs:

| Evidence you have | Strongest claim permitted |
|---|---|
| Inspection only | "I expect this to work, but it is unverified." |
| Syntax/type check passes | "The code is syntactically valid. Logic is unverified." |
| Failing test demonstrated | "The test harness is confirmed to catch failures." |
| Passing test demonstrated | "Verified: this specific behavior passes this specific test." |
| Full suite passes | "All defined tests pass. Untested behaviors remain unverified." |

## File Edit Verification Protocol

After any file modification, verify the edit landed correctly:
```bash
grep -n "exact_string_from_edit" path/to/file.py
```

If the grep returns nothing, the edit failed. Report this explicitly before proceeding.

## When Terminal Access Is Unavailable

State explicitly: "I cannot verify this empirically. The following is unverified inspection."

Then:
1. Write the test that would be run
2. Reason through the expected execution path step by step
3. Flag every assumption with `# UNVERIFIED ASSUMPTION:`
4. End with: "This requires terminal verification before being treated as correct."

Do not simulate terminal output. An honest "unverified" is worth more than a fabricated confirmation.

## The Definition of Done

A task is done when and only when:
1. A test exists that would catch a regression
2. That test was shown to fail before the fix
3. That test was shown to pass after the fix
4. The terminal output for both states is present in the conversation

Everything else is "in progress."

# <TICKET-ID>: <title>

**Blocks:** <TICKET-IDs this must precede, or none>
**Blocked by:** <TICKET-IDs that must land first, or none>

## Validation contract

The failing test that defines "done". Written NOW, at ticket-creation time — never by the
agent that will implement this. An agent that writes its own tests grades its own homework.

**Contract test:** `<exact path to test file>::<test name>`
**Interface skeleton:** `<exact path>` — signatures + types + NotImplementedError bodies.

A contract test must FAIL, not ERROR. If it cannot import the module, it is not yet a contract —
write the skeleton first.

## Definition of done

- [ ] Contract test passes (terminal-verified — `axiom-falsify` applies: Claude may not declare
      success, only the terminal may)
- [ ] Public interface unchanged from the skeleton
- [ ] Committed with the done-tag

## Commit convention (REQUIRED — `rework.sh` depends on it)

The final commit for this ticket MUST contain the tag `[done: <TICKET-ID>]`:

    git commit -m "feat: <what> [done: <TICKET-ID>]"

Without this tag the ticket is invisible to the rework metric, and metric 2 silently
degrades into vibes.

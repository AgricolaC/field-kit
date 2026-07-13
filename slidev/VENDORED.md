# slidev is VENDORED — it is not ours

This plugin is third-party code, copied into this repo. **Do not evolve it as if it were yours.**
`axiom-compounder` and the rest of the kit's authoring skills should skip this directory.

| | |
|---|---|
| **Upstream** | https://github.com/rhuss/cc-slidev |
| **Author** | Roland Huss (`cc-slidev@ro14nd.de`) |
| **License** | MIT |
| **Version snapshotted** | 0.1.0 |
| **Vendored on** | 2026-07-13 (commit `0656d21`) |
| **Upstream commit** | *unknown* — see "How it got here" |

## How it got here

It was installed from a **local directory**, not from upstream:

```
slidev-dev-marketplace -> directory:
  ~/BerkCalisir/School&Career/school-docs/current-courses/
    Geometric Learning, Time-Variant Data analysis, and Anomaly Detection/cc-slidev
```

That directory **no longer exists.** It was swept into claude-kit during the 2026-07-13 rescue
because it was in the same fragile position as axiom: alive only in a plugin cache, one
`claude plugin uninstall` from gone. The rescue was correct — this copy is now the only one.

But it also means **the upstream commit this was forked from is unrecoverable**, and the copy may
already carry local edits. Treat any diff against upstream as *unexplained*, not as *our changes*.

## The drift problem

A vendored fork does not receive upstream fixes. This copy will silently fall behind
`rhuss/cc-slidev` forever, and nothing in this repo will tell you.

## The exit

Upstream publishes a marketplace: **https://github.com/rhuss/cc-rhuss-marketplace**.

So this vendoring is now *optional*, and probably shouldn't continue. The cleaner arrangement:

```bash
claude plugin marketplace add rhuss/cc-rhuss-marketplace
claude plugin install slidev@cc-rhuss-marketplace
```

then drop `slidev/` from this repo and its entry from `.claude-plugin/marketplace.json`. A
marketplace catalog may reference plugins from other repositories — the catalog entry can point at
Roland's repo directly, and you get his updates instead of owning his maintenance.

**Before doing that**, diff this copy against upstream. If it has local edits made for coursework,
they will be lost, and this file's whole point is that nobody currently knows whether it does.

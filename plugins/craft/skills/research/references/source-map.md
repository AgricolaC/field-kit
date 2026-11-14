# Where primary sources live

Entry points by domain. Each names the place the Tier 1 artifact actually sits, rather than a search engine indexing commentary about it. Reach for the row matching the question; skip the rest.

## Software and protocols

- **Installed source first.** `node_modules/<pkg>`, `site-packages/`, `$GOPATH/pkg/mod`, vendored trees. The code that runs beats the repo's `main` branch, which is a different program.
- **Pin the version before quoting**: `npm view <pkg> versions`, `pip index versions <pkg>`, `go list -m -versions`, the lockfile.
- **GitHub at the tag**, not the default branch. The test directory states intended behavior; `git log -S<symbol>` finds the commit where behavior changed; the merged PR carries the rationale the changelog compressed away.
- **RFCs**: `datatracker.ietf.org`. Status decides weight: Proposed Standard, Internet-Draft, and Obsoleted are not interchangeable.
- **Web platform**: `spec.whatwg.org` (living), `w3.org/TR` (Recommendation vs Working Draft), `wpt.fyi` for what browsers actually pass, `caniuse.com` for support data.

## Empirical science

- **arXiv, bioRxiv, medRxiv** for preprints (unreviewed, and graded accordingly).
- **OpenReview** for the reviews themselves, which frequently name the weakness the abstract hides.
- **Semantic Scholar** or Scholar "cited by" for forward chasing.
- **Retraction Watch** and the publisher's own page for corrections, before citing anything.
- **Papers with Code** and the paper's repository for whether the result reproduces.

## Medicine and health

- **PubMed / PMC** for the report, **Cochrane Library** for synthesis.
- **ClinicalTrials.gov** for the preregistered outcome. Comparing it against the published outcome is the cheapest integrity check available.
- **Regulator labels**: DailyMed and Drugs@FDA, EMA's EPAR.
- **Guidelines**: NICE, USPSTF, WHO.

## Law, regulation, and policy

- **US**: eCFR and the Federal Register for rules, Congress.gov for statute, CourtListener/RECAP for filings and dockets.
- **EU**: EUR-Lex, reading the consolidation date on the consolidated text.
- **UK**: legislation.gov.uk, with the "changes to legislation" banner read rather than dismissed.

## Markets, vendors, and products

- **SEC EDGAR** for filings. A company's investor deck is Tier 2 about itself.
- **Vendor pricing pages** are Tier 1 for list price on the date read, and nothing thereafter.
- **A benchmark you ran, method published**, outranks every vendor comparison.

## Standards, exams, and institutions

- The **issuing body's own specification**, current edition, downloaded rather than summarized.
- **Official practice material** from that same body.
- **Institutional archives, minutes, and annual reports** for how a body behaved, as against how it describes itself.

## Historical and archival

- **Wayback Machine** for what a page said on a date. Cite the snapshot URL: it is itself a stable locator, which the live URL is not.
- **National archives, institutional repositories, digitized originals** over modern retellings.

## When no source will answer

Ask the accountable party directly (a maintainer issue, a support ticket, a regulator's enquiry line) and cite the reply with its date. An answer from the owner is Tier 2. An answer from a forum is Tier 3.

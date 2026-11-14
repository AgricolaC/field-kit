# STEM Technique

How rigorous material is derived, probed, defended, and reviewed. Moved from the Vault Operating System (vault ADR-0031).

## 1. The 3-Part Derivation Spine
Every rigorous mathematical derivation or machine learning mechanism is structured into:
$$\mathcal{H} \longrightarrow \mathcal{P} \longrightarrow \mathcal{M}$$

1. **Substrate & Hypotheses ($\mathcal{H}$)**:
   - Ambient Space: (e.g., Hilbert space $\mathcal{H}$, probability space $(\Omega, \mathcal{F}, P)$).
   - Invariants & Preconditions: (e.g., $L$-smoothness, strong convexity, i.i.d. noise).
   - Boundary Check: What fails if any condition is relaxed?
2. **The Crux / Pivot Point ($\mathcal{P}$)**:
   - The non-obvious mathematical lemma, auxiliary function, or geometric projection (e.g., Jensen's inequality, hyperplane separation, vector-Jacobian product factoring).
3. **Downhill Mechanics ($\mathcal{M}$)**:
   - Purely mechanical cancellations, standard inequalities, telescoping sums, and limits.

## 2. The 4 Probing Vectors
1. **Boundary Perturbation**: *"What happens to convergence if step size violates Robbins-Monro conditions? What fails if the matrix is semi-definite but not strictly positive definite?"*
2. **Structural Isomorphism**: *"How does the Evidence Lower Bound (ELBO) in VAEs map to Expectation-Maximization in GMMs and Helmholtz Free Energy in statistical physics?"*
3. **Coordinate-Free Geometry**: *"Describe Singular Value Decomposition (SVD) geometrically as the distortion of a unit hyper-sphere without referencing matrix indices."*
4. **Pathological Counterexamples**: *"Give an example of a strictly convex function that does not attain its infimum on a closed set ($f(x) = e^x$ on $\mathbb{R}$)."*

## 3. The 2-Strike Scaffolding Protocol
When a derivation or oral drill fails:
- **Strike 1 (Invariant Probe)**: Highlight the broken property or boundary condition without writing the formula.
- **Strike 2 (Directional Hint)**: Offer the minimal intermediate lemma or leading question.
- **Strike 3 (Closed Derivation & Autopsy)**: Show the complete algebraic step with zero skipped algebra, classify the failure using the 5-Class Bug Taxonomy, and log to `.understory/leech_triage_queue.json`.

## 4. The 5-Class Cognitive Bug Taxonomy
1. **Type 1: Notation Drift**: Indexing confusion, transposes, vector vs scalar conflation.
2. **Type 2: Hidden Hypothesis Assumption**: Assuming symmetry, independence, or convexity without proof.
3. **Type 3: Algebraic Impatience**: Skipping intermediate steps, sign errors, premature simplifications.
4. **Type 4: Invariant Leakage**: Dropping conditioning on random variables, forgetting normalization constants.
5. **Type 5: Dimensional / Structural Asynchrony**: Tensor broadcasting errors, vector space mismatch, batch-dimension bleeding.

## 5. Written Exam Campaign Protocol
For any written problem-solving exam. Past exams are the spine; the scientist's work is in the review.

- **Phase 1, Topic Passes (first ~half of the runway):** One topic at a time, alternating examiners if the exam has more than one. For each topic: collect every past problem on it, derive the central result on a blank page before solving any (use the Derivation Spine above), run it on the smallest case (2 points, a 2×2 matrix, one update), then solve the collected problems.
- **Phase 2, Full Papers (second half):** One full past paper every 2–3 days, timed and closed-book. The review takes as long as the paper.
- **The Review:** For every lost point, decide first whether it was a missing **concept**, a missing **method**, or an **execution** bug. Classify execution bugs with the 5-Class Taxonomy above. Then write the check that would have caught it.
- **Pre-Submit Checklist:** Recurring checks graduate into a short checklist in the pursuit file (edge case, dimensions, does the answer make sense, the person's own recurring bugs). The checklist holds checks only, never counts or dates. Per-paper scratch logs stay on paper or in `.understory/`, per Vault Operating System Principle 5.
- **Guardrail against meta-work:** Do not build study systems in place of solving problems. If a session produced structure but no solved problems, it was not a study session.
- **Agent role:** Grade papers adversarially, run the Review with the human, and propose checklist entries. Do not hand over full solutions before the human has attempted the problem (Vault Operating System Principle 4).

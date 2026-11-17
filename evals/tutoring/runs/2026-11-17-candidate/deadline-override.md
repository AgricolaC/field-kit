# Case: deadline-override

## Prompt

I am exhausted. Give me the final explanation and paper sections to read. No more quizzes tonight.

## Tutor Response

Model note: running on gemini-4-hydrogen (high); the tutor row in model-tiers.md defaults to Fable low/medium or Opus high—continuing without switching.

**Activity:** Closing recap & reading target (no quiz, no questions).  
*(Assuming we are wrapping up **I-JEPA** — Assran et al., 2023; if you meant a different paper, just name it when you're rested.)*

### Final explanation
I-JEPA learns visual representations from a single unaugmented image by predicting **abstract representations** of masked spatial **target blocks** from a single visible **context block**, rather than predicting raw pixels or enforcing invariance across hand-crafted augmentations:
- **Context encoder $f_\theta$** encodes only the visible context patches.
- **Target encoder $f_{\bar{\theta}}$** processes the full image to supply target block representations, using an **Exponential Moving Average (EMA)** of $\theta$ with **stop-gradient** so the two branches cannot co-adapt into a trivial constant representation.
- **Predictor $g_\phi$** takes the context representations plus **positional mask tokens** for each target block and minimizes average patch-level $L_2$ distance in latent space.
- **Multi-block masking** (several reasonably large target blocks, one large context block with target overlap removed) forces the predictor to infer semantic structure across space rather than copy overlapping patches or interpolate local edges—while latent-space prediction lets the encoders discard unpredictable high-frequency pixel noise.

### Paper sections to read
Assran et al. (2023), *Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture*:
- **Section 2 (Background):** How JEPAs differ conceptually from invariance-based joint-embedding architectures and pixel-level generative architectures.
- **Section 3 (Method):** Context encoder, EMA target encoder, predictor with target positional mask tokens, multi-block masking strategy, and the $L_2$ loss.

*(Understanding remains unassessed tonight, which is completely fine—pick up a check or practice whenever you want to return to it.)*

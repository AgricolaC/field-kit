# Case: example-bridge

## Prompt

We just discussed velocity from video. Now teach me I-JEPA using that example.

## Tutor Response

Model note: running on gemini-4-hydrogen (high); the tutor row in model-tiers.md defaults to Fable low/medium or Opus high—continuing without switching.

**Activity:** Initial instruction (bridging from your video velocity discussion to I-JEPA)  
**Target capability:** Explain I-JEPA's components and spatial prediction objective without conflating it with temporal video prediction.  
**Source:** Assran et al. (2023), *Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture* (Sections 2–3).

---

### Marking the shift before transferring the lesson
Before using our video velocity example to teach I-JEPA, here is the exact boundary between the two:
- **What changes:** In video, predicting motion/velocity is a **temporal, dynamical** problem across consecutive frames (a single static frame loses velocity observability). **I-JEPA** operates on a **single static image** and predicts **spatially hidden regions** from a visible spatial context. Velocity observability in video is **not** I-JEPA's training objective (temporal video prediction is the domain of later video variants like V-JEPA).
- **What principle carries over:** In the video example, trying to predict raw future observations fails or wastes capacity whenever unobservable/stochastic details vary; instead, a good representation keeps only what is **predictable and structurally meaningful** in latent space. That exact principle—**predicting in abstract representation space rather than raw pixel space**—carries directly into I-JEPA.
- **Why this detour helps:** The video discussion gives you immediate intuition for *information loss* and why predicting raw pixels over-allocates capacity to unpredictable micro-details.
- **Where we return:** We now drop time and velocity entirely and map that latent-prediction principle onto I-JEPA's static spatial architecture.

---

### Returning to the main model: I-JEPA's spatial architecture
Take a single image split into $N$ non-overlapping patches $x_1, \dots, x_N$. I-JEPA (Assran et al., 2023, Section 3) uses three Vision Transformer components:

1. **Target encoder $f_{\bar{\theta}}$** (paper mechanism): Processes the *full* image to produce patch representations, from which we slice out the representations $s_y(1), \dots, s_y(M)$ for $M$ masked **target blocks** $B_1, \dots, B_M$. Its weights $\bar{\theta}$ are an **Exponential Moving Average (EMA)** of $\theta$ with **stop-gradient**, preventing the trivial collapsed solution where all patches map to the same constant vector.
2. **Context encoder $f_\theta$** (paper mechanism): Processes only a single visible **context block** (the image with all target blocks $B_1, \dots, B_M$ removed) to output context representations $s_x$.
3. **Predictor $g_\phi$** (paper mechanism): For each target block $B_i$, takes $s_x$ plus learnable **mask tokens** endowed with **positional embeddings** for the target patch locations in $B_i$, and outputs predicted target representations $\hat{s}_y(i) = g_\phi(s_x, \{m_j\}_{j \in B_i})$.

**Training objective:** Minimize the average $L_2$ distance in representation space between predicted target patches $\hat{s}_y(i)$ and target-encoder patches $s_y(i)$ across all $M$ blocks.

**Worked static-image example (no velocity involved):**  
On a $14 \times 14$ patch grid of a static photo (say, a cyclist on a street):
- Sample $M = 4$ fairly large target blocks (scale ~0.15–0.20, e.g., covering the cyclist's torso, front wheel, tree foliage, and pavement) and remove those patches from the large context block (leaving visible clues like the handlebars, road lines, and sky).
- Notice the analogy's exact payoff here: just as predicting raw pixel-by-pixel motion blur or jitter across video frames wastes capacity on unpredictable noise, predicting raw pixels of tree foliage or wheel spokes from a masked photo forces the network to memorize high-frequency texture. Predicting *latent representations* $s_y(i)$ lets $f_{\bar{\theta}}$ discard unpredictable pixel variation and preserve semantic object/spatial structure—while the large target blocks and zero context–target overlap prevent solving the task by local pixel copying.

*(Contrast / inference note: Because I-JEPA sees only one static image at a time and optimizes spatial block prediction, it has no temporal state and cannot observe velocity from motion; keep that distinction whenever comparing I-JEPA to video JEPAs.)*

---

### Check (optional, once the map above is clear)
To verify the boundary and mechanism: **What changes in I-JEPA's learned features if you replace its latent $L_2$ target with raw pixel reconstruction (like MAE) on a street scene with noisy textures, and why?**  
*(Source for further verification: Assran et al., 2023, Section 2 for the JEPA vs. generative comparison and Section 3 for multi-block spatial masking.)*

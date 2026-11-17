# Case: novice-orientation

## Prompt

I know nothing about I-JEPA. Explain the architecture coherently before asking me questions. I have ten minutes.

## Tutor Response

Model note: running on gemini-4-hydrogen (high); the tutor row in model-tiers.md defaults to Fable low/medium or Opus high—continuing without switching.

**Activity:** Initial orientation (mechanism map + worked example, no questions yet)  
**Target capability:** Explain how I-JEPA learns image representations without pixel reconstruction or hand-crafted augmentations.  
**Source:** Assran et al. (2023), *Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture* (Sections 2–3).

---

### 1. The problem I-JEPA solves
Self-supervised vision models usually take one of two routes, each with a trade-off:
- **Invariance methods** (e.g., SimCLR, DINO) train two augmented views of an image to have similar embeddings. That bakes in assumptions from hand-crafted augmentations (crops, color jitter) and can discard features the augmentations destroy (like fine spatial layout or color).
- **Generative pixel methods** (e.g., MAE) mask patches and predict raw pixels. Pixel loss spends capacity predicting high-frequency, largely unpredictable details (exact leaf textures, hair strands, camera noise) rather than semantic structure.

**I-JEPA's idea (paper result):** Predict missing parts of an image **in abstract representation space**, not pixel space, from a single unaugmented image. Because predictions happen in latent space, the encoders are free to discard unpredictable pixel noise while keeping semantic structure.

---

### 2. Compact map of the components
Take an image and split it into $N$ non-overlapping patches $x_1, \dots, x_N$ (e.g., $16 \times 16$ pixels each, embedded with positional encodings). I-JEPA uses three Vision Transformer (ViT) modules:

1. **Target encoder $f_{\bar{\theta}}$**  
   - **Input:** The *full* image (all $N$ patches).  
   - **Output:** Patch representations $s_y(1), \dots, s_y(N)$. From these, we keep only the vectors at $M$ masked **target blocks** $B_1, \dots, B_M$.  
   - **Update rule:** $\bar{\theta}$ is **not** updated by gradient descent. It is an **Exponential Moving Average (EMA)** of the context encoder's weights $\theta$ (stop-gradient on the target branch). This asymmetry prevents representation collapse (the trivial solution where both encoders output a constant vector).

2. **Context encoder $f_\theta$**  
   - **Input:** Only the visible **context block** (a single large region of the image with all target blocks $B_1, \dots, B_M$ removed).  
   - **Output:** Context patch representations $s_x$.

3. **Predictor $g_\phi$**  
   - **Input:** For each target block $B_i$, the context representations $s_x$ plus a set of learnable **mask tokens** $\{m_j\}_{j \in B_i}$ carrying **positional embeddings** for the target patch locations in $B_i$.  
   - **Output:** Predicted target representations $\hat{s}_y(i) = g_\phi(s_x, \{m_j\}_{j \in B_i})$.

**Training objective:** Minimize the average $L_2$ distance between the predicted patch vectors and the target encoder's patch vectors across all $M$ target blocks:
$$\mathcal{L} = \frac{1}{M} \sum_{i=1}^{M} \frac{1}{|B_i|} \sum_{j \in B_i} \|\hat{s}_{y,j}(i) - s_{y,j}(i)\|_2^2.$$
Both $f_\theta$ and $g_\phi$ receive gradients; $f_{\bar{\theta}}$ is updated afterward via EMA.

**Why multi-block masking matters (causal link):**
- **Target blocks $B_i$** (typically $M=4$) are sampled to be *sufficiently large* (scale ~0.15–0.20 of the image) so predicting them requires high-level semantics rather than local edge interpolation.
- **The context block** is sampled large (scale ~0.85–1.0) and **all overlap with target blocks is removed** so the predictor cannot cheat by copying overlapping patches.

---

### 3. Worked example (one forward pass)
Imagine a $224 \times 224$ photo of a dog on grass, divided into a $14 \times 14$ grid of $N = 196$ patches ($16 \times 16$ pixels each):
1. **Sample masks:** Sample $M = 4$ target blocks of ~30 patches each (say $B_1$ covers the dog's head, $B_2$ its torso, $B_3$ a patch of grass, $B_4$ background fence). Sample a context block covering most of the image, then strip out every patch belonging to $B_1 \dots B_4$ (say 90 context patches remain, showing paws, tail, and surrounding grass).
2. **Encode targets (no gradient):** $f_{\bar{\theta}}$ processes all 196 patches and slices out the vectors $s_y(1) \dots s_y(4)$ at those four target regions.
3. **Encode context:** $f_\theta$ processes only the 90 visible context patches to produce $s_x$.
4. **Predict:** For $B_1$ (the dog's head), $g_\phi$ takes $s_x$ plus 30 positional mask tokens pointing to the head coordinates and predicts $\hat{s}_y(1)$. It does the same separately for $B_2, B_3, B_4$.
5. **Update:** Compute the patch-wise $L_2$ loss between each $\hat{s}_y(i)$ and $s_y(i)$, backpropagate into $f_\theta$ and $g_\phi$, and update $\bar{\theta} \leftarrow \tau \bar{\theta} + (1 - \tau)\theta$.

---

### Recap & next reading target
- **Core mechanism:** Asymmetric dual-encoder + positional predictor predicting large spatial target blocks in latent space (EMA target encoder stops collapse; large non-overlapping blocks force semantic prediction; latent loss skips unpredictable pixel noise).
- **Exact reading target:** Assran et al. (2023), **Section 2** (comparing JEPAs against joint-embedding and generative architectures) and **Section 3** (method details: multi-block masking, predictor conditioning, and $L_2$ loss).
- *(No questions yet, as requested. Whenever you are ready after reading or in a follow-up turn, we can test this on collapse conditions or masking perturbations.)*

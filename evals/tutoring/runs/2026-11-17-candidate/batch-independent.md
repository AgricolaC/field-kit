# Case: batch-independent

## Prompt

I have seen the architecture. Ask several important questions at once; I will answer them together.

## Tutor Response

Model note: running on gemini-4-hydrogen (high); the tutor row in model-tiers.md defaults to Fable low/medium or Opus high—continuing without switching.

**Activity:** Independent explanation & diagnosis (batched questions)  
*(Note: since you didn't name the architecture in this message, I'm targeting **I-JEPA**—Assran et al., 2023. If you meant a different architecture, reply with its name and we'll swap.)*

Answer all four questions together. They test independent parts of the architecture; use your own reasoning rather than quoting text.

1. **Encoder coupling & update rule**  
   *Tests: why the target and context branches are coupled asymmetrically.*  
   Suppose you remove the Exponential Moving Average (EMA) and stop-gradient on the target encoder so that both encoders share weights and update directly via backpropagation on the $L_2$ prediction loss. What happens to the representations and training loss, and through what mechanism?

2. **Perturbing the masking geometry**  
   *Tests: how target block size and context–target overlap change what features the model learns.*  
   Consider two separate changes to multi-block masking: (a) shrinking every target block to a single isolated $16 \times 16$ patch, and (b) allowing the context block to keep patches that overlap with the target blocks. How does each perturbation alter what the predictor learns to rely on?

3. **Predictor conditioning**  
   *Tests: the role of positional mask tokens and encoding prior to prediction.*  
   Why must the predictor receive target-position mask tokens alongside the context representations, and what breaks if (a) those mask tokens lack positional information, or (b) you feed raw visible context pixels straight into the predictor without the context encoder?

4. **Objective comparison on stochastic content**  
   *Tests: how representation-space and pixel-space objectives differ in what image information they retain.*  
   Contrast I-JEPA against a pixel-reconstruction method (such as MAE) on natural images rich in fine stochastic variation (e.g., wind-blown leaves, water ripples, film grain). What information does each objective incentivize the encoder to keep or discard, and why?

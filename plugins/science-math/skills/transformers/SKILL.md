---
name: transformers
description: "State-of-the-art Natural Language Processing and foundation models using HuggingFace Transformers. Use for text classification, generation, tokenization, embeddings, fine-tuning with Trainer/SFTTrainer, PEFT/LoRA parameter-efficient adaptation, quantization (bitsandbytes), and model inference."
disable-model-invocation: true
---

# HuggingFace Transformers

Foundation model and NLP engineering framework providing pretrained transformers, tokenization pipelines, parameter-efficient fine-tuning (PEFT/LoRA), and efficient inference quantization.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Auto Classes & Exact Checkpoints**: Never hardcode specific architecture classes. Use `AutoModelForCausalLM`, `AutoModelForSequenceClassification`, and `AutoTokenizer` paired with explicit model checkpoint IDs and revisions.
2. **Tokenizer Pad Token Invariant**: Many generative models (e.g. LLaMA) lack an explicit pad token. Always set `tokenizer.pad_token = tokenizer.eos_token` and configure `padding_side="left"` for batch generation.
3. **Memory & Quantization Budgeting**: For models $\ge 7\text{B}$ parameters, use `device_map="auto"` with `torch_dtype=torch.bfloat16`. Use `BitsAndBytesConfig(load_in_4bit=True)` to fit on consumer GPUs.
4. **Parameter-Efficient Tuning (LoRA)**: Prefer LoRA/QLoRA via the `peft` library over full-parameter fine-tuning for safety, memory efficiency, and weight versioning.

---

## Quick Reference Pattern

```python
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

model_id = "meta-llama/Llama-3.2-3B-Instruct"

# 1. 4-bit quantization config
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16
)

# 2. Load tokenizer and quantized model
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto"
)

# 3. Generate response with explicit stop conditions
inputs = tokenizer("Scientific question: ", return_tensors="pt").to("cuda")
outputs = model.generate(
    **inputs,
    max_new_tokens=150,
    temperature=0.2,
    do_sample=True,
    pad_token_id=tokenizer.eos_token_id
)
response = tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
```

---

## Reference Guides

- [`references/pipelines.md`](references/pipelines.md) — Fast inference using high-level pipelines (summarization, sentiment, NER).
- [`references/models.md`](references/models.md) — Model architectures, configuration objects, and weight loading strategies.
- [`references/tokenizers.md`](references/tokenizers.md) — Tokenizer mechanics, special tokens, padding, truncation, and alignment.
- [`references/training.md`](references/training.md) — HuggingFace Trainer, TrainingArguments, SFTTrainer, LoRA integration.
- [`references/generation.md`](references/generation.md) — Sampling strategies (top-p, top-k, temperature), beam search, streaming.

---

## Vault Integration

Downstream model architectures, prompt evaluations, and benchmark performance summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).

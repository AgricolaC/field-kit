---
name: pennylane
description: "Cross-platform Python library for quantum computing, quantum machine learning (QML), and quantum chemistry. Use for building differentiable quantum circuits, hybrid quantum-classical algorithms, variational algorithms (VQE, QAOA), and integrating with PyTorch, TensorFlow, and JAX."
disable-model-invocation: true
---

# PennyLane

Differentiable quantum programming framework for quantum machine learning (QML), variational algorithms (VQE, QAOA), and automatic differentiation across quantum hardware and classical tensors (PyTorch, JAX, NumPy).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Device & Differentiation Method**: Select backends explicitly (`default.qubit`, `lightning.qubit`). Choose `diff_method="parameter-shift"` for hardware/shot-noise execution or `"backprop"` for state-vector simulations.
2. **Shot Bounding**: Differentiate between analytic state-vector evaluation (`shots=None`) and realistic sampling (`shots=1000`). Record seed for reproducibility.
3. **Classical Interface Seam**: When training with neural networks, specify `interface="torch"` or `interface="jax"` explicitly on the `@qml.qnode` decorator.
4. **Ansatz Parameterization**: Bound initial parameter initialization intervals to mitigate barren plateaus in variational circuits.

---

## Quick Reference Pattern

```python
import pennylane as qml
from pennylane import numpy as np

# 1. Define device with explicit wire count
dev = qml.device("default.qubit", wires=2, shots=None)

# 2. Build differentiable QNode
@qml.qnode(dev, diff_method="backprop")
def circuit(params):
    qml.RY(params[0], wires=0)
    qml.RY(params[1], wires=1)
    qml.CNOT(wires=[0, 1])
    return qml.expval(qml.PauliZ(1))

# 3. Optimize parameters with gradient descent
params = np.array([0.54, 0.12], requires_grad=True)
opt = qml.GradientDescentOptimizer(stepsize=0.1)

for step in range(20):
    params, cost = opt.step_and_cost(circuit, params)

print(f"Optimized cost: {cost:.4f}, params: {params.numpy()}")
```

---

## Reference Guides

- [`references/getting_started.md`](references/getting_started.md) — Core concepts, devices, QNodes, and measurements.
- [`references/quantum_circuits.md`](references/quantum_circuits.md) — Quantum gates, parameterized operations, state prep, and templates.
- [`references/devices_backends.md`](references/devices_backends.md) — Simulator backends (`lightning.qubit`, GPU acceleration, IBM/AWS hardware).
- [`references/optimization.md`](references/optimization.md) — Quantum gradient methods, parameter-shift rule, optimizer comparison.
- [`references/quantum_ml.md`](references/quantum_ml.md) — Quantum neural networks (QNN), embedding techniques, PyTorch/JAX layers.
- [`references/quantum_chemistry.md`](references/quantum_chemistry.md) — Molecular Hamiltonians, Jordan-Wigner transform, VQE for ground states.
- [`references/advanced_features.md`](references/advanced_features.md) — Circuit compiling, noise channels, mid-circuit measurements.

---

## Vault Integration

Downstream ansatz architectures, quantum state measurements, and ground-state energies feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).

# Visual Pattern Library

Reusable diagram archetypes organized by domain. Each pattern specifies the visual form, semantic color mapping, and key geometric elements. When creating a visualization, find the matching pattern here first — it tells you which colors to use and what structure the viewer expects.

All colors reference semantic roles from the theme. Never pick ad-hoc colors.

---

## Machine Learning & Deep Learning

### Decision Boundary (SVM / Linear Classifiers)
Violet solid line (hyperplane) flanked by dashed margin corridors. Support vectors glow with green halos; non-support vectors dimmed. Amber dashed slack vectors ξ for misclassified points.
`render_3b1b.py decision-boundary`

### Bias-Variance Tradeoff
Three panels: underfitting (high bias, smooth cyan curve missing data), optimal (green curve tracking data), overfitting (red jagged curve passing through every point). Shared x-axis, stacked vertically.

### Regularization Geometry
Loss contour ellipses with L1 diamond (amber) and L2 circle (cyan) constraint regions. Optimal point at the tangency. Show how L1 produces axis-aligned sparsity.

### Neural Network Computation Graph
Forward pass: cyan arrows left-to-right through layer blocks. Backward pass: red gradient arrows right-to-left. Activations as node fills with intensity proportional to magnitude.

### Attention Heatmap
2D matrix with hot/cold colormap (cyan=high, red=low attention). Row/column headers are token labels in white. Diagonal self-attention highlighted with green border.

### Training Dynamics
Dual-axis time series: loss (left axis, red descending) and accuracy (right axis, green ascending). Annotated vertical lines at learning rate schedule events (amber dashed).

### Confusion Matrix
Heatmap grid with true positive quadrant in green, false negative/positive in red. Row/column marginals showing precision and recall.

### Embedding Space
t-SNE or UMAP scatter with semantic cluster coloring from the accent cycle. Labeled centroids with badge callouts. Cluster boundaries as translucent convex hulls.

### ROC / AUC Curves
Multiple classifier curves overlaid (one color per classifier from accent cycle). Random baseline diagonal in dim grid color. AUC shaded beneath each curve.

### Kernel Trick Lifting
Left panel: 2D non-separable concentric rings (cyan inner, amber outer). Right panel: 3D paraboloid surface with violet separating plane slicing horizontally.

---

## Linear Algebra

### Coordinate Transformation
Orthogonal grid undergoing a continuous transformation. Basis vectors î (cyan) and ĵ (amber) tracked with arrows. Transformed grid lines in violet.
`render_3b1b.py basis-transform`

### Eigendecomposition
Eigenvectors as arrows that stay on their span under transformation (green — invariant direction). All other vectors rotate. Eigenvalue magnitude shown as stretch factor.

### SVD Visual Decomposition
Three-stage pipeline: V^T rotation → Σ stretch (axis-aligned scaling) → U rotation. Grid shown at each stage. Singular values annotated on the stretch axes.

### Determinant as Area
Unit square transformed to parallelogram. Original area in cyan, transformed area in violet. Determinant value as the area ratio in a badge callout.

### Change of Basis
Same vector drawn in two coordinate frames. Original axes in cyan/amber, new axes in violet/green. Vector components change, the arrow stays fixed.

---

## Calculus & Analysis

### Gradient Field
2D vector field with contour overlay. Gradient vectors as cyan arrows pointing uphill. Steepest descent trajectory in green. Saddle points marked with red.

### Taylor Series Convergence
True function in green. Successive polynomial approximations stacking (1st order cyan, 2nd amber, 3rd violet...). Each approximation fades in progressively.

### Jacobian as Local Linear Map
Zoomed view of a non-linear mapping at a point. Original grid in cyan, transformed grid in violet. The Jacobian matrix displayed in a badge callout.

### Optimization Trajectory
2D contour plot of a loss surface with three optimizer trajectories overlaid: SGD (red zig-zag), Momentum (amber smooth), Adam (cyan direct).
`render_3b1b.py loss-landscape`

---

## Probability & Statistics

### Bayes' Rule as Area
Unit square partitioned into geometric tiles representing joint probabilities. Posterior as zoomed-and-normalized sub-area. Green badge showing the posterior value.
`render_3b1b.py bayes-area`

### Central Limit Theorem
Histogram evolution: uniform → Gaussian as N increases. Sequence of panels or animated frames. True Gaussian in green overlaid on the final histogram.

### Hypothesis Testing
Two overlapping distributions (null in cyan, alternative in amber). Alpha region shaded red (Type I), beta region shaded amber (Type II). Critical value as violet vertical line.

### Bayesian Updating
Sequential three-panel: prior (cyan curve) → likelihood (amber curve) → posterior (green curve). Each panel shows how the distribution shifts and narrows.

### Monte Carlo Sampling
Random dots accumulating inside/outside a boundary. Inside-fraction badge converging to the integral value. Boundary curve in violet.

### Probability Distribution Family
Multiple parameterized densities overlaid with semantic coloring. Gaussian family, Poisson family, etc.
`render_3b1b.py distribution`

---

## Algorithms & Data Structures

### Tree Traversal Comparison
BFS (cyan wavefront, level-by-level) vs DFS (amber deep path). Split screen showing the same tree with different visit orderings.

### Dynamic Programming Table
Grid with cells colored by fill order. Optimal substructure path highlighted in green. Recurrence relation in badge callout.

### Graph Algorithm Execution
Dijkstra/Prim frontier expansion: explored vertices in cyan, frontier in amber, unexplored dimmed. Edge relaxation arrows in green when distance improves.

### Sorting Algorithm State
Vertical bar chart with compare (amber) and swap (red) highlights. Sorted portion in green, unsorted dimmed.

#!/usr/bin/env python3
"""
render_3b1b.py — CLI for 3Blue1Brown-style scientific vector graphics.

Zero external dependencies beyond matplotlib/numpy.
Generates publication-quality dark-mode visuals for Obsidian vault notes.

Usage:
  python3 render_3b1b.py decision-boundary -o attachments/svm_3b1b.png
  python3 render_3b1b.py loss-landscape -o attachments/optim_3b1b.png
  python3 render_3b1b.py function-plot --expr "np.sin(x)/x" -o attachments/sinc_3b1b.png
  python3 render_3b1b.py distribution --kind gaussian -o attachments/gaussian_3b1b.png

The theme is applied automatically. For custom plots, import theme.py as a library:
  from theme import CYAN, AMBER, apply_theme, save, halo
"""

import sys
import os
import argparse
import numpy as np
import matplotlib.pyplot as plt

# Resolve theme module from same directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from theme import (
    BG, PANEL, GRID, BORDER, CARD,
    TEXT, TEXT_DIM,
    CYAN, AMBER, VIOLET, GREEN, RED,
    ACCENT_CYCLE, halo, apply_theme, badge, save,
)


# ─── Subcommands ─────────────────────────────────────────────────────

def cmd_decision_boundary(args):
    """2D decision boundary with margin corridors and support vector halos."""
    np.random.seed(42)
    fig, ax = plt.subplots(figsize=(8, 6))
    apply_theme(fig, ax)

    # Generate separable data
    n = 40
    X_pos = np.random.randn(n, 2) + [2, 2]
    X_neg = np.random.randn(n, 2) + [-1, -1]

    # Plot data points
    ax.scatter(*X_pos.T, c=CYAN, s=60, alpha=0.85, edgecolors="white",
               linewidths=0.5, zorder=5, label="Class +1")
    ax.scatter(*X_neg.T, c=AMBER, s=60, alpha=0.85, edgecolors="white",
               linewidths=0.5, zorder=5, label="Class −1")

    # Decision boundary (w^T x + b = 0)
    xx = np.linspace(-4, 5, 200)
    w, b = np.array([1.0, 1.0]), -1.0
    yy = -(w[0] * xx + b) / w[1]
    margin = 1.0 / np.linalg.norm(w)

    ax.plot(xx, yy, color=VIOLET, linewidth=2.5, label=r"$w^T x + b = 0$", zorder=4)
    ax.plot(xx, yy + margin, color=VIOLET, linewidth=1.2, linestyle="--", alpha=0.6, zorder=3)
    ax.plot(xx, yy - margin, color=VIOLET, linewidth=1.2, linestyle="--", alpha=0.6, zorder=3)
    ax.fill_between(xx, yy - margin, yy + margin, color=VIOLET, alpha=0.07, zorder=2)

    # Support vector halos
    for pt in [X_pos[0], X_neg[0]]:
        ax.scatter(*pt, s=250, facecolors="none", edgecolors=GREEN,
                   linewidths=2.0, zorder=6)

    ax.set_xlim(-4, 5)
    ax.set_ylim(-4, 5)
    ax.set_xlabel(r"$x_1$", fontsize=13)
    ax.set_ylabel(r"$x_2$", fontsize=13)
    ax.set_title(args.title or "Separating Hyperplane & Margin Corridor",
                 fontsize=14, fontweight="bold", color=TEXT, path_effects=halo())
    ax.legend(loc="upper left", framealpha=0.85, facecolor=CARD, edgecolor=BORDER,
              labelcolor=TEXT_DIM)
    save(fig, args.output)


def cmd_loss_landscape(args):
    """2D contour plot with optimizer trajectory comparison."""
    fig, ax = plt.subplots(figsize=(8, 6))
    apply_theme(fig, ax)

    # Rosenbrock-like landscape
    x = np.linspace(-2, 2, 300)
    y = np.linspace(-1, 3, 300)
    X, Y = np.meshgrid(x, y)
    Z = (1 - X)**2 + 100 * (Y - X**2)**2
    Z = np.log1p(Z)

    ax.contourf(X, Y, Z, levels=30, cmap="inferno", alpha=0.6, zorder=1)
    ax.contour(X, Y, Z, levels=15, colors=GRID, linewidths=0.5, alpha=0.7, zorder=2)

    # Simulated trajectories
    def noisy_path(start, target, n_steps, noise):
        path = [np.array(start, dtype=float)]
        for i in range(n_steps):
            direction = np.array(target) - path[-1]
            step = direction / n_steps + np.random.randn(2) * noise
            path.append(path[-1] + step)
        return np.array(path)

    np.random.seed(7)
    sgd_path = noisy_path([-1.5, 2.5], [1, 1], 50, 0.12)
    mom_path = noisy_path([-1.5, 2.5], [1, 1], 35, 0.04)
    adam_path = noisy_path([-1.5, 2.5], [1, 1], 25, 0.015)

    ax.plot(*sgd_path.T, color=RED, linewidth=1.8, alpha=0.9, label="SGD", zorder=4)
    ax.plot(*mom_path.T, color=AMBER, linewidth=1.8, alpha=0.9, label="Momentum", zorder=4)
    ax.plot(*adam_path.T, color=CYAN, linewidth=2.2, alpha=0.95, label="Adam", zorder=4)

    # Start / end markers
    ax.scatter(-1.5, 2.5, c=TEXT, s=80, marker="o", zorder=5, edgecolors=BG, linewidths=1.5)
    ax.scatter(1, 1, c=GREEN, s=120, marker="*", zorder=5, edgecolors=BG, linewidths=1.5)

    ax.set_xlabel(r"$\theta_1$", fontsize=13)
    ax.set_ylabel(r"$\theta_2$", fontsize=13)
    ax.set_title(args.title or "Optimization Trajectories on Loss Landscape",
                 fontsize=14, fontweight="bold", color=TEXT, path_effects=halo())
    ax.legend(loc="upper right", framealpha=0.85, facecolor=CARD, edgecolor=BORDER,
              labelcolor=TEXT_DIM)
    save(fig, args.output)


def cmd_function_plot(args):
    """Plot an arbitrary mathematical function."""
    fig, ax = plt.subplots(figsize=(8, 5))
    apply_theme(fig, ax)

    x = np.linspace(args.xmin, args.xmax, 500)
    # Safe eval within numpy namespace
    namespace = {"np": np, "x": x, "pi": np.pi, "e": np.e}
    y = eval(args.expr, {"__builtins__": {}}, namespace)  # noqa: S307

    ax.plot(x, y, color=CYAN, linewidth=2.5, zorder=4)
    ax.axhline(0, color=GRID, linewidth=0.8, zorder=1)
    ax.axvline(0, color=GRID, linewidth=0.8, zorder=1)

    ax.set_xlabel(r"$x$", fontsize=13)
    ax.set_ylabel(r"$f(x)$", fontsize=13)
    title = args.title or f"$f(x) = {args.expr}$"
    ax.set_title(title, fontsize=14, fontweight="bold", color=TEXT, path_effects=halo())
    save(fig, args.output)


def cmd_distribution(args):
    """Probability distribution visualization."""
    fig, ax = plt.subplots(figsize=(8, 5))
    apply_theme(fig, ax)

    x = np.linspace(-5, 5, 500)
    if args.kind == "gaussian":
        from scipy.stats import norm
        for i, (mu, sigma, color) in enumerate([
            (0, 1, CYAN), (-1, 0.5, AMBER), (1, 1.5, VIOLET)
        ]):
            y = norm.pdf(x, mu, sigma)
            ax.plot(x, y, color=color, linewidth=2.2, zorder=4,
                    label=rf"$\mu={mu},\,\sigma={sigma}$")
            ax.fill_between(x, y, alpha=0.12, color=color, zorder=2)
    else:
        # Uniform fallback
        y = np.where((x >= -1) & (x <= 1), 0.5, 0)
        ax.plot(x, y, color=CYAN, linewidth=2.2, zorder=4, label="Uniform[-1, 1]")
        ax.fill_between(x, y, alpha=0.15, color=CYAN, zorder=2)

    ax.set_xlabel(r"$x$", fontsize=13)
    ax.set_ylabel(r"$p(x)$", fontsize=13)
    ax.set_title(args.title or "Probability Density",
                 fontsize=14, fontweight="bold", color=TEXT, path_effects=halo())
    ax.legend(loc="upper right", framealpha=0.85, facecolor=CARD, edgecolor=BORDER,
              labelcolor=TEXT_DIM)
    save(fig, args.output)


def cmd_basis_transform(args):
    """Visualize a 2D linear transformation on the standard basis grid."""
    fig, ax = plt.subplots(figsize=(7, 7))
    apply_theme(fig, ax)

    # Draw original grid
    for k in range(-4, 5):
        ax.axhline(k, color=GRID, linewidth=0.4, alpha=0.5, zorder=1)
        ax.axvline(k, color=GRID, linewidth=0.4, alpha=0.5, zorder=1)

    # Transformation matrix
    A = np.array([[2, 1], [0.5, 1.5]])

    # Transformed grid lines
    t = np.linspace(-4, 4, 200)
    for k in range(-4, 5):
        h_line = A @ np.array([t, np.full_like(t, k)])
        v_line = A @ np.array([np.full_like(t, k), t])
        ax.plot(*h_line, color=VIOLET, linewidth=0.6, alpha=0.4, zorder=2)
        ax.plot(*v_line, color=VIOLET, linewidth=0.6, alpha=0.4, zorder=2)

    # Basis vectors
    origin = [0, 0]
    ax.annotate("", xy=A @ [1, 0], xytext=origin,
                arrowprops=dict(arrowstyle="-|>", color=CYAN, lw=2.5), zorder=6)
    ax.annotate("", xy=A @ [0, 1], xytext=origin,
                arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=2.5), zorder=6)

    ax.text(*(A @ [1, 0] + [0.15, 0.15]), r"$A\hat{i}$", fontsize=13, color=CYAN,
            fontweight="bold", path_effects=halo(), zorder=7)
    ax.text(*(A @ [0, 1] + [0.15, 0.15]), r"$A\hat{j}$", fontsize=13, color=AMBER,
            fontweight="bold", path_effects=halo(), zorder=7)

    ax.set_xlim(-4, 5)
    ax.set_ylim(-4, 5)
    ax.set_aspect("equal")
    ax.set_title(args.title or "Linear Transformation of Coordinate Space",
                 fontsize=14, fontweight="bold", color=TEXT, path_effects=halo())
    save(fig, args.output)


def cmd_bayes_area(args):
    """Bayes' theorem as geometric area partitioning."""
    fig, ax = plt.subplots(figsize=(7, 7))
    apply_theme(fig, ax)

    # Prior probabilities
    p_a = 0.3
    p_b_given_a = 0.8
    p_b_given_not_a = 0.15

    # Joint areas
    joint_ab = p_a * p_b_given_a
    joint_a_notb = p_a * (1 - p_b_given_a)
    joint_notab = (1 - p_a) * p_b_given_not_a
    joint_nota_notb = (1 - p_a) * (1 - p_b_given_not_a)

    # Draw unit square partitions
    from matplotlib.patches import Rectangle

    rects = [
        (Rectangle((0, 0), p_a, p_b_given_a), CYAN, 0.5,
         rf"$P(A \cap B)={joint_ab:.2f}$"),
        (Rectangle((0, p_b_given_a), p_a, 1 - p_b_given_a), CYAN, 0.2,
         rf"$P(A \cap \bar{{B}})={joint_a_notb:.2f}$"),
        (Rectangle((p_a, 0), 1 - p_a, p_b_given_not_a), AMBER, 0.35,
         rf"$P(\bar{{A}} \cap B)={joint_notab:.2f}$"),
        (Rectangle((p_a, p_b_given_not_a), 1 - p_a, 1 - p_b_given_not_a), AMBER, 0.12,
         rf"$P(\bar{{A}} \cap \bar{{B}})={joint_nota_notb:.2f}$"),
    ]

    for rect, color, alpha, label in rects:
        rect.set_facecolor(color)
        rect.set_alpha(alpha)
        rect.set_edgecolor(TEXT)
        rect.set_linewidth(1.5)
        ax.add_patch(rect)
        cx = rect.get_x() + rect.get_width() / 2
        cy = rect.get_y() + rect.get_height() / 2
        if rect.get_height() > 0.08:  # only label if tall enough
            ax.text(cx, cy, label, fontsize=10, color=TEXT, ha="center", va="center",
                    path_effects=halo(), zorder=5)

    # Posterior highlight
    posterior = joint_ab / (joint_ab + joint_notab)
    badge(ax, 0.5, -0.08,
          rf"$P(A|B) = \frac{{{joint_ab:.2f}}}{{{joint_ab + joint_notab:.2f}}} = {posterior:.2f}$",
          accent=GREEN, fontsize=12)

    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.18, 1.05)
    ax.set_aspect("equal")
    ax.set_xlabel(r"$P(A)$", fontsize=13)
    ax.set_ylabel(r"$P(B|·)$", fontsize=13)
    ax.set_title(args.title or "Bayes' Rule as Area Partitioning",
                 fontsize=14, fontweight="bold", color=TEXT, path_effects=halo())
    save(fig, args.output)


# ─── CLI ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="3Blue1Brown-style scientific graphics CLI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Shared args
    def add_common(p):
        p.add_argument("-o", "--output", required=True, help="Output PNG/SVG path")
        p.add_argument("-t", "--title", default=None, help="Override plot title")
        p.add_argument("--svg", action="store_true", help="Save as SVG instead of PNG")

    # decision-boundary
    p = sub.add_parser("decision-boundary", help="SVM-style separating hyperplane with margin")
    add_common(p)
    p.set_defaults(func=cmd_decision_boundary)

    # loss-landscape
    p = sub.add_parser("loss-landscape", help="Contour plot with optimizer trajectories")
    add_common(p)
    p.set_defaults(func=cmd_loss_landscape)

    # function-plot
    p = sub.add_parser("function-plot", help="Plot an arbitrary f(x)")
    add_common(p)
    p.add_argument("--expr", required=True, help="NumPy expression in x, e.g. 'np.sin(x)/x'")
    p.add_argument("--xmin", type=float, default=-10)
    p.add_argument("--xmax", type=float, default=10)
    p.set_defaults(func=cmd_function_plot)

    # distribution
    p = sub.add_parser("distribution", help="Probability density visualization")
    add_common(p)
    p.add_argument("--kind", choices=["gaussian", "uniform"], default="gaussian")
    p.set_defaults(func=cmd_distribution)

    # basis-transform
    p = sub.add_parser("basis-transform", help="2D linear transformation on coordinate grid")
    add_common(p)
    p.set_defaults(func=cmd_basis_transform)

    # bayes-area
    p = sub.add_parser("bayes-area", help="Bayes' theorem as geometric area partitioning")
    add_common(p)
    p.set_defaults(func=cmd_bayes_area)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

# Manim CE Crash Prevention & Best Practices

Read this before writing any Manim scene. These rules prevent the most common crashes in agent-generated Manim code.

## Pre-Flight Checks

Before writing a scene, verify the environment:
```bash
manim --version          # Must be ManimCE, not ManimGL
ffmpeg -version          # Required for video encoding
```

If Manim is not installed:
```bash
pip install manim        # Installs ManimCE
```

For math rendering without LaTeX, use Typst (first-class since 2025):
```python
from manim import TypstMath  # No TeX distribution required
```

## The 5 Crash-Prevention Rules

### 1. Add before animate
Never call `self.play(FadeIn(obj))` on an object that hasn't been registered. Always `self.add(obj)` first, or use `Create(obj)` which handles both.

```python
# ❌ Crashes — obj not in scene
self.play(obj.animate.shift(RIGHT))

# ✓ Safe
self.add(obj)
self.play(obj.animate.shift(RIGHT))
```

### 2. Pin to ManimCE syntax
Never import from `manimlib` (that's ManimGL). Always:
```python
from manim import *  # ManimCE
```

### 3. Keep mobjects inside the frame
Default frame is `[-7, 7] × [-4, 4]`. Mobjects outside this range are invisible and may cause layout bugs. Clip coordinates explicitly.

### 4. Use FadeOut for complex groups
`Uncreate` on groups with many sub-mobjects triggers expensive path-splitting that can hang or crash. Prefer `FadeOut`:
```python
# ❌ Can hang on complex groups
self.play(Uncreate(complex_group))

# ✓ Reliable
self.play(FadeOut(complex_group))
```

### 5. Escape special characters in labels
`Text()` and `MathTex()` choke on unescaped braces, backslashes, and ampersands. For MathTex, use raw strings:
```python
MathTex(r"\frac{\partial L}{\partial w}")  # Raw string — safe
```

## Iteration Workflow

1. **Validate syntax first:**
   ```bash
   python3 -c "import ast; ast.parse(open('scene.py').read())"
   ```

2. **Render at low quality for iteration:**
   ```bash
   manim -pql scene.py SceneName
   ```

3. **Only render at high quality for final output:**
   ```bash
   manim -qh scene.py SceneName
   ```

4. **If "Invalid data found" errors appear:**
   ```bash
   manim --clear_cache
   ```

## Theme Integration

Import the vault's visual theme for color consistency:
```python
import sys; sys.path.insert(0, "plugins/vault/skills/learn/scripts")
from theme import CYAN, AMBER, VIOLET, GREEN, RED, BG

class MyScene(Scene):
    def construct(self):
        self.camera.background_color = BG
        # Use CYAN, AMBER, etc. for all mobject colors
```

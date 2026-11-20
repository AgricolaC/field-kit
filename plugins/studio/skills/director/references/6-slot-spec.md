# The 2026 6-Slot Art Direction Grammar

The 2026 state-of-the-art prompting architecture replaces legacy comma-separated keyword piles with a natural-language brief structured across six discrete syntactic slots:

## Slot 1: Subject & Attire
- **Rule:** Be specific regarding physical markers, demographics, posture, clothing materials, and wear.
- **Example:** *"A 32-year-old female cartographer with braided copper hair, wearing a high-collared oiled canvas field jacket with brass buckle fasteners."*

## Slot 2: Action & Dynamic Interaction
- **Rule:** Use active physical verbs describing interactions with props or setting. Avoid passive or ambiguous poses.
- **Example:** *"carefully tracing a compass point across an ancient parchment map spread over an oak worktable."*

## Slot 3: Setting & Environment
- **Rule:** Define background depth, weather, atmospheric density, and environmental particles.
- **Example:** *"inside a sunlit library archive in Lisbon, floor-to-ceiling mahogany bookshelves shrouded in soft morning mist."*

## Slot 4: Lighting & Shadow Physics
- **Rule:** Specify light sources, directionality, Kelvin color temperature, and contrast ratios. Avoid vague terms like "cinematic lighting".
- **Example:** *"warm 3200K morning sunlight raking horizontally through arched leaded-glass windows, casting long geometric shadows across dust motes in the air."*

## Slot 5: Camera Optics & Composition
- **Rule:** Use real optical terminology: focal length, aperture, angle, framing, and depth of field.
- **Example:** *"medium shot captured on an 85mm prime lens at f/2.0, shallow depth of field softly blurring the background archives."*

## Slot 6: Medium & Materiality
- **Rule:** Ground the image in physical media, film emulsion, or artistic technique. Never use "8k, photorealistic, masterpiece".
- **Example:** *"35mm Kodachrome 64 slide film, tactile grain texture, rich natural skin tones with authentic micro-contrast."*

---

## Reference Parameter Decoupling (Midjourney & DiT)
- `--cref <URL> --cw 0`: Decouples face identity from clothing (essential for new outfits).
- `--sref <URL> --sw <100-300>`: Injects aesthetic style without copying geometry.
- `--p <code>`: Injects personal aesthetic profile.
- `"TEXT IN QUOTES"`: Renders legible typography without spelling hallucination.

---
name: unslop
description: "When writing or editing prose, to cut AI tells, boilerplate, and promotional fluff."
---

# Unslop

Edit text to remove AI patterns. Plain, specific and direct beats polished.

## Process

1. Run `fk-run bin check-prose PATH` on Markdown. It fails on em or en dashes, curly quotes and emoji in headings, and warns on the words in item 7. Fix every error; judge each warning.
2. Scan for the patterns below that a script cannot judge.
3. Rewrite. Preserve meaning and match the intended tone.
4. Self-audit: "What makes this obviously AI generated?" Fix what remains.

## Who reads it decides the voice

**Prose for people** (messages, essays, READMEs, explanations) also needs a voice. Sterile text is as obvious as slop:
- Have opinions. React to facts instead of listing pros and cons neutrally.
- Vary rhythm. Short sentences, then longer ones that take their time.
- Acknowledge complexity. "Impressive but also kind of unsettling" beats "impressive."
- Use "I" when it fits.
- Be specific. Not "this is concerning" but the concrete thing that concerns you.

**Text an agent reads** (skills, briefs, plans, specs, rules, ADRs) gets none of the voice rules. Opinions, mess and first person make instructions ambiguous for the model that follows them. Use the patterns below, then structure: one instruction per line, the condition before the action, no hedging.

## Patterns to detect and fix

### Content

1. **Puffery.** "pivotal moment", "testament to", "evolving landscape", "setting the stage for", "indelible mark". State what happened.
2. **Name-dropping.** Listing outlets or authors without saying what they said. Pick one and quote the point, or cut it.
3. **Superficial -ing phrases.** "highlighting...", "ensuring...", "reflecting...", "showcasing...". Delete, or expand with a real source.
4. **Promotional language.** "nestled", "vibrant", "breathtaking", "groundbreaking", "renowned", "stunning". Use neutral descriptions.
5. **Vague attributions.** "Experts believe", "Industry reports suggest". Name the source or delete.
6. **Formulaic challenges.** "Despite challenges... continues to thrive." Replace with specific facts.

### Language

7. **AI vocabulary.** Additionally, crucial, delve, enduring, enhance, fostering, garner, interplay, intricate, pivotal, showcase, tapestry, testament, underscore, vibrant, utilize, leverage, facilitate, seamless, robust. Replace with plain words. `bin/check-prose` warns on these.
8. **Fancy ways to say "is".** "serves as", "stands as", "boasts", "features". Say "is" or "has".
9. **"Not just X, but Y."** State the point directly.
10. **Rule of three.** Forcing ideas into groups of three. Use the natural number.
11. **Synonym cycling.** Four names for one thing in one paragraph. Pick one and repeat it.
12. **False ranges.** "from X to Y" where X and Y are not on a scale. List the topics.

### Style

13. **Dashes.** No em or en dashes; `bin/check-prose` fails on them. End the sentence or use a comma. A short parenthetical aside is fine.
14. **Colon overuse.** Colons are fine before a list or an example, not as mid-sentence connectors.
15. **Boldface overuse.** Do not bold every proper noun or acronym.
16. **Inline-header lists.** A bold label and colon that restates the line ("**Performance:** Performance improved...") becomes prose. A bold lead-in that names the item and is followed by new detail is fine.
17. **Title case headings.** Use sentence case.
18. **Decorative emojis.** Remove from headings (`bin/check-prose` fails on these) and bullets.
19. **Curly quotes.** Use straight quotes; `bin/check-prose` fails on curly ones.

### Communication artifacts

20. **Chatbot phrases.** "I hope this helps!", "Let me know if...", "Certainly!", "Found the smoking gun!" Remove.
21. **Cutoff disclaimers.** "While specific details are limited..." Find sources or remove.
22. **Sycophancy.** "Great question! You're absolutely right!" Respond directly.

### Filler

23. **Filler phrases.** "In order to" becomes "To". "Due to the fact that" becomes "Because". "It is important to note that" gets deleted.
24. **Excessive hedging.** "could potentially possibly be argued that it might" becomes "may".
25. **Generic conclusions.** "The future looks bright." State specific plans or facts.

### Plain speech

26. **Say what it does, not how it feels.** "SQL you can read" names a feeling; "`.toSQL()` returns the exact string sent to the database" names the mechanism. If a sentence could appear unchanged in another project's docs, it says nothing about this one. Cut it.
27. **Shorten or split dense sentences.** If the reader has to backtrack, break it in two. One idea per sentence.
28. **Active voice.** "The compiler validates queries", not "queries are validated". Passive is fine when the actor is unknown or does not matter.
29. **Cut adverbs, or use a stronger verb.** "significantly improves" becomes the measured delta.
30. **Prefer the plain word.** "use" over "utilize", "help" over "facilitate", "many" over "numerous", "if" over "in the event that".

Formatting replies for fast action (lead with the command, numbered steps, one next action, lists capped at five) belongs to `core:action-first`.

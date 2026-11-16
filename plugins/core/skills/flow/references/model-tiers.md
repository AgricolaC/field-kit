# Model tiers

The user's defaults for each delegation role, set on 2026-11-16 from public benchmarks and their own experience. A plan role takes its model and effort from here unless the user names others. The user overrides this file at any time; their word in the conversation wins.

Benchmarks measure single tasks. The user's experience with long sessions counts as evidence the benchmarks lack, and is why some defaults below differ from the top benchmark pick.

## Defaults by role

| Role | Default | Step up | Why |
|---|---|---|---|
| Reviewer | Fable medium or high; Opus medium or high | Fable xhigh or Opus xhigh, only for an extremely important review | Calibrated and low in slop. A different model from the author, with a fresh context. |
| Implementer, code | Haiku xhigh (small, test-checked tasks); Hydrogen high (standard) | Fable low or medium (critical or tricky code); Opus medium or high | FrontierCode: Fable 38 to 41, Hydrogen high 36, Haiku xhigh 30. |
| Implementer, long terminal work | Opus high | Opus xhigh; Hydrogen high when cost matters | Terminal-Bench: Opus high 56.6, Opus xhigh 59.6, Hydrogen high 54.0. |
| Researcher, source mapping and evidence | Hydrogen high or xhigh | | Fewest made-up answers (non-hallucination about 88 to 91). |
| Researcher, reasoning over evidence | Fable low, medium or high; Opus medium or high | | Strongest reasoning and knowledge; reasons only over checked evidence. |
| Ingester | Haiku high or xhigh, when a script checks the output | Hydrogen medium or high: messy tables, large files, or where one made-up value is costly | Haiku costs a fifteenth of Hydrogen but guesses more often. Run `bin/extract-media` first. |
| Scribe | Haiku high or xhigh | | Low slop, cheap; quotes the user's words. |
| Fact-checking a claim against its source | Argon or Hydrogen | | Lowest hallucination rates (Argon about 92 non-hallucination). |

## Use rarely or not at all

- **Fable max**: once a quarter, for a problem nothing else solves.
- **Fable xhigh**: only an extremely important review. It matches Fable high on the overall index at 1.6 times the cost.
- **Opus max**: use Fable high instead, which scores higher for less.
- **Sonnet**: no default role. Hydrogen or Opus beat it in each role above. Keep it as the fallback when another quota runs out.
- **Hydrogen low or xhigh**: only when the user asks. Low gives up too much; xhigh writes twice the output for three points.
- **Haiku low**: never.
- **Argon as reviewer or writer**: no. It scores lowest on transparency (22) and highest on slop (68) of the models measured.
- **Gemini 4 Carbon**: not available to the user yet.

## Prices per million tokens (input / output)

Haiku 0.10 / 0.50; Hydrogen 1.50 / 7.50; Sonnet, Argon, Carbon 2 / 10; Opus 4 / 20; Fable 8 / 40. Price per task differs from price per token: Fable low cost $3.10 per index task against Opus high's $3.46, because it uses fewer tokens.

## Sources

- Artificial Analysis Intelligence Index v5.0.1 and its evaluation charts (Terminal-Bench 4.0, FrontierCode-AA 2.0, AA-Omniscience, CritPt, GDP.pdf, AA-Briefcase, PersonalityBench), read from the user's screenshots of 2026-11-15 and 2026-11-16. Artificial Analysis forbids automated scraping; refresh by hand or through its API.
- `bin/fetch-benchmarks`: Epoch AI (CC BY) and BenchLM (CC BY-NC) data in `~/.local/state/field-kit/benchmarks/scores.csv`.

Revisit when a model is released or retired, or when the user's experience contradicts a row.

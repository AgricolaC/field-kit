# Source Modality 4: Technical Specs & RFCs

Operational protocol for transforming official specifications, RFCs, W3C recommendations, and OpenAPI schemas into precise, invariant-driven agent skills.

---

## 1. Trigger & Scope

Use when:
- Integrating with an external standard protocol (e.g., OAuth 2.1, HTTP/2, WebPush, WebAuthn).
- Formalizing interaction contracts with external cloud APIs via OpenAPI/Swagger or JSON Schema.
- Translating strict RFC normative requirements (RFC 2119: MUST, MUST NOT, REQUIRED) into agent guardrails.

---

## 2. Extraction Invariants

1. **Normative Precision:** Filter out descriptive rationale, historical background, and editorial prose. Extract strictly normative requirements (MUST, MUST NOT, REQUIRED).
2. **Positive Schema Primacy:** State valid data contracts as formal types, Zod schemas, or JSON schemas rather than natural language paragraphs.
3. **Tabular Flag Matrices:** Encode options, status codes, query parameters, and bitflags into structured Markdown tables with exact types and defaults.
4. **Zero Hand-Waving:** When the spec defines boundary conditions (e.g., max payload size, timeout ranges, character sets), state exact numerical limits.

---

## 3. The 4-Stage Spec-to-Skill Workflow

```
[Official Spec / RFC] ──> Stage 1: Filter Normative Constraints (RFC 2119 Sweep)
                               │
                               ▼
                          Stage 2: Type & Schema Extraction
                               │
                               ▼
                          Stage 3: Boundary & Invariant Tabulation
                               │
                               ▼
                          Stage 4: Topology C Scaffolding & Contract Verification
```

### Stage 1: Normative Sweep
Scan the specification for normative keywords:
- Identify every `MUST`, `REQUIRED`, `SHALL` $\to$ Core invariants and positive schemas.
- Identify every `MUST NOT`, `SHALL NOT` $\to$ Negative boundaries (1–3 lines each).
- Identify every `SHOULD`, `RECOMMENDED` $\to$ Default recommendations, with clear conditions for alternatives.

### Stage 2: Type & Schema Extraction
Convert spec entity definitions into concise, copy-pasteable types:
```typescript
// Example: Positive contract from OAuth 2.1 authorization response
interface TokenResponse {
  access_token: string;
  token_type: "Bearer";
  expires_in: number;
  refresh_token?: string;
  scope?: string;
}
```

### Stage 3: Boundary & Invariant Tabulation
Construct clear tabular summaries for flags, status codes, and error conditions:

| Parameter | Type | Required | Spec Constraints |
|---|---|---|---|
| `grant_type` | `string` | Yes | Must be `authorization_code` or `refresh_token` |
| `code_verifier` | `string` | Yes (PKCE) | 43–128 characters from `[A-Za-z0-9\-._~]` |

### Stage 4: Topology C Scaffolding
- **`SKILL.md` ($\le 150$ lines)**: Router, high-level protocol sequence diagram, and non-negotiable normative invariants.
- **`cheatsheet.md`**: Tabular matrix of endpoints, headers, query params, error codes, and status codes.
- **`patterns.md`**: End-to-end request/response flows, minimal curl commands, and implementation idioms.
- **`glossary.md`**: Formal protocol terminology, RFC definitions, and anti-synonyms.
- **`references/`**: Annotated spec excerpts or schema definitions.
- **Contract Verification:** Write automated test fixtures validating real request/response payloads against the schema.

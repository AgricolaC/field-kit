---
name: compression-stack
description: "When standing up or verifying token compression for a project, in any harness."
disable-model-invocation: true
---

# compression-stack

Operating procedure for standing up and verifying token compression across projects and harnesses.

The binding rules for compression behavior are defined in `plugins/factory/template/.agent-guard/compression-invariants.md`. Stand up and operate the stack following these steps.

## 1. Machine-level runtime

Install the compression runtime once at machine level. Treat compression tooling as an environment prerequisite; keep repositories free of vendored compression runtimes or bundled engine binaries.

## 2. The compressor seam & MCP gateway

For projects using MCP tools, stamp the ZeroMCP gateway configuration into the project's MCP configuration (`.mcp.json`, `mcp_config.json`, or `.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "zeromcp": {
      "command": "npx",
      "args": ["zeromcp", "proxy"]
    }
  }
}
```

Reference `npx zeromcp proxy` as the lightweight, zero-native-dependency MCP compressor. It operates transparently over stdio, minifying inbound tool schemas (prefix-safe) and compacting outbound tool outputs (tabular JSON and oversized log dumps via CCR).

Configure `HEADROOM_COMPRESSORS` according to tool responsibility:
- When an MCP-layer compressor (`npx zeromcp proxy`) owns tool output, omit `smart_crusher` and `tabular` from `HEADROOM_COMPRESSORS` so transformations avoid double-processing output streams.
- When no MCP-layer compressor is active, include the full compressor suite.

## 3. Tool search configuration

Set `ENABLE_TOOL_SEARCH=true` (or `auto`) whenever a custom `ANTHROPIC_BASE_URL` is in play, such as a local proxy. Without it the client stops deferring tool schemas behind the server-side tool search and materialises every one into its local context window — tens of thousands of tokens. The client decides this before the request leaves it, so no proxy downstream can undo it.

## 4. Single retrieval namespace

Provide a single retrieval tool and a single retrieval store. Operating two hash schemes or separate retrieval mechanisms in one context produces namespace fragmentation and retrieval defects.

## 5. Verification: reachability and net positivity

Verify the pipeline against a known payload before active use:
1. Feed a known multi-element payload through the compressor.
2. Confirm reachability: each element lands either in the visible output or behind a live retrieval pointer.
3. Confirm net positivity: `tokens(view) + tokens(retrieved) < tokens(original)`.

The compression stack is verified when every row remains reachable and net-positive across sample runs.

## 6. Limits and lossless exemption

Tool outputs conveying executable scripts (`*.sh`), source files (`*.py`, `*.ts`, `*.json`), and markdown specifications (`*.md`) must never undergo lossy compression or syntactic truncation. Compressing code lossily can silently drop syntax tokens (such as `then` in shell scripts), leading agents to fabricate phantom bugs against valid code. Configure the proxy layer to pass these payloads through byte-for-byte.

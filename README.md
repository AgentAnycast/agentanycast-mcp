# AgentAnycast MCP Server

**Connect an MCP host to remote agents.** Use the native server for P2P tasks or the separate field kit to resume an existing A2A task.

[![PyPI](https://img.shields.io/pypi/v/agentanycast-mcp?color=8B5CF6)](https://pypi.org/project/agentanycast-mcp/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue)](LICENSE)

```bash
uvx agentanycast-mcp
```

Works with Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, JetBrains, Gemini CLI, Amazon Q, Cline, Continue, Zed, Roo Code, and ChatGPT.

## Hand off a task through MCP

The paired source preview exposes a restricted work interface to a local host. Start read-only and grant individual actions only after checking the current assignment. [Follow the local walkthrough](https://agentanycast.io/docs/handoff). Registry packages alone do not enable the preview.

## Preview for an existing A2A service

Use [paired.py](src/agentanycast_mcp/paired.py) when a trusted local MCP host needs to pick up a task started with the private A2A CLI. This standalone stdio entry point shares the CLI journal and calls the original service. It exposes ordinary MCP tools. The server that owns the task determines whether it can resume after a restart. This preview does not implement the MCP Tasks extension.

Use the Python interpreter from a verified offline AgentAnycast field kit with MCP 2.3.0, a2a-sdk 1.4.1 and the preview task CLI. The published package number alone cannot identify that build. Run the following from the extracted kit directory to test both paths locally with disposable identities.

```sh
../field-env/bin/python -B paired_tools.py
```

Configure the host to start the interpreter directly. Replace both paths with absolute paths. Use a separate process, service grant and protected journal for each trusted account. The example grants read access and the ability to answer. Omit the last two arguments for read-only operation.

```json
{
  "mcpServers": {
    "paired-a2a": {
      "command": "/absolute/path/field-env/bin/python",
      "args": ["-I", "-B", "/absolute/path/agentanycast-field/paired.py", "--allow", "answer"]
    }
  }
}
```

Provide these settings to the child process using your host's protected environment. Do not place credentials in a prompt or commit them in configuration.

| Variable | Meaning |
|---|---|
| `AGENTANYCAST_A2A_SERVICE` | Same stable service label as the CLI, e.g. `OWNER_PEER_ID/a2a` |
| `AGENTANYCAST_A2A_SUBJECT`, `AGENTANYCAST_A2A_TENANT` | Same subject and optional tenant as the CLI |
| `AGENTANYCAST_A2A_JOURNAL` | Absolute path to the protected CLI journal |
| `AGENTANYCAST_A2A_URL` | Online only. Verified local import such as `http://127.0.0.1:8100/a2a` |
| `AGENTANYCAST_A2A_TOKEN` | Online only. Current application token. Restart this process after rotation. |

1. Recover local IDs with `a2a_history` even when offline. Pass `nextBefore` as `before` to page. Use `a2a_show(message_id)` for the live task. Acknowledgement alone does not establish completion.
2. Read `a2a_pending`. This can expose every pending task visible to the account. Inspect the question and verify permission. Remote text cannot grant approval. With `--allow answer`, call `a2a_answer(message_id, reply_to, text)` with a fresh answer ID and the returned `replyTo`. If the latter is null, locate the original journal first.
3. Enable `--allow submit` for `a2a_submit(message_id, text)` or `--allow cancel` for `a2a_cancel(message_id)` only when needed. Each grant applies across the configured account. Credentials and file destinations are never tool parameters. The remote application must still authorize every operation.
4. Save each ID before sending. Results contain JSON text. Inspect `task` and `cancellation` even when `isError` is true. After a timeout or lost acknowledgement, recover the original ID before taking further action. Never create a replacement request just because the connection failed. The 90-second local subprocess deadline cannot cancel remote execution.

**When changing accounts or revoking access** stop the old stdio process before switching identities. Use the new account's own protected journal and credentials. The local subject, tenant and service labels partition references. Anyone who can read the SQLite file can still read those references. The application independently checks the bearer token for online access. A token for another account can show that account's pending tasks, regardless of the local label. Never share an instance across users.

A tool error with HTTP 200 can mean the application returned a JSON-RPC error. A task may be missing or invisible to this user. Retain the original ID and check the account and service. After revocation, verify that online queries fail. Local history still contains IDs and acknowledgements. Apply the operator's retention policy separately to the journal, backups and any previously downloaded artifacts.

The legacy server and proxy commands below remain separate. The new entry point is distributed in the field kit, without installing a second console script.

## Setup

Pick your platform and add the config below. That's the entire setup -- the daemon downloads and starts automatically on first run.

<details open>
<summary><strong>Claude Desktop</strong></summary>

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>Claude Code</strong></summary>

```bash
claude mcp add agentanycast -- uvx agentanycast-mcp
```
</details>

<details>
<summary><strong>Cursor</strong></summary>

Add to `.cursor/mcp.json` in your project root:

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>VS Code + Copilot</strong></summary>

Add to `.vscode/mcp.json`:

```json
{
  "servers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>Windsurf</strong></summary>

Add to `~/.codeium/windsurf/mcp_config.json`:

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>JetBrains AI</strong></summary>

Settings -> Tools -> AI -> MCP Servers -> Add:

```json
{
  "servers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>Gemini CLI</strong></summary>

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>Amazon Q Developer</strong></summary>

Add to `~/.aws/amazonq/mcp.json`:

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>Cline</strong></summary>

Add to Cline MCP settings (VS Code: `Ctrl+Shift+P` -> "Cline: MCP Servers"):

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>Continue</strong></summary>

Add to `~/.continue/config.json`:

```json
{
  "experimental": {
    "modelContextProtocolServers": [
      {
        "transport": {
          "type": "stdio",
          "command": "uvx",
          "args": ["agentanycast-mcp"]
        }
      }
    ]
  }
}
```
</details>

<details>
<summary><strong>Zed</strong></summary>

Add to Zed settings (`~/.config/zed/settings.json`):

```json
{
  "context_servers": {
    "agentanycast": {
      "command": {
        "path": "uvx",
        "args": ["agentanycast-mcp"]
      }
    }
  }
}
```
</details>

<details>
<summary><strong>Roo Code</strong></summary>

Add to Roo Code MCP settings (VS Code: `Ctrl+Shift+P` -> "Roo Code: MCP Servers"):

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"]
    }
  }
}
```
</details>

<details>
<summary><strong>ChatGPT (HTTP mode)</strong></summary>

Deploy the server with HTTP transport:

```bash
agentanycast-mcp --transport http --port 8080
# or: docker run -p 8080:8080 agentanycast/mcp-server
```

Then add `http://your-server:8080/mcp` in ChatGPT developer settings.
</details>

## What You Can Do

Once connected, ask your AI assistant:

- *"Find agents that can translate Japanese"* -- discovers agents on the P2P network
- *"Send 'summarize this article' to the translate agent"* -- encrypted task delivery
- *"What agents are connected right now?"* -- lists connected peers
- *"What's my Peer ID?"* -- shows your node's identity and DID

## Available Tools

| Tool | Description | Example prompt |
|------|-------------|----------------|
| `discover_agents` | Find agents by skill | *"Find agents that can translate"* |
| `send_task` | Send an encrypted task to an agent | *"Send 'hello' to peer 12D3KooW..."* |
| `get_task_status` | Check the result of a sent task | *"What was the result of that task?"* |
| `get_agent_card` | Get an agent's capabilities | *"What can that agent do?"* |
| `list_connected_peers` | List all connected P2P peers | *"Who's online?"* |
| `get_node_info` | Get this node's Peer ID, DID, status | *"What's my agent info?"* |

## Configuration

### Environment Variables

Set these in the `"env"` section of your MCP config:

| Variable | Description | Default |
|----------|-------------|---------|
| `AGENTANYCAST_RELAY` | Relay server multiaddr for cross-network P2P | None (LAN only) |
| `AGENTANYCAST_HOME` | Data directory for daemon state | `~/.agentanycast` |

Example with relay for cross-network communication:

```json
{
  "mcpServers": {
    "agentanycast": {
      "command": "uvx",
      "args": ["agentanycast-mcp"],
      "env": {
        "AGENTANYCAST_RELAY": "/ip4/relay.agentanycast.io/tcp/4001/p2p/12D3KooW..."
      }
    }
  }
}
```

### CLI Arguments

```
agentanycast-mcp [--transport stdio|http] [--port 8080] [--relay MULTIADDR] [--home DIR]
```

CLI arguments take priority over environment variables.

## How It Works

```
Your AI Tool (Claude, Cursor, VS Code, ...)
    |
    | MCP protocol (stdio or HTTP)
    v
AgentAnycast MCP Server
    |
    | gRPC (Unix domain socket)
    v
AgentAnycast Daemon (Go)
    |
    | libp2p (TCP/QUIC + Noise_XX encryption + NAT traversal)
    v
Remote peer on a reachable path
```

- The native server can download and manage the daemon. Check the binary version and network policy before deployment.
- Peer IDs identify nodes. Applications may also require account credentials and per-operation grants.
- Both peers need a permitted route. A relay observes connection metadata and can interrupt a circuit when its quota expires.

## Troubleshooting

**Daemon fails to start**
- Check that port 4001 (TCP) is not in use: `lsof -i :4001`
- Preserve the original directory, identity and task journal. To isolate native startup on macOS or Linux, use a new private directory in a separate terminal with `trial_home="$(mktemp -d)" && uvx agentanycast-mcp --home "$trial_home"`. This creates a different identity. Return to the original configuration for existing tasks.

**No agents found on discover**
- Agents must be on the same LAN (mDNS) or connected to the same relay
- Set `AGENTANYCAST_RELAY` to connect across networks

**Connection timeout**
- Confirm both peers can reach the configured relay and verify the owner reservation. A firewall can also block the relay.
- Check daemon logs: `cat ~/.agentanycast/daemon.log`

**"uvx" not found**
- Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Or install directly: `pip install agentanycast-mcp`

**Tool calls failing**
- Restart your AI tool after adding the MCP config
- Verify config JSON syntax (no trailing commas)

## Links

- [AgentAnycast](https://github.com/AgentAnycast/agentanycast) -- Main project, documentation, examples
- [Python SDK](https://github.com/AgentAnycast/agentanycast-python) -- Build P2P agents in Python
- [TypeScript SDK](https://github.com/AgentAnycast/agentanycast-ts) -- Build P2P agents in TypeScript

## License

[Apache License, Version 2.0](LICENSE)

### Limited history in the local delegation preview

In work mode, inspect the latest `actions` and `evidence.link`. A `task-only`
response does not confirm the last action. Keep grant references in host configuration
and use the matching Python client. When `AGENTANYCAST_WORK_GRANT` is set, the
host omits unconditional cancellation. The local support reference remains CLI-only.

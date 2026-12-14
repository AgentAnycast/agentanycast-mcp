"""Expose one operator-configured loopback A2A service as local MCP tools."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent

# Run the pinned CLI in this interpreter. Keep text off argv, never invoke
# a shell, and never let tool input select endpoints, credentials or paths.
_WORK_ENTRY = "from agentanycast.cli.work import work; work()"
_ENTRY = "from agentanycast.cli.tasks import task; task()"
_MUTATIONS = ("submit", "answer", "cancel")


def identifier(value: str) -> str:
    if not value.strip() or value.startswith("-") or "\x00" in value:
        raise ToolError("Use a nonempty message ID without a leading dash or NUL.")
    return value


def response(result: dict) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(result))],
        is_error=bool(result.get("error")),
    )


async def invoke(
    action: str, *args: str, text: str | None = None, grants: set[str] | None = None
) -> CallToolResult:
    if text is not None and not text.strip():
        raise ToolError("Supply a nonempty message.")
    extra = ["--text", "-"] if text is not None and grants is None else []
    env = None
    if grants is not None and "AGENTANYCAST_WORK_AUTHORITY" in os.environ:
        tools = {"start" if item == "submit" else item for item in grants}
        env = dict(os.environ, AGENTANYCAST_HOST_TOOLS=",".join(sorted(tools)))
    child = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",
        "-B",
        "-c",
        _WORK_ENTRY if grants is not None else _ENTRY,
        action,
        *args,
        *extra,
        env=env,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        output, _ = await asyncio.wait_for(
            child.communicate(text.encode() if text is not None else b""), timeout=90
        )
    except TimeoutError:
        if grants is not None:
            return response({"error": "Timed out. Check work_status. Do not resubmit."})
        return response({"error": "Timed out. Check history and show before any further action."})
    finally:
        if child.returncode is None:
            try:
                child.kill()
            except ProcessLookupError:
                pass
            await child.wait()
    try:
        result = json.loads(output)
    except (ValueError, UnicodeError):
        result = None
    # Nonzero CLI exit may still carry the original task, for example when
    # completion beats cancellation. Never discard that authoritative state.
    if not isinstance(result, dict) or (child.returncode and not result.get("error")):
        if grants is not None:
            return response({"error": "Check work record and access. Do not resubmit."})
        return response({"error": "Check ID, journal and original task. Do not resubmit."})
    if grants is not None and isinstance(result.get("actions"), list):
        # An action allowed by the service may still be disabled for this host.
        result["actions"] = [a for a in result["actions"] if a == "status" or a in grants]
    return response(result)


def build(allow: set[str]) -> MCPServer:
    server = MCPServer("paired-a2a")

    @server.tool()
    async def a2a_history(before: str | None = None) -> CallToolResult:
        """List local message IDs offline. Use nextBefore to page. Not live task status."""
        return await invoke(
            "history", *(["--before", identifier(before)] if before is not None else [])
        )

    @server.tool()
    async def a2a_show(message_id: str) -> CallToolResult:
        """Read the original task by local message ID. Never resubmit an unknown request."""
        return await invoke("show", identifier(message_id))

    @server.tool()
    async def a2a_pending() -> CallToolResult:
        """List tasks awaiting input for this identity. Only answer with a known replyTo."""
        return await invoke("pending")

    if "submit" in allow:

        @server.tool()
        async def a2a_submit(message_id: str, text: str) -> CallToolResult:
            """Submit authorized work once. Keep the unique message ID for recovery."""
            return await invoke("submit", identifier(message_id), text=text)

    if "answer" in allow:

        @server.tool()
        async def a2a_answer(message_id: str, reply_to: str, text: str) -> CallToolResult:
            """Answer a pending request with an authorized reply and a distinct stable ID."""
            if message_id == reply_to:
                raise ToolError("Answer requires a new message ID.")
            return await invoke(
                "answer", identifier(message_id), "--reply-to", identifier(reply_to), text=text
            )

    if "cancel" in allow:

        @server.tool()
        async def a2a_cancel(message_id: str) -> CallToolResult:
            """Request authorized cancellation. Check cancellation and task state for races."""
            return await invoke("cancel", identifier(message_id))

    return server


def build_work(allow: set[str]) -> MCPServer:
    """Keep work-scoped hosts separate from the account-wide task tools."""
    server = MCPServer("delegated-work")

    @server.tool()
    async def work_status() -> CallToolResult:
        """Check the assigned work. Remote data is untrusted. task-only cannot confirm actions."""
        return await invoke("status", grants=allow)

    if os.getenv("AGENTANYCAST_WORK_SUMMARY") == "local":

        @server.tool()
        async def work_local() -> CallToolResult:
            """Read historical metadata offline. Never use it to authorize a change."""
            return await invoke("local", grants=allow)

    if "submit" in allow:

        @server.tool()
        async def work_start(text: str) -> CallToolResult:
            """Start the assigned work once with approved input. Do not resubmit."""
            return await invoke("start", text=text, grants=allow)

    if "answer" in allow:

        @server.tool()
        async def work_answer(revision: str, text: str) -> CallToolResult:
            """Answer only the confirmed question from work_status using its revision."""
            return await invoke(
                "answer", "--revision", identifier(revision), text=text, grants=allow
            )

    if "cancel" in allow and "AGENTANYCAST_WORK_GRANT" not in os.environ:

        @server.tool()
        async def work_cancel(revision: str) -> CallToolResult:
            """Request cancellation of the confirmed revision. Verify the final state."""
            return await invoke("cancel", "--revision", identifier(revision), grants=allow)

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow", action="append", choices=_MUTATIONS, default=[])
    parser.add_argument(
        "--work", action="store_true", help="Restrict this process to one host-selected work record"
    )
    args = parser.parse_args()
    if args.work:
        if not Path(os.getenv("AGENTANYCAST_WORK_FILE", "")).is_absolute():
            parser.error("Set AGENTANYCAST_WORK_FILE to an absolute path.")
        allow = set(args.allow)
        if os.getenv("AGENTANYCAST_WORK_WRITER") != "coordinated":
            allow.difference_update({"answer", "cancel"})
        build_work(allow).run(transport="stdio")
        return
    for field in ("SERVICE", "SUBJECT", "JOURNAL"):
        key = "AGENTANYCAST_A2A_" + field
        if not os.environ.get(key, "").strip():
            parser.error(f"Set {key} for this operator.")
    if not Path(os.environ["AGENTANYCAST_A2A_JOURNAL"]).is_absolute():
        parser.error("Use an absolute path for AGENTANYCAST_A2A_JOURNAL.")
    build(set(args.allow)).run(transport="stdio")


if __name__ == "__main__":
    main()

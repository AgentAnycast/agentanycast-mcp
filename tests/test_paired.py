"""Preview-only MCP tool registration and subprocess boundary tests."""

import asyncio
import json
from unittest.mock import AsyncMock, Mock

import pytest

pytest.importorskip("mcp.server.mcpserver", reason="paired tools require the MCP 2 preview stack")
from agentanycast_mcp import paired  # noqa: E402


@pytest.mark.parametrize("invalid", ["", "  ", "--endpoint", "-h", "x\0y"])
def test_reject_invalid_identifier(invalid):
    with pytest.raises(paired.ToolError):
        paired.identifier(invalid)


@pytest.mark.parametrize("permission", [None, "submit", "answer", "cancel"])
def test_grants_are_independent(permission):
    server = paired.build({permission} if permission else set())
    tools = asyncio.run(server.list_tools())
    expected = {"a2a_history", "a2a_pending", "a2a_show"}
    if permission:
        expected.add("a2a_" + permission)
    assert {item.name for item in tools} == expected
    for item in tools:
        assert set(item.input_schema["properties"]) <= {"message_id", "reply_to", "text", "before"}


def test_prompt_uses_stdin_and_errors_preserve_known_state(monkeypatch):
    result = {"error": "already ended", "task": {"id": "original"}}
    child = Mock(returncode=1)
    child.communicate = AsyncMock(return_value=(json.dumps(result).encode(), None))
    start = AsyncMock(return_value=child)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", start)
    reply = asyncio.run(paired.invoke("submit", "job", text="private body"))
    assert "private body" not in start.call_args.args
    child.communicate.assert_awaited_once_with(b"private body")
    assert reply.is_error
    assert json.loads(reply.content[0].text) == result


@pytest.mark.parametrize("failure", [TimeoutError, asyncio.CancelledError])
def test_interruption_reaps_child_without_another_request(monkeypatch, failure):
    child = Mock(returncode=None)
    child.communicate = AsyncMock(side_effect=failure)
    child.wait = AsyncMock()
    start = AsyncMock(return_value=child)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", start)
    if failure is TimeoutError:
        assert asyncio.run(paired.invoke("cancel", "job")).is_error
    else:
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(paired.invoke("cancel", "job"))
    start.assert_awaited_once()
    child.kill.assert_called_once()
    child.wait.assert_awaited_once()


@pytest.mark.parametrize("permission", ["local", "disabled", "true"])
def test_local_summary_explicitly_granted(monkeypatch, permission):
    monkeypatch.setenv("AGENTANYCAST_WORK_SUMMARY", permission)
    expected = {"work_status"}
    if permission == "local":
        expected.add("work_local")
    assert {t.name for t in asyncio.run(paired.build_work(set()).list_tools())} == expected


def test_grant_profile_never_exposes_unconditional_cancel_or_private_reference(monkeypatch):
    monkeypatch.setenv("AGENTANYCAST_WORK_GRANT", "approved")
    monkeypatch.delenv("AGENTANYCAST_WORK_SUMMARY", raising=False)
    tools = asyncio.run(paired.build_work({"submit", "answer", "cancel"}).list_tools())
    assert {t.name for t in tools} == {"work_status", "work_start", "work_answer"}

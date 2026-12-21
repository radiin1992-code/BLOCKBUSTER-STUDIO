"""Regression tests for the FastMCP request context ownership helper."""

from app import mcp_server


def test_session_owner_does_not_require_nonexistent_session_id():
    class FastMCPContextWithoutSessionId:
        pass

    assert mcp_server.session_owner(FastMCPContextWithoutSessionId()) == mcp_server.OWNER_ID


def test_session_owner_is_stable_for_the_private_bearer_workspace():
    assert mcp_server.session_owner(object()) == mcp_server.session_owner(object())

import json
from typing import Any, Dict, List
import httpx
from app.core.config import get_settings

ALLOWED_MCP_TOOLS = {"search_jobs_by_resume", "search_jobs_by_keyword"}


def _parse_mcp_jobs(result: Any) -> List[Dict[str, Any]]:
    """Extracts job list from standard MCP JSON-RPC result payloads."""
    if not isinstance(result, dict):
        return []
    if isinstance(result.get("jobs"), list):
        return result["jobs"]
    content = result.get("content")
    if isinstance(content, list):
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str):
                try:
                    parsed = json.loads(item["text"])
                    if isinstance(parsed, list):
                        return parsed
                    if isinstance(parsed, dict) and isinstance(parsed.get("jobs"), list):
                        return parsed["jobs"]
                except Exception:
                    continue
            elif isinstance(item, dict) and ("title" in item or "job_title" in item):
                return content
    return []


class AlumnxMCPClient:
    """
    Client for the official Alumnx Jobs MCP server.
    Only invokes `search_jobs_by_resume` and `search_jobs_by_keyword`.
    Never invokes `post_job`. Never logs `ALUMNX_MCP_URL`.
    """

    def __init__(self):
        self.settings = get_settings()
        self.mcp_url = self.settings.alumnx_mcp_url.strip()
        self.timeout = self.settings.alumnx_mcp_timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self.mcp_url) and "example.com" not in self.mcp_url

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if tool_name not in ALLOWED_MCP_TOOLS:
            raise ValueError(f"Tool '{tool_name}' is not permitted.")

        if not self.is_configured:
            return {
                "status": "unconfigured",
                "jobs": [],
                "error": "ALUMNX_MCP_URL is not configured. Set it in backend .env to fetch live Alumnx Jobs.",
            }

        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }
        headers = {"Accept": "application/json, text/event-stream"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(self.mcp_url, json=payload, headers=headers)
                if resp.status_code in (401, 403):
                    return {
                        "status": "auth_error",
                        "jobs": [],
                        "error": f"Alumnx MCP authentication failed (HTTP {resp.status_code}).",
                    }
                resp.raise_for_status()
                data = resp.json()
                if "error" in data:
                    return {
                        "status": "error",
                        "jobs": [],
                        "error": f"Alumnx MCP tool error: {data['error'].get('message', 'Unknown error')}",
                    }
                result = data.get("result", data)
                jobs = _parse_mcp_jobs(result)
                return {"status": "ok", "jobs": jobs, "error": None}
        except httpx.TimeoutException:
            return {
                "status": "timeout",
                "jobs": [],
                "error": "Alumnx MCP request timed out. Please retry.",
            }
        except Exception as exc:
            return {
                "status": "error",
                "jobs": [],
                "error": f"Alumnx MCP request failed: {type(exc).__name__}",
            }

    async def search_jobs_by_resume(self, resume_text: str, top_n: int = 10) -> Dict[str, Any]:
        return await self.call_tool(
            "search_jobs_by_resume",
            {"resumeText": resume_text[:10000], "topN": top_n},
        )

    async def search_jobs_by_keyword(self, keyword: str, top_n: int = 10) -> Dict[str, Any]:
        return await self.call_tool(
            "search_jobs_by_keyword",
            {"keyword": keyword, "topN": top_n},
        )

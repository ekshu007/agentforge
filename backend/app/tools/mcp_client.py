import sys
from langchain_mcp_adapters.client import MultiServerMCPClient
from app.config import settings

NPX = "npx.cmd" if sys.platform == "win32" else "npx"


def get_mcp_client() -> MultiServerMCPClient:
    return MultiServerMCPClient({
        "filesystem": {
            "command": NPX,
            "args": [
                "-y",
                "@modelcontextprotocol/server-filesystem",
                str(settings.WORKSPACE_DIR),
            ],
            "transport": "stdio",
        }
    })


async def get_fs_tools():
    return await get_mcp_client().get_tools()
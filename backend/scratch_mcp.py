import asyncio
from app.tools.mcp_client import get_fs_tools

async def main():
    tools = await get_fs_tools()
    print([t.name for t in tools])

asyncio.run(main())
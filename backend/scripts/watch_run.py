import asyncio
import json
import sys

from websockets.asyncio.client import connect

FINAL = ("completed", "rejected", "failed", "interrupted")


async def main(run_id: str) -> None:
    async with connect(f"ws://localhost:8000/ws/runs/{run_id}") as ws:
        async for msg in ws:
            e = json.loads(msg)
            if e["type"] == "step":
                short = {k: str(v)[:90] for k, v in e["data"].items()}
                print(f"[{e['node']}] {short}")
            else:
                print(f"STATUS: {e['status']} {e.get('error') or ''}")
                if e["status"] in FINAL:
                    break


asyncio.run(main(sys.argv[1]))

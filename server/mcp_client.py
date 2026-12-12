import json
import sys
from pathlib import Path
import argparse
import asyncio
from mcp_use import MCPClient

CONFIG_PATH = Path(__file__).resolve().parent/ "mcp_config.json"
SERVER = "jobcard"

def load_config(path):
    config = json.loads(path.read_text(encoding="utf-8"))
    server = config["mcpServers"]["jobcard"]
    if server["command"] == "python":
        server["command"] = sys.executable
    server["args"] = [
                str(path.parent / arg) if arg.endswith(".py") else arg
                for arg in server.get("args", [])
            ]
    return config

def show(result) -> int:
    """Print a tool result. Returns the exit code: 0 = ok, 1 = the tool reported an error."""
    text = "\n".join(block.text for block in result.content if getattr(block, "text", None))
    try:
        print(json.dumps(json.loads(text), indent=2, ensure_ascii=False))
    except json.JSONDecodeError:
        print(text)
    return 1 if result.isError else 0

async def run(args:argparse.Namespace ):
    client = MCPClient.from_dict(load_config(CONFIG_PATH))
    try:
        try: 
            await client.create_all_sessions()
        except Exception as exc: 
            print(f"Could not start the server ({type(exc).__name__}).")
            print("Run `python mcp_server.py` by hand to see its error (Ctrl+C to stop it).")
            return 1
        
        session = client.get_session(SERVER)

        if args.command == "tools":
            for tool in await session.list_tools():
                summary = (tool.description or "").strip().splitlines()[0] if tool.description else ""
                print(f"{tool.name}: {summary}")
            return 0

        if args.command == "ads":
            return show(await session.call_tool(name="list_ads", arguments={}))
        if args.command == "analyze":
            ad_id = args.ad_id.zfill(2)
            return show(await session.call_tool(name="analyze_ad", arguments={"ad_id": ad_id}))
        if args.command == "analyze-text":
            ad_text = Path(args.path).read_text(encoding="utf-8")
            return show(await session.call_tool(name="analyze_ad_text", arguments={"ad_text": ad_text}))
        return 1
    finally:
            await client.close_all_sessions()

def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Command-line client for the JobCard MCP server.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("tools", help="list the server's tools")
    commands.add_parser("ads", help="list the saved ad IDs")
    analyze = commands.add_parser("analyze", help="analyze one saved ad (costs a little)")
    analyze.add_argument("ad_id", help='an ID from "ads", like 07')
    text = commands.add_parser("analyze-text", help="analyze a text file (costs a little)")
    text.add_argument("path", help="path to a .txt file with one job ad")
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(asyncio.run(run(parse_args(sys.argv[1:]))))
        





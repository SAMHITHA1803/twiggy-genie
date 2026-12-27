import json
from contextlib import asynccontextmanager
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from backend.agent.config import MCP_URL
@asynccontextmanager
async def connect_mcp(token):
    async with streamablehttp_client(MCP_URL,headers={"Authorization":f"Bearer {token}"}) as (read,write,_):
        async with ClientSession(read,write) as session:
            await session.initialize()
            yield session
async def discover_tools(session): return (await session.list_tools()).tools
async def call_mcp_tool(session,tool_name,arguments):
    r=await session.call_tool(tool_name,arguments=arguments)
    text=" ".join(x.text for x in r.content if hasattr(x,"text"))
    if r.isError:return {"success":False,"error":text}
    data=getattr(r,"structuredContent",None)
    if data is None:
        try:data=json.loads(text)
        except ValueError:data=text
    return {"success":True,"data":data}

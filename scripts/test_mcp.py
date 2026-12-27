
import asyncio
import json

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamablehttp_client
)


BASE_URL = "http://127.0.0.1:8000"


async def main():

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanuts"],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    print("Evaluation token generated")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        f"{BASE_URL}/mcp",
        headers=headers
    ) as (read, write, _):

        async with ClientSession(
            read, write
        ) as session:

            await session.initialize()

            print("\nMCP connection successful!")

            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print("-", tool.name)

            print("\nTesting restaurant search...")

            result = await session.call_tool(
                "search_restaurants",
                arguments={
                    "max_price": 300,
                    "limit": 2
                }
            )

            if result.isError:
                raise RuntimeError(
                    str(result.content)
                )

            print(json.dumps(
                result.model_dump(mode="json"),
                indent=2
            ))

            print("\nTesting view_cart...")

            cart = await session.call_tool(
                "view_cart",
                arguments={}
            )

            if cart.isError:
                raise RuntimeError(
                    str(cart.content)
                )

            print(json.dumps(
                cart.model_dump(mode="json"),
                indent=2
            ))

            print("\nMCP tests completed!")


if __name__ == "__main__":
    asyncio.run(main())

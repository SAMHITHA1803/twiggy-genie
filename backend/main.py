
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.routes.auth_routes import (
    router as auth_router
)

from backend.routes.restaurant_routes import (
    router as restaurant_router
)

from backend.routes.cart_routes import (
    router as cart_router
)

from backend.routes.order_routes import (
    router as order_router
)

from backend.mcp_server.server import mcp

from backend.mcp_server.middleware import (
    MCPAuthMiddleware
)

from backend.routes.chat_routes import (
    router as chat_router
)


mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():

        print("Twiggy MCP server started")

        yield

        print("Twiggy MCP server stopped")


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(auth_router)
app.include_router(restaurant_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(chat_router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie API",
        "mcp_endpoint": "/mcp"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# Keep this mount AFTER all REST routes.

# Genie web app and bonus endpoints
from pathlib import Path
from fastapi.responses import FileResponse
from backend.routes.group_routes import router as group_router
app.include_router(group_router)
from backend.routes.context_routes import router as context_router
app.include_router(context_router)

@app.get("/app", include_in_schema=False)
def web_app():
    return FileResponse(Path(__file__).resolve().parent.parent / "frontend" / "index.html")


# Authenticated voice input
from backend.routes.voice_routes import router as voice_router
app.include_router(voice_router)

app.mount(
    "/",
    MCPAuthMiddleware(mcp_app)
)


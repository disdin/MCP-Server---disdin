#!/usr/bin/env python3
"""
Authenticated MCP Server using Starlette middleware wrapper
"""
from fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse, JSONResponse
from starlette.requests import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.routing import Route, Mount
import uvicorn

API_KEY = "my_secret_api_key"

# Create the MCP server
mcp = FastMCP(name="AuthenticatedMCP", auth=None)

@mcp.tool()
def greet(name: str) -> str:
    """Returns a simple greeting."""
    return f"Hello, {name}!"

@mcp.tool()
def add_numbers(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b

@mcp.tool()
def get_weather(city: str) -> str:
    """Get weather information for a city."""
    return f"The weather in {city} is sunny and 25°C!"

@mcp.tool()
def calculate_tip(bill_amount: float, tip_percentage: float = 15.0) -> dict:
    """Calculate tip and total amount for a bill."""
    tip_amount = bill_amount * (tip_percentage / 100)
    total_amount = bill_amount + tip_amount
    return {
        "bill_amount": bill_amount,
        "tip_percentage": tip_percentage,
        "tip_amount": round(tip_amount, 2),
        "total_amount": round(total_amount, 2)
    }

# Authentication middleware
class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Allow health endpoints
        if request.url.path in ("/", "/health"):
            return await call_next(request)
        
        # Check API key for MCP endpoints
        if request.url.path.startswith("/mcp"):
            api_key = request.headers.get("x-api-key")
            if api_key != API_KEY:
                return JSONResponse(
                    {"error": "Unauthorized - Invalid API key"}, 
                    status_code=401
                )
        
        return await call_next(request)

# Health check endpoints
async def health_check(request):
    return PlainTextResponse("OK")

async def root_check(request):
    return PlainTextResponse("Authenticated MCP Server is running")

# Create the main Starlette app
app = Starlette(
    routes=[
        Route("/", root_check),
        Route("/health", health_check),
        Mount("/mcp", mcp.http_app()),
    ]
)

# Add authentication middleware
app.add_middleware(AuthMiddleware)

if __name__ == "__main__":
    print("Starting Authenticated MCP Server on port 8009...")
    uvicorn.run(app, host="0.0.0.0", port=8009) 
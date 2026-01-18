#!/usr/bin/env python3
"""
MCP Server for Cursor Integration
Simple MCP server that Cursor can connect to directly via stdio transport.
"""
from fastmcp import FastMCP
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create the MCP server for Cursor
mcp = FastMCP(name="CursorMCPServer", auth=None)

@mcp.tool()
def greet(name: str) -> str:
    """Returns a simple greeting."""
    logger.info(f"Greet tool called with name: {name}")
    return f"Hello, {name}! This is from your MCP server connected to Cursor."

@mcp.tool()
def add_numbers(a: int, b: int) -> int:
    """Add two numbers together."""
    logger.info(f"Add numbers tool called: {a} + {b}")
    result = a + b
    return result

@mcp.tool()
def get_weather(city: str) -> str:
    """Get weather information for a city."""
    logger.info(f"Weather tool called for city: {city}")
    return f"The weather in {city} is sunny and 25°C! (This is a demo response from MCP)"

@mcp.tool()
def calculate_tip(bill_amount: float, tip_percentage: float = 15.0) -> dict:
    """Calculate tip and total amount for a bill."""
    logger.info(f"Tip calculator called: ${bill_amount} with {tip_percentage}% tip")
    tip_amount = bill_amount * (tip_percentage / 100)
    total_amount = bill_amount + tip_amount
    return {
        "bill_amount": bill_amount,
        "tip_percentage": tip_percentage,
        "tip_amount": round(tip_amount, 2),
        "total_amount": round(total_amount, 2),
        "message": f"Tip: ${tip_amount:.2f}, Total: ${total_amount:.2f}"
    }

@mcp.tool()
def write_file(filename: str, content: str) -> str:
    """Write content to a file."""
    try:
        with open(filename, 'w') as f:
            f.write(content)
        logger.info(f"File written: {filename}")
        return f"Successfully wrote content to {filename}"
    except Exception as e:
        logger.error(f"Failed to write file {filename}: {e}")
        return f"Error writing file: {e}"

@mcp.tool()
def read_file(filename: str) -> str:
    """Read content from a file."""
    try:
        with open(filename, 'r') as f:
            content = f.read()
        logger.info(f"File read: {filename}")
        return content
    except Exception as e:
        logger.error(f"Failed to read file {filename}: {e}")
        return f"Error reading file: {e}"

@mcp.tool()
def list_files(directory: str = ".") -> list:
    """List files in a directory."""
    import os
    try:
        files = os.listdir(directory)
        logger.info(f"Listed files in: {directory}")
        return files
    except Exception as e:
        logger.error(f"Failed to list files in {directory}: {e}")
        return []

if __name__ == "__main__":
    print("🚀 Starting MCP Server for Cursor...")
    print("📡 This server will run on stdio transport for Cursor integration")
    print("🔧 Available tools: greet, add_numbers, get_weather, calculate_tip, write_file, read_file, list_files")
    
    # Run with stdio transport for Cursor
    mcp.run(transport="stdio") 
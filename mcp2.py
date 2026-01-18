# server.py (simple MCP server)
from fastmcp import FastMCP
from starlette.responses import PlainTextResponse
from starlette.requests import Request
from pymongo import MongoClient
from datetime import datetime
import json
import time
import traceback
import functools

# MongoDB connection setup
MONGO_URL = "mongodb://PBAPIUser:PBAPIUser123@mdb-qa1.policybazaar.com:27017,mdb-qa2.policybazaar.com:27017,mdb-qa3.policybazaar.com:27017/PBPartnerAPI"
COLLECTION_NAME = "MCPLogs"

# Initialize MongoDB client
try:
    mongo_client = MongoClient(MONGO_URL)
    db = mongo_client.PBPartnerAPI
    logs_collection = db[COLLECTION_NAME]
    print("MongoDB connection established successfully")
except Exception as e:
    print(f"Failed to connect to MongoDB: {e}")
    mongo_client = None
    logs_collection = None

def log_tool_call(func):
    """Decorator to log tool calls to MongoDB"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        timestamp = datetime.utcnow()
        tool_name = func.__name__
        
        # Prepare request data
        request_data = {
            "args": args,
            "kwargs": kwargs
        }
        
        log_entry = {
            "timestamp": timestamp,
            "tool_name": tool_name,
            "request_data": request_data,
            "response_data": None,
            "execution_time_ms": None,
            "status": "started",
            "error": None
        }
        
        try:
            # Execute the original function
            result = func(*args, **kwargs)
            
            # Calculate execution time
            execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            # Update log entry with success data
            log_entry.update({
                "response_data": result,
                "execution_time_ms": round(execution_time, 2),
                "status": "success"
            })
            
            # Log to MongoDB
            if logs_collection is not None:
                try:
                    logs_collection.insert_one(log_entry.copy())
                    print(f"Logged tool call: {tool_name} - Success")
                except Exception as mongo_error:
                    print(f"Failed to log to MongoDB: {mongo_error}")
            
            return result
            
        except Exception as e:
            # Calculate execution time even on error
            execution_time = (time.time() - start_time) * 1000
            
            # Update log entry with error data
            log_entry.update({
                "execution_time_ms": round(execution_time, 2),
                "status": "error",
                "error": {
                    "type": type(e).__name__,
                    "message": str(e),
                    "traceback": traceback.format_exc()
                }
            })
            
            # Log to MongoDB
            if logs_collection is not None:
                try:
                    logs_collection.insert_one(log_entry.copy())
                    print(f"Logged tool call: {tool_name} - Error")
                except Exception as mongo_error:
                    print(f"Failed to log to MongoDB: {mongo_error}")
            
            # Re-raise the original exception
            raise
    
    return wrapper

mcp = FastMCP(name="MyHttpFastMCP", auth=None, json_response=True)

# Add this after mcp initialization to disable session requirements
# mcp.session_required = False


# =============================================================================
# TOOLS
# =============================================================================

@mcp.tool()
@log_tool_call
def greet(name: str) -> str:
    """Returns a simple greeting."""
    return f"Hello, {name}!"

@mcp.tool()
@log_tool_call
def add_numbers(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b

@mcp.tool()
@log_tool_call
def get_weather(city: str) -> str:
    """Get weather information for a city."""
    return f"The weather in {city} is sunny and 25°C!"

@mcp.tool()
@log_tool_call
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

# =============================================================================
# RESOURCES
# =============================================================================

@mcp.resource("config://server/settings")
def get_server_config() -> str:
    """Server configuration settings"""
    config = {
        "server_name": "MyHttpFastMCP",
        "version": "1.0.0",
        "mongodb_logging": True,
        "supported_tools": ["greet", "add_numbers", "get_weather", "calculate_tip"],
        "max_connections": 100,
        "timeout_seconds": 30,
        "log_level": "INFO"
    }
    return json.dumps(config, indent=2)

@mcp.resource("docs://api/readme")
def get_api_documentation() -> str:
    """API documentation for the MCP server"""
    return """# MCP Server API Documentation

## Overview
This MCP server provides various tools for calculations, greetings, and weather information.

## Available Tools

### greet(name: str) -> str
Returns a personalized greeting message.
- **Parameters**: name (string) - The name to greet
- **Returns**: Greeting message

### add_numbers(a: int, b: int) -> int  
Adds two numbers together.
- **Parameters**: 
  - a (integer) - First number
  - b (integer) - Second number
- **Returns**: Sum of the two numbers

### get_weather(city: str) -> str
Gets weather information for a specified city.
- **Parameters**: city (string) - City name
- **Returns**: Weather description

### calculate_tip(bill_amount: float, tip_percentage: float = 15.0) -> dict
Calculates tip and total amount for a bill.
- **Parameters**:
  - bill_amount (float) - Original bill amount
  - tip_percentage (float, optional) - Tip percentage (default: 15.0)
- **Returns**: Dictionary with bill details

## Authentication
This server requires API key authentication through the FastAPI proxy.

## Logging
All tool calls are logged to MongoDB with request/response data and execution times.
"""

@mcp.resource("data://users/{user_id}/profile", tags=["user", "profile"])
def get_user_profile(user_id: str) -> str:
    """User profile template - dynamic resource"""
    # In a real application, this would fetch from a database
    user_profiles = {
        "123": {
            "user_id": "123",
            "name": "John Doe",
            "email": "john.doe@example.com",
            "role": "admin",
            "created_at": "2024-01-15",
            "last_login": "2024-08-07",
            "preferences": {
                "theme": "dark",
                "notifications": True,
                "language": "en"
            }
        },
        "456": {
            "user_id": "456", 
            "name": "Jane Smith",
            "email": "jane.smith@example.com",
            "role": "user",
            "created_at": "2024-02-20",
            "last_login": "2024-08-06",
            "preferences": {
                "theme": "light",
                "notifications": False,
                "language": "es"
            }
        }
    }
    
    profile = user_profiles.get(user_id, {
        "user_id": user_id,
        "name": "Unknown User",
        "email": "unknown@example.com",
        "role": "guest",
        "created_at": "N/A",
        "last_login": "N/A",
        "preferences": {
            "theme": "light",
            "notifications": True,
            "language": "en"
        }
    })
    
    return json.dumps(profile, indent=2)

@mcp.resource("logs://mongodb/stats", tags=["logging", "stats"])
def get_mongodb_stats() -> str:
    """MongoDB logging statistics"""
    try:
        if logs_collection is not None:
            total_logs = logs_collection.count_documents({})
            success_logs = logs_collection.count_documents({"status": "success"})
            error_logs = logs_collection.count_documents({"status": "error"})
            
            # Get tool usage stats
            pipeline = [
                {"$group": {"_id": "$tool_name", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ]
            tool_stats = list(logs_collection.aggregate(pipeline))
            
            stats = {
                "total_logs": total_logs,
                "success_logs": success_logs,
                "error_logs": error_logs,
                "success_rate": f"{(success_logs/total_logs*100):.1f}%" if total_logs > 0 else "0%",
                "tool_usage": tool_stats,
                "collection_name": COLLECTION_NAME,
                "database_name": "PBPartnerAPI"
            }
            return json.dumps(stats, indent=2)
        else:
            return json.dumps({"error": "MongoDB not connected"}, indent=2)
    except Exception as e:
        return json.dumps({"error": f"Failed to get stats: {str(e)}"}, indent=2)

# =============================================================================
# PROMPTS
# =============================================================================

@mcp.prompt("system_assistant", tags=["system", "assistant"])
def system_assistant_prompt(role: str = "helpful assistant", expertise: str = "general") -> list:
    """System prompt for configuring an AI assistant"""
    content = f"""You are a {role} with expertise in {expertise}.

Your primary responsibilities:
- Provide accurate and helpful information
- Be concise but thorough in your responses
- Ask clarifying questions when needed
- Maintain a professional and friendly tone
- Use the available MCP tools when appropriate

Available MCP Tools:
- greet: For personalized greetings
- add_numbers: For mathematical calculations
- get_weather: For weather information
- calculate_tip: For bill calculations

Always prioritize user safety and provide reliable information."""

    return [{"role": "system", "content": content}]

@mcp.prompt("user_onboarding", tags=["onboarding", "user"])
def user_onboarding_prompt(user_name: str, user_role: str = "user") -> list:
    """Multi-turn conversation template for user onboarding"""
    messages = [
        {
            "role": "system", 
            "content": f"You are helping onboard a new {user_role} named {user_name}. Be welcoming and informative."
        },
        {
            "role": "assistant", 
            "content": f"Welcome to our MCP-powered system, {user_name}! I'm here to help you get started."
        },
        {
            "role": "assistant", 
            "content": f"As a {user_role}, you have access to various tools and resources. Let me show you what's available:"
        },
        {
            "role": "assistant", 
            "content": """Here are the main features you can use:

🔧 **Tools Available:**
- Personal greetings and interactions
- Mathematical calculations 
- Weather information lookup
- Bill and tip calculations

📚 **Resources Available:**
- Server configuration and documentation
- User profile management
- System statistics and logs

Would you like me to demonstrate any of these features or answer any questions about the system?"""
        }
    ]
    return messages

@mcp.prompt("error_analysis", tags=["analysis", "debugging"])
def error_analysis_prompt(error_type: str, error_message: str, context: str = "") -> list:
    """Prompt template for analyzing errors and providing solutions"""
    content = f"""Please analyze this error and provide a solution:

**Error Type:** {error_type}
**Error Message:** {error_message}
**Context:** {context if context else "No additional context provided"}

Please provide:
1. **Root Cause Analysis:** What likely caused this error?
2. **Immediate Solution:** How to fix this error right now?
3. **Prevention:** How to prevent this error in the future?
4. **Related Issues:** What other problems might be related?

Use the available MCP tools if they can help demonstrate solutions or gather additional information."""

    return [
        {"role": "system", "content": "You are a technical expert specializing in error analysis and debugging. Provide clear, actionable solutions."},
        {"role": "user", "content": content}
    ]

@mcp.prompt("data_report", tags=["reporting", "data"])
def data_report_prompt(report_type: str, date_range: str, metrics: list = None) -> list:
    """Generate prompts for data reporting and analysis"""
    if metrics is None:
        metrics = ["usage", "performance", "errors"]
    
    metrics_str = ", ".join(metrics)
    
    content = f"""Generate a {report_type} report for the period: {date_range}

**Metrics to include:** {metrics_str}

Please structure the report with:
1. **Executive Summary** - Key findings and insights
2. **Detailed Analysis** - Breakdown by metric
3. **Trends and Patterns** - What the data reveals
4. **Recommendations** - Actionable next steps
5. **Appendix** - Raw data and methodology

Use the MongoDB stats resource and calculation tools to gather and process the data."""

    return [
        {"role": "system", "content": "You are a data analyst creating comprehensive reports. Focus on insights and actionable recommendations."},
        {"role": "user", "content": content}
    ]

# =============================================================================
# CUSTOM ROUTES
# =============================================================================

@mcp.custom_route("/", methods=["GET"])
async def root_health_check(request: Request) -> PlainTextResponse:
    return PlainTextResponse("MCP Server is running")

@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> PlainTextResponse:
    return PlainTextResponse("OK")

@mcp.custom_route("/logs-status", methods=["GET"])
async def logs_status(request: Request) -> PlainTextResponse:
    """Check MongoDB logging status"""
    if logs_collection is not None:
        try:
            # Test connection by getting collection stats
            count = logs_collection.count_documents({})
            return PlainTextResponse(f"MongoDB logging active. Total logs: {count}")
        except Exception as e:
            return PlainTextResponse(f"MongoDB connection error: {e}")
    else:
        return PlainTextResponse("MongoDB logging disabled - connection failed")

# Make the server runnable if called directly
if __name__ == "__main__":
    print("Starting FastMCP Server...")
    mcp.run(
        transport="http", host="0.0.0.0", port=8006, path="/mcp"
    )

import httpx
import json
import asyncio
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from fastmcp import FastMCP
from fastmcp.client import Client
from typing import Optional, Dict, Any, List
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Tool Server with Authentication - Proxy to MCP Tools")

# --- MCP Server Configuration ---
# Connect to the simple MCP server running on port 8006 (authentication handled here)
MCP_SERVER_URL = "http://127.0.0.1:8006/mcp"
# MCP_SERVER_URL = "https://3a54b4effda4.ngrok-free.app/mcp"

# Valid API keys for MCP tool access
VALID_API_KEYS = {
    "my_secret_api_key": {"name": "Client 1", "permissions": ["all"]},
    "another_valid_key": {"name": "Client 2", "permissions": ["all"]},
    "admin_key": {"name": "Admin", "permissions": ["all"]},
    "readonly_key": {"name": "ReadOnly", "permissions": ["read"]}
}

# --- Azure LLM Configuration ---
AZURE_OPENAI_ENDPOINT = "https://naturallanguagepbp.openai.azure.com/openai/deployments/naturalgpt-4o-mini/chat/completions?api-version=2025-01-01-preview"
AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")


def validate_api_key(api_key: str) -> bool:
    """Validate API key for MCP tool access"""
    return api_key in VALID_API_KEYS

def get_client_info(api_key: str) -> dict:
    """Get client information from API key"""
    return VALID_API_KEYS.get(api_key, {"name": "Unknown", "permissions": []})


class GreetRequest(BaseModel):
    name: str

class LLMQuery(BaseModel):
    query: str

class ResourceRequest(BaseModel):
    uri: str

class PromptRequest(BaseModel):
    name: str
    arguments: Optional[Dict[str, Any]] = None


async def call_mcp_with_retry(mcp_api_key: str, operation_func, max_retries: int = 3):
    """Helper function to call MCP operations with authentication and retry logic"""
    # Validate API key for MCP tool access
    if not validate_api_key(mcp_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key for MCP tool access")
    
    client_info = get_client_info(mcp_api_key)
    logger.info(f"Authenticated MCP tool access for: {client_info['name']}")
    
    for attempt in range(max_retries):
        try:
            # Connect to MCP server (no auth needed at MCP level)
            async with Client(MCP_SERVER_URL) as client:
                return await operation_func(client)
        except Exception as exc:
            logger.warning(f"MCP connection attempt {attempt + 1} failed: {exc}")
            if attempt == max_retries - 1:
                # Last attempt, raise the error
                raise exc
            # Wait before retrying
            await asyncio.sleep(1)


async def call_mcp_greet(name: str, mcp_api_key: str):
    """Helper function to call the greet tool on the authenticated MCP server."""
    async def greet_operation(client):
        result = await client.call_tool("greet", {"name": name})
        return {"success": True, "result": result.data}
    
    try:
        return await call_mcp_with_retry(mcp_api_key, greet_operation)
    except Exception as exc:
        return {"success": False, "error": f"MCP tool call failed: {exc}"}


@app.post("/call-greet")
async def call_greet_tool(request: GreetRequest, x_mcp_api_key: Optional[str] = Header(None)):
    """
    Call the 'greet' MCP tool with authentication.
    Requires x-mcp-api-key header for MCP tool access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP tool access")
    
    return await call_mcp_greet(request.name, x_mcp_api_key)


@app.get("/list-tools")
async def list_available_tools(x_mcp_api_key: Optional[str] = Header(None)):
    """
    List all available MCP tools with authentication.
    Requires x-mcp-api-key header for MCP tool access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP tool access")
    
    async def list_tools_operation(client):
        tools = await client.list_tools()
        tool_list = []
        for tool in tools:
            tool_info = {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema.get("properties", {}) if tool.inputSchema else {}
            }
            tool_list.append(tool_info)
        
        return {
            "success": True, 
            "tools": tool_list,
            "count": len(tool_list)
        }
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, list_tools_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to list MCP tools: {exc}"}


# =============================================================================
# RESOURCES ENDPOINTS
# =============================================================================

@app.get("/list-resources")
async def list_available_resources(x_mcp_api_key: Optional[str] = Header(None)):
    """
    List all available MCP resources with authentication.
    Requires x-mcp-api-key header for MCP resource access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP resource access")
    
    async def list_resources_operation(client):
        resources = await client.list_resources()
        resource_list = []
        for resource in resources:
            resource_info = {
                "uri": resource.uri,
                "name": resource.name,
                "description": resource.description,
                "mimeType": resource.mimeType,
                "tags": []
            }
            # Access tags from metadata if available
            if hasattr(resource, '_meta') and resource._meta:
                fastmcp_meta = resource._meta.get('_fastmcp', {})
                resource_info["tags"] = fastmcp_meta.get('tags', [])
            
            resource_list.append(resource_info)
        
        return {
            "success": True,
            "resources": resource_list,
            "count": len(resource_list)
        }
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, list_resources_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to list MCP resources: {exc}"}


@app.get("/list-resource-templates")
async def list_resource_templates(x_mcp_api_key: Optional[str] = Header(None)):
    """
    List all available MCP resource templates with authentication.
    Requires x-mcp-api-key header for MCP resource access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP resource access")
    
    async def list_templates_operation(client):
        templates = await client.list_resource_templates()
        template_list = []
        for template in templates:
            template_info = {
                "uriTemplate": template.uriTemplate,
                "name": template.name,
                "description": template.description,
                "tags": []
            }
            # Access tags from metadata if available
            if hasattr(template, '_meta') and template._meta:
                fastmcp_meta = template._meta.get('_fastmcp', {})
                template_info["tags"] = fastmcp_meta.get('tags', [])
            
            template_list.append(template_info)
        
        return {
            "success": True,
            "templates": template_list,
            "count": len(template_list)
        }
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, list_templates_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to list MCP resource templates: {exc}"}


@app.post("/read-resource")
async def read_resource(request: ResourceRequest, x_mcp_api_key: Optional[str] = Header(None)):
    """
    Read content from an MCP resource with authentication.
    Supports both static resources and dynamic resource templates.
    Requires x-mcp-api-key header for MCP resource access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP resource access")
    
    async def read_resource_operation(client):
        content = await client.read_resource(request.uri)
        
        # Process the content based on type
        processed_content = []
        for item in content:
            if hasattr(item, 'text'):
                processed_content.append({
                    "type": "text",
                    "content": item.text,
                    "mimeType": item.mimeType
                })
            elif hasattr(item, 'blob'):
                processed_content.append({
                    "type": "binary",
                    "size": len(item.blob),
                    "mimeType": item.mimeType,
                    "note": "Binary content available but not displayed in JSON response"
                })
        
        return {
            "success": True,
            "uri": request.uri,
            "content": processed_content,
            "count": len(processed_content)
        }
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, read_resource_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to read MCP resource: {exc}"}


# =============================================================================
# PROMPTS ENDPOINTS
# =============================================================================

@app.get("/list-prompts")
async def list_available_prompts(x_mcp_api_key: Optional[str] = Header(None)):
    """
    List all available MCP prompts with authentication.
    Requires x-mcp-api-key header for MCP prompt access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP prompt access")
    
    async def list_prompts_operation(client):
        prompts = await client.list_prompts()
        prompt_list = []
        for prompt in prompts:
            prompt_info = {
                "name": prompt.name,
                "description": prompt.description,
                "arguments": [],
                "tags": []
            }
            
            # Extract argument information
            if prompt.arguments:
                for arg in prompt.arguments:
                    arg_info = {
                        "name": arg.name,
                        "description": arg.description,
                        "required": arg.required
                    }
                    prompt_info["arguments"].append(arg_info)
            
            # Access tags from metadata if available
            if hasattr(prompt, '_meta') and prompt._meta:
                fastmcp_meta = prompt._meta.get('_fastmcp', {})
                prompt_info["tags"] = fastmcp_meta.get('tags', [])
            
            prompt_list.append(prompt_info)
        
        return {
            "success": True,
            "prompts": prompt_list,
            "count": len(prompt_list)
        }
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, list_prompts_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to list MCP prompts: {exc}"}


@app.post("/get-prompt")
async def get_prompt(request: PromptRequest, x_mcp_api_key: Optional[str] = Header(None)):
    """
    Get rendered prompt messages with authentication.
    Supports prompts with arguments for customization.
    Requires x-mcp-api-key header for MCP prompt access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP prompt access")
    
    async def get_prompt_operation(client):
        # Get the prompt with arguments
        result = await client.get_prompt(request.name, request.arguments or {})
        
        # Process the messages
        messages = []
        for message in result.messages:
            message_info = {
                "role": message.role,
                "content": message.content.text if hasattr(message.content, 'text') else str(message.content)
            }
            messages.append(message_info)
        
        return {
            "success": True,
            "prompt_name": request.name,
            "arguments": request.arguments or {},
            "messages": messages,
            "message_count": len(messages)
        }
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, get_prompt_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to get MCP prompt: {exc}"}


# =============================================================================
# EXISTING LLM ENDPOINT
# =============================================================================

@app.post("/llm")
async def llm_greet_endpoint(request: LLMQuery, x_mcp_api_key: Optional[str] = Header(None)):
    """
    Use an LLM to intelligently call MCP tools with authentication.
    The LLM will automatically select and call the appropriate MCP tool.
    Requires x-mcp-api-key header for MCP tool access.
    """
    if not x_mcp_api_key:
        raise HTTPException(status_code=400, detail="x-mcp-api-key header is required for MCP tool access")
    
    async def llm_operation(client):
        # Fetch available tools
        tools = await client.list_tools()
        
        # Convert MCP tools to OpenAI function format
        llm_tools = []
        for tool in tools:
            llm_tool = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "object",
                        "properties": tool.inputSchema.get("properties", {}) if tool.inputSchema else {},
                        "required": tool.inputSchema.get("required", []) if tool.inputSchema else [],
                    },
                },
            }
            llm_tools.append(llm_tool)
        
        # If no tools available, return error
        if not llm_tools:
            return {"success": False, "error": "No tools available on MCP server"}
        
        llm_payload = {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant that can call tools. You have access to all available tools from the authenticated MCP server."},
                {"role": "user", "content": request.query},
            ],
            "tools": llm_tools,
            "tool_choice": "auto",
        }
        llm_headers = {"Content-Type": "application/json", "api-key": AZURE_OPENAI_KEY}

        async with httpx.AsyncClient() as llm_client:
            try:
                llm_response = await llm_client.post(
                    AZURE_OPENAI_ENDPOINT, json=llm_payload, headers=llm_headers, timeout=30.0
                )
                llm_response.raise_for_status()
                llm_data = llm_response.json()
                
                response_message = llm_data["choices"][0]["message"]
                if response_message.get("tool_calls"):
                    tool_call = response_message["tool_calls"][0]
                    tool_name = tool_call["function"]["name"]
                    args = json.loads(tool_call["function"]["arguments"])
                    
                    # Call the requested tool dynamically on the authenticated MCP server
                    result = await client.call_tool(tool_name, args)
                    return {"success": True, "result": result.data, "tool_used": tool_name}
                
                return {"success": True, "result": response_message.get("content")}
            except httpx.RequestError as exc:
                return {"success": False, "error": f"Request to LLM failed: {exc}"}
            except Exception as e:
                return {"success": False, "error": f"An unexpected LLM error occurred: {e}"}
    
    try:
        return await call_mcp_with_retry(x_mcp_api_key, llm_operation)
    except Exception as exc:
        return {"success": False, "error": f"Failed to connect to MCP server: {exc}"}


@app.get("/health")
async def health_check():
    """Health check endpoint for the MCP Tool Server"""
    try:
        # Test connection to MCP server
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8006/health", timeout=5.0)
            mcp_status = "healthy" if response.status_code == 200 else "unhealthy"
    except:
        mcp_status = "unreachable"
    
    return {
        "status": "healthy",
        "mcp_server": mcp_status,
        "message": "MCP Tool Server with Authentication is running",
        "authentication": "enabled",
        "valid_keys_count": len(VALID_API_KEYS)
    }

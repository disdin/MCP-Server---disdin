#!/usr/bin/env python3
"""
Script to restart both MCP server and FastAPI client properly
"""
import subprocess
import time
import sys
import os

def install_requirements():
    """Install requirements for the servers"""
    print("📦 Installing requirements...")
    try:
        result = subprocess.run([
            "pip", "install", "-r", "requirements.txt"
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("   ✅ Requirements installed successfully")
            return True
        else:
            print(f"   ❌ Failed to install requirements: {result.stderr}")
            return False
    except Exception as e:
        print(f"   ❌ Error installing requirements: {e}")
        return False

def kill_processes():
    """Kill existing server processes"""
    print("🛑 Stopping existing servers...")
    
    # Kill FastAPI client
    try:
        subprocess.run(["pkill", "-f", "uvicorn.*fastapi_client"], check=False)
        print("   ✅ FastAPI client stopped")
    except:
        pass
    
    # Kill MCP servers
    try:
        subprocess.run(["pkill", "-f", "mcp_server_with_auth"], check=False)
        subprocess.run(["pkill", "-f", "python.*mcp"], check=False)
        print("   ✅ MCP servers stopped")
    except:
        pass
    
    time.sleep(2)

def start_mcp_server():
    """Start the MCP server"""
    print("🚀 Starting MCP Server with MongoDB Logging...")
    
    # Use the MCP server with MongoDB logging
    proc = subprocess.Popen([
        "python3", "mcp2.py"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    time.sleep(3)  # Wait for server to start
    
    # Check if server is running
    try:
        result = subprocess.run([
            "curl", "-s", "http://localhost:8006/health"
        ], capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            print("   ✅ MCP Server started successfully on port 8006")
            
            # Check MongoDB logging status
            try:
                logs_result = subprocess.run([
                    "curl", "-s", "http://localhost:8006/logs-status"
                ], capture_output=True, text=True, timeout=5)
                
                if logs_result.returncode == 0:
                    print(f"   📊 MongoDB Logging Status: {logs_result.stdout}")
                else:
                    print("   ⚠️  Could not check MongoDB logging status")
            except:
                print("   ⚠️  Could not check MongoDB logging status")
            
            return True
        else:
            print("   ❌ MCP Server failed to start")
            return False
    except:
        print("   ❌ MCP Server health check failed")
        return False

def start_fastapi_client():
    """Start the FastAPI client"""
    print("🌐 Starting FastAPI Client...")
    
    proc = subprocess.Popen([
        "uvicorn", "fastapi_client:app", 
        "--host", "0.0.0.0", 
        "--port", "8001",
        "--reload"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    time.sleep(3)  # Wait for server to start
    
    # Check if server is running
    try:
        result = subprocess.run([
            "curl", "-s", "http://localhost:8001/health"
        ], capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            print("   ✅ FastAPI Client started successfully on port 8001")
            return True
        else:
            print("   ❌ FastAPI Client failed to start")
            return False
    except:
        print("   ❌ FastAPI Client health check failed")
        return False

def main():
    print("🔄 Server Restart Script with MongoDB Logging")
    print("=" * 60)
    
    # Install requirements first
    if not install_requirements():
        print("❌ Failed to install requirements. Exiting.")
        sys.exit(1)
    
    # Kill existing processes
    kill_processes()
    
    # Start MCP server
    if not start_mcp_server():
        print("❌ Failed to start MCP server. Exiting.")
        sys.exit(1)
    
    # Start FastAPI client
    if not start_fastapi_client():
        print("❌ Failed to start FastAPI client. Exiting.")
        sys.exit(1)
    
    print("\n✅ Both servers started successfully!")
    print("📡 MCP Tool Server with Authentication: http://localhost:8001")
    print("🔧 MCP Server (backend) with MongoDB Logging: http://localhost:8006")
    print("🏥 Health checks available at /health endpoints")
    print("📊 MongoDB logs status: http://localhost:8006/logs-status")
    
    print("\n🔑 Authentication Architecture:")
    print("   • FastAPI server (port 8001) handles API key authentication")
    print("   • MCP server (port 8006) provides the tools with MongoDB logging")
    print("   • Clients authenticate with FastAPI, which proxies to MCP server")
    print("   • All tool calls are logged to MongoDB collection: MCPLogs")
    
    print("\n🧪 Test with:")
    print("curl --location 'http://127.0.0.1:8001/llm' \\")
    print("--header 'Content-Type: application/json' \\")
    print("--header 'x-mcp-api-key: my_secret_api_key' \\")
    print("--data '{\"query\": \"what is 2 + 2\"}'")
    
    print("\n📊 Check MongoDB logs:")
    print("curl http://localhost:8006/logs-status")
    
    print("\n🔑 Valid API keys:")
    print("- my_secret_api_key")
    print("- another_valid_key") 
    print("- admin_key")
    
    print("\n🗄️ MongoDB Collection Info:")
    print("- Database: PBPartnerAPI")
    print("- Collection: MCPLogs")
    print("- Connection: MongoDB cluster with 3 hosts")

if __name__ == "__main__":
    main() 
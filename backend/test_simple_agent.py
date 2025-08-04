#!/usr/bin/env python3
"""
Test script for the simple ADK-style agent
"""
import asyncio
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.simple_nl2sql_agent import simple_nl2sql_agent, nl2sql_tool, execute_sql_tool

async def test_simple_agent():
    """Test the simple agent directly"""
    
    print("Testing simple NL2SQL agent...")
    
    # Create a mock tool context
    class MockToolContext:
        def __init__(self):
            self.state = {}
    
    tool_context = MockToolContext()
    
    # Test the tools directly
    print("\n1. Testing nl2sql_tool...")
    sql = nl2sql_tool("Total number of orders in 2024?", tool_context)
    print(f"Generated SQL: {sql}")
    
    print("\n2. Testing execute_sql_tool...")
    # Use a simple SELECT query if the generated SQL has errors
    if sql.startswith("Error"):
        sql = "SELECT COUNT(*) as total_orders FROM `bigquery-public-data.thelook_ecommerce.orders`"
        print(f"Using fallback SQL: {sql}")
    
    result = execute_sql_tool(sql, tool_context)
    print(f"Query result: {result}")
    
    print("\n3. Testing agent invocation...")
    try:
        from google.adk.tools.agent_tool import AgentTool
        
        agent_tool = AgentTool(agent=simple_nl2sql_agent)
        
        # This might not work without proper context setup
        response = await agent_tool.run_async(
            args={"request": "Total number of orders in 2024?"},
            tool_context=tool_context
        )
        
        print(f"Agent response: {response}")
        
    except Exception as e:
        print(f"Agent invocation failed: {e}")
        print("This is expected - we need proper ADK context setup")

if __name__ == "__main__":
    asyncio.run(test_simple_agent())
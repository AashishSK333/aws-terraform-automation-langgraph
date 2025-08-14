#!/usr/bin/env python3
"""
Test script to verify LangSmith tracing is working with the A2A Framework.
This script tests the tracing functionality without running the full workflow.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add src directory to Python path
sys.path.append(str(Path(__file__).parent / "src"))

from langsmith import traceable
from src.config.settings import settings
from src.graph.state import WorkflowState, WorkflowStatus


@traceable(name="LangSmith Test - Simple Function")
def simple_traced_function(message: str) -> str:
    """Test function with LangSmith tracing."""
    print(f"📡 Executing traced function with message: {message}")
    return f"Processed: {message}"


@traceable(name="LangSmith Test - Async Function")
async def async_traced_function(data: dict) -> dict:
    """Test async function with LangSmith tracing."""
    print(f"📡 Executing async traced function with data: {data}")
    
    # Simulate some processing
    await asyncio.sleep(0.1)
    
    result = {
        "status": "success",
        "input_data": data,
        "processed_at": "2025-08-14",
        "trace_active": True
    }
    
    return result


@traceable(name="LangSmith Test - Workflow Simulation")
async def simulate_workflow_step(state: dict) -> dict:
    """Simulate a workflow step with tracing."""
    print(f"📡 Simulating workflow step with state keys: {list(state.keys())}")
    
    # Simulate step processing
    state["step_completed"] = True
    state["step_timestamp"] = "2025-08-14T20:45:00Z"
    
    # Call nested traced function
    simple_result = simple_traced_function("Nested call from workflow")
    state["nested_result"] = simple_result
    
    return state


async def main():
    """Main test function."""
    print("🧪 Testing LangSmith Tracing Integration")
    print("=" * 50)
    
    # Check configuration
    print(f"✅ LangSmith Tracing: {settings.langsmith_tracing}")
    print(f"✅ LangSmith Project: {settings.langsmith_project}")
    print(f"✅ API Key Configured: {bool(settings.langsmith_api_key)}")
    print()
    
    # Test 1: Simple function tracing
    print("🔍 Test 1: Simple Function Tracing")
    result1 = simple_traced_function("Hello LangSmith!")
    print(f"Result: {result1}")
    print()
    
    # Test 2: Async function tracing
    print("🔍 Test 2: Async Function Tracing")
    test_data = {"test": True, "framework": "A2A", "version": "1.0"}
    result2 = await async_traced_function(test_data)
    print(f"Result: {result2}")
    print()
    
    # Test 3: Workflow simulation with nested calls
    print("🔍 Test 3: Workflow Simulation with Nested Calls")
    initial_state = {
        "test_mode": True,
        "image_path": "/test/path/image.png",
        "status": "testing"
    }
    
    final_state = await simulate_workflow_step(initial_state)
    print(f"Final state keys: {list(final_state.keys())}")
    print(f"Step completed: {final_state.get('step_completed')}")
    print()
    
    print("🎉 All LangSmith tracing tests completed successfully!")
    print()
    print("📊 Check your LangSmith dashboard to view the traces:")
    print(f"   Project: {settings.langsmith_project}")
    print("   The traces should show the function calls, timing, and nested execution.")


if __name__ == "__main__":
    asyncio.run(main())

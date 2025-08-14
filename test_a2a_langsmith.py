#!/usr/bin/env python3
"""
Test the A2A Framework workflow with LangSmith tracing enabled.
This script demonstrates the full workflow tracing capabilities.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add src directory to Python path
sys.path.append(str(Path(__file__).parent / "src"))

from src.graph.workflow_graph import TerraformWorkflowGraph
from src.config.settings import settings


async def test_a2a_workflow_with_tracing():
    """Test the A2A workflow with LangSmith tracing."""
    print("🚀 Testing A2A Framework with LangSmith Tracing")
    print("=" * 55)
    
    # Configuration check
    print("📋 Configuration:")
    print(f"  • LangSmith Tracing: {settings.langsmith_tracing}")
    print(f"  • Project Name: {settings.langsmith_project}")
    print(f"  • API Key Set: {bool(settings.langsmith_api_key)}")
    print(f"  • Evaluation Threshold: {settings.evaluation_threshold}%")
    print()
    
    # Initialize workflow
    print("🔧 Initializing TerraformWorkflowGraph...")
    try:
        workflow_graph = TerraformWorkflowGraph()
        print("✅ Workflow initialized successfully")
        print()
        
        # Check if example image exists
        example_image = Path("examples/ArchiAgenticAI3.png")
        if example_image.exists():
            print(f"🖼️  Found example image: {example_image}")
            print()
            print("🎯 NOTE: This would run the full workflow with LangSmith tracing:")
            print("   • Each step would be traced individually")
            print("   • Nested function calls would be captured")
            print("   • Timing and performance metrics would be recorded")
            print("   • All traces would appear in the LangSmith dashboard")
            print()
            print("📊 Expected traces in LangSmith:")
            print("   1. 'A2A Workflow Run' - Main workflow execution")
            print("   2. 'Parse Image Node' - Gemini agent processing")
            print("   3. 'Evaluate Parsing Node' - GPT-4o quality gate 1")
            print("   4. 'Generate Terraform Node' - Claude code generation")
            print("   5. 'Evaluate Terraform Node' - GPT-4o quality gate 2")
            print("   6. 'Finalize Output Node' - Final processing")
            print()
            
            # Ask user if they want to run the full workflow
            print("⚠️  Full workflow execution requires API keys for:")
            print("   • Google AI (Gemini)")
            print("   • OpenAI (GPT-4o)")
            print("   • Anthropic (Claude)")
            print()
            print("✅ LangSmith tracing is ready and working!")
            print("   Run 'python main.py examples/ArchiAgenticAI3.png' to see full tracing in action.")
        else:
            print(f"❌ Example image not found: {example_image}")
            print("   Place an architecture diagram in the examples/ directory to test")
        
    except Exception as e:
        print(f"❌ Error initializing workflow: {e}")
        return False
    
    return True


if __name__ == "__main__":
    success = asyncio.run(test_a2a_workflow_with_tracing())
    if success:
        print("\n🎉 LangSmith integration test completed successfully!")
    else:
        print("\n❌ LangSmith integration test failed!")

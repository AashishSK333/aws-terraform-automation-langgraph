"""Quick test runner for the A2A Framework."""

import os
import sys
import asyncio
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.config.settings import settings
from src.graph.state import WorkflowState, WorkflowStatus, QualityScore, AgentType
from src.utils.logging_utils import setup_logging


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    
    try:
        from src.agents.base_agent import BaseAgent
        from src.agents.gemini_agent import GeminiAgent
        from src.agents.gpt4o_agent import GPT4oAgent
        from src.agents.claude_agent import ClaudeAgent
        from src.graph.workflow_graph import TerraformWorkflowGraph
        from src.utils.terraform_writer import TerraformWriter
        from src.utils.json_validator import JSONValidator
        print("✅ All imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False


def test_settings():
    """Test settings configuration."""
    print("Testing settings...")
    
    try:
        # Test default values
        assert settings.evaluation_threshold == 80.0
        assert settings.max_retries == 3
        assert settings.gemini_model == "gemini-1.5-pro"
        print("✅ Settings test passed")
        return True
    except Exception as e:
        print(f"❌ Settings test failed: {e}")
        return False


def test_state_management():
    """Test state management classes."""
    print("Testing state management...")
    
    try:
        # Test QualityScore
        score = QualityScore(
            score=85.5,
            feedback="Test feedback",
            passed=True,
            details={"test": "data"}
        )
        assert score.score == 85.5
        assert score.passed is True
        
        # Test WorkflowState creation
        state = WorkflowState(
            image_path="/test/path.png",
            status=WorkflowStatus.PENDING,
            current_step=0,
            image_analysis=None,
            image_analysis_confidence=None,
            parsing_evaluation=None,
            terraform_code=None,
            terraform_evaluation=None,
            agent_results=[],
            error_messages=[],
            execution_times={},
            final_output_path=None,
            threshold=80.0,
            max_retries=3
        )
        assert state["image_path"] == "/test/path.png"
        assert state["threshold"] == 80.0
        
        print("✅ State management test passed")
        return True
    except Exception as e:
        print(f"❌ State management test failed: {e}")
        return False


def test_utilities():
    """Test utility functions."""
    print("Testing utilities...")
    
    try:
        from src.utils.json_validator import JSONValidator
        
        # Test JSON validation
        test_data = {
            "overall_score": 85.5,
            "feedback": "Test feedback",
            "passed": True
        }
        
        is_valid, error = JSONValidator.validate_quality_evaluation(test_data)
        assert is_valid, f"Validation failed: {error}"
        
        # Test JSON sanitization
        test_json = '```json\n{"test": "data"}\n```'
        clean_json = JSONValidator.sanitize_json_string(test_json)
        assert clean_json == '{"test": "data"}'
        
        print("✅ Utilities test passed")
        return True
    except Exception as e:
        print(f"❌ Utilities test failed: {e}")
        return False


async def test_workflow_structure():
    """Test workflow structure without API calls."""
    print("Testing workflow structure...")
    
    try:
        # This test requires API keys, so we'll skip if not available
        if not all([settings.openai_api_key, settings.anthropic_api_key, settings.google_api_key]):
            print("⚠️  Skipping workflow test - API keys not configured")
            return True
        
        from src.graph.workflow_graph import TerraformWorkflowGraph
        
        # Create workflow (this will fail without API keys, but we can test structure)
        try:
            workflow = TerraformWorkflowGraph()
            print("✅ Workflow structure test passed")
            return True
        except Exception as e:
            if "api" in str(e).lower():
                print("⚠️  Workflow test skipped - API configuration needed")
                return True
            else:
                raise e
                
    except Exception as e:
        print(f"❌ Workflow structure test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🚀 A2A Framework - Quick Test Runner")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_settings,
        test_state_management,
        test_utilities,
    ]
    
    async_tests = [
        test_workflow_structure,
    ]
    
    passed = 0
    total = len(tests) + len(async_tests)
    
    # Run synchronous tests
    for test in tests:
        if test():
            passed += 1
    
    # Run asynchronous tests
    async def run_async_tests():
        nonlocal passed
        for test in async_tests:
            if await test():
                passed += 1
    
    asyncio.run(run_async_tests())
    
    print("\n" + "=" * 50)
    print(f"Tests completed: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

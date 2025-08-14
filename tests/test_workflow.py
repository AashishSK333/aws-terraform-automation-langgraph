"""Tests for the LangGraph workflow."""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from src.graph.workflow_graph import TerraformWorkflowGraph
from src.graph.state import WorkflowState, WorkflowStatus, QualityScore
from src.config.settings import settings


class TestTerraformWorkflowGraph:
    """Test cases for the Terraform workflow graph."""
    
    @pytest.fixture
    def workflow_graph(self):
        """Create a workflow graph for testing."""
        with patch.multiple(
            'src.config.settings.settings',
            google_api_key="test_google_key",
            openai_api_key="test_openai_key",
            anthropic_api_key="test_anthropic_key"
        ):
            return TerraformWorkflowGraph()
    
    def test_workflow_initialization(self, workflow_graph):
        """Test workflow graph initialization."""
        assert workflow_graph.gemini_agent is not None
        assert workflow_graph.gpt4o_agent is not None
        assert workflow_graph.claude_agent is not None
        assert workflow_graph.terraform_writer is not None
        assert workflow_graph.workflow is not None
    
    def test_quality_gate_logic(self, workflow_graph):
        """Test quality gate decision logic."""
        # Test parsing quality gate - pass
        state_pass = {
            "parsing_evaluation": QualityScore(
                score=85.0,
                feedback="Good analysis",
                passed=True,
                details={}
            ),
            "threshold": 80.0
        }
        
        result = workflow_graph.should_continue_after_parsing(state_pass)
        assert result == "continue"
        
        # Test parsing quality gate - fail
        state_fail = {
            "parsing_evaluation": QualityScore(
                score=75.0,
                feedback="Below threshold",
                passed=False,
                details={}
            ),
            "threshold": 80.0
        }
        
        result = workflow_graph.should_continue_after_parsing(state_fail)
        assert result == "fail"
        
        # Test missing evaluation
        state_missing = {"threshold": 80.0}
        result = workflow_graph.should_continue_after_parsing(state_missing)
        assert result == "fail"
    
    def test_terraform_quality_gate_logic(self, workflow_graph):
        """Test Terraform quality gate decision logic."""
        # Test Terraform quality gate - pass
        state_pass = {
            "terraform_evaluation": QualityScore(
                score=90.0,
                feedback="Excellent Terraform code",
                passed=True,
                details={}
            ),
            "threshold": 80.0
        }
        
        result = workflow_graph.should_continue_after_terraform(state_pass)
        assert result == "continue"
        
        # Test Terraform quality gate - fail
        state_fail = {
            "terraform_evaluation": QualityScore(
                score=70.0,
                feedback="Code needs improvement",
                passed=False,
                details={}
            ),
            "threshold": 80.0
        }
        
        result = workflow_graph.should_continue_after_terraform(state_fail)
        assert result == "fail"


@pytest.mark.asyncio
class TestWorkflowExecution:
    """Test workflow execution scenarios."""
    
    @pytest.fixture
    def mock_state(self):
        """Create a mock workflow state."""
        return {
            "image_path": "/test/image.png",
            "status": WorkflowStatus.PENDING,
            "current_step": 0,
            "image_analysis": None,
            "image_analysis_confidence": None,
            "parsing_evaluation": None,
            "terraform_code": None,
            "terraform_evaluation": None,
            "agent_results": [],
            "error_messages": [],
            "execution_times": {},
            "final_output_path": None,
            "threshold": 80.0,
            "max_retries": 3
        }
    
    async def test_successful_workflow_execution(self, mock_state):
        """Test a complete successful workflow execution."""
        # This would require mocking all the API calls
        # and testing the full workflow execution
        pass
    
    async def test_workflow_failure_at_parsing_gate(self, mock_state):
        """Test workflow failure at parsing quality gate."""
        # Mock scenario where parsing evaluation fails
        pass
    
    async def test_workflow_failure_at_terraform_gate(self, mock_state):
        """Test workflow failure at Terraform quality gate."""
        # Mock scenario where Terraform evaluation fails
        pass
    
    async def test_error_handling_in_nodes(self, mock_state):
        """Test error handling in individual workflow nodes."""
        # Test various error scenarios in each node
        pass


class TestWorkflowState:
    """Test workflow state management."""
    
    def test_state_initialization(self):
        """Test workflow state initialization."""
        state = WorkflowState(
            image_path="/test/image.png",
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
        
        assert state["image_path"] == "/test/image.png"
        assert state["status"] == WorkflowStatus.PENDING
        assert state["threshold"] == 80.0
    
    def test_state_updates(self):
        """Test workflow state updates during execution."""
        # Test state changes throughout workflow execution
        pass


@pytest.mark.integration
class TestWorkflowIntegration:
    """Integration tests for the complete workflow."""
    
    async def test_end_to_end_workflow(self):
        """Test end-to-end workflow execution with mock APIs."""
        # This would be a comprehensive integration test
        # with mocked API responses for all agents
        pass
    
    async def test_workflow_with_real_image(self):
        """Test workflow with a real architecture diagram."""
        # This would require actual API keys and a sample image
        # Mark as integration test to run separately
        pass

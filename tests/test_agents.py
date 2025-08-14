"""Tests for agent implementations."""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from src.agents.base_agent import BaseAgent
from src.agents.gemini_agent import GeminiAgent
from src.agents.gpt4o_agent import GPT4oAgent
from src.agents.claude_agent import ClaudeAgent
from src.graph.state import AgentType, QualityScore


class TestGeminiAgent:
    """Test cases for Gemini agent."""
    
    @pytest.fixture
    def gemini_agent(self):
        """Create a Gemini agent for testing."""
        return GeminiAgent(api_key="test_key", model_name="gemini-1.5-pro")
    
    def test_input_validation(self, gemini_agent):
        """Test input validation for Gemini agent."""
        # Test missing image_path
        with pytest.raises(ValueError, match="image_path is required"):
            gemini_agent._validate_input({})
        
        # Test valid input
        gemini_agent._validate_input({"image_path": "/path/to/image.png"})
    
    def test_confidence_calculation(self, gemini_agent):
        """Test confidence score calculation."""
        analysis = {
            "aws_services": {
                "compute": ["ec2", "lambda"],
                "storage": ["s3"],
                "networking": ["vpc", "alb"]
            },
            "data_flow": [
                {"source": "alb", "target": "ec2", "connection_type": "http"}
            ],
            "network_architecture": {
                "vpc_count": 1,
                "subnet_types": ["public", "private"]
            }
        }
        
        scores = gemini_agent._calculate_confidence_scores(analysis)
        
        assert "service_identification" in scores
        assert "data_flow_mapping" in scores
        assert "network_architecture" in scores
        assert "overall" in scores
        assert all(0 <= score <= 100 for score in scores.values())


class TestGPT4oAgent:
    """Test cases for GPT-4o agent."""
    
    @pytest.fixture
    def gpt4o_agent(self):
        """Create a GPT-4o agent for testing."""
        return GPT4oAgent(api_key="test_key", model_name="gpt-4o")
    
    def test_input_validation_parsing(self, gpt4o_agent):
        """Test input validation for parsing evaluation."""
        # Test missing fields for parsing evaluation
        with pytest.raises(ValueError):
            gpt4o_agent._validate_input({"evaluation_type": "parsing"})
        
        # Test valid input for parsing
        valid_input = {
            "evaluation_type": "parsing",
            "architecture_analysis": {},
            "image_path": "/path/to/image.png"
        }
        gpt4o_agent._validate_input(valid_input)
    
    def test_input_validation_terraform(self, gpt4o_agent):
        """Test input validation for Terraform evaluation."""
        # Test valid input for Terraform evaluation
        valid_input = {
            "evaluation_type": "terraform",
            "terraform_code": {},
            "architecture_analysis": {}
        }
        gpt4o_agent._validate_input(valid_input)
    
    def test_evaluation_response_parsing(self, gpt4o_agent):
        """Test parsing of evaluation responses."""
        # Test valid JSON response
        response = '''
        {
            "overall_score": 85.5,
            "criteria_scores": {
                "completeness": 90,
                "accuracy": 85
            },
            "feedback": "Good analysis",
            "passed": true,
            "recommendations": ["improvement1"]
        }
        '''
        
        quality_score = gpt4o_agent._parse_evaluation_response(response)
        
        assert isinstance(quality_score, QualityScore)
        assert quality_score.score == 85.5
        assert quality_score.passed is True
        assert quality_score.feedback == "Good analysis"
    
    def test_evaluation_response_parsing_failure(self, gpt4o_agent):
        """Test handling of invalid JSON responses."""
        invalid_response = "Not a valid JSON response"
        
        quality_score = gpt4o_agent._parse_evaluation_response(invalid_response)
        
        assert isinstance(quality_score, QualityScore)
        assert quality_score.score == 0
        assert quality_score.passed is False
        assert "Failed to parse" in quality_score.feedback


class TestClaudeAgent:
    """Test cases for Claude agent."""
    
    @pytest.fixture
    def claude_agent(self):
        """Create a Claude agent for testing."""
        return ClaudeAgent(api_key="test_key", model_name="claude-3-5-sonnet-20241022")
    
    def test_input_validation(self, claude_agent):
        """Test input validation for Claude agent."""
        # Test missing architecture_analysis
        with pytest.raises(ValueError, match="architecture_analysis is required"):
            claude_agent._validate_input({})
        
        # Test valid input
        claude_agent._validate_input({"architecture_analysis": {}})
    
    def test_terraform_response_cleaning(self, claude_agent):
        """Test cleaning of Terraform responses."""
        # Test response with markdown formatting
        response_with_markdown = '''```terraform
resource "aws_instance" "example" {
  ami = "ami-12345"
}
```'''
        
        cleaned = claude_agent._clean_terraform_response(response_with_markdown)
        expected = '''resource "aws_instance" "example" {
  ami = "ami-12345"
}'''
        
        assert cleaned == expected
        
        # Test response with HCL formatting
        response_with_hcl = '''```hcl
variable "region" {
  type = string
}
```'''
        
        cleaned = claude_agent._clean_terraform_response(response_with_hcl)
        expected = '''variable "region" {
  type = string
}'''
        
        assert cleaned == expected


@pytest.mark.asyncio
class TestAgentIntegration:
    """Integration tests for agent workflows."""
    
    async def test_agent_execution_flow(self):
        """Test the complete agent execution flow."""
        # This would be an integration test with mock API responses
        # Testing the full workflow execution
        pass
    
    async def test_error_handling(self):
        """Test error handling in agent execution."""
        # Test various error scenarios
        pass

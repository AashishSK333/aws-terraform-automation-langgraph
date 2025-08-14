#!/usr/bin/env python3
"""Test Claude agent response structure."""

import asyncio
import json
from src.agents.claude_agent import ClaudeAgent
from src.config.settings import settings

async def test_claude_structure():
    """Test what Claude agent returns."""
    
    # Sample architecture analysis (minimal)
    sample_analysis = {
        "aws_services": {
            "compute": ["EC2"],
            "storage": ["S3"],
            "networking": ["VPC", "ALB"]
        },
        "data_flow": [],
        "network_architecture": {"vpc_count": 1},
        "terraform_requirements": {"provider_version": "~> 5.0"}
    }
    
    try:
        claude_agent = ClaudeAgent(
            api_key=settings.anthropic_api_key,
            model_name=settings.claude_model
        )
        
        print("Testing Claude agent...")
        result = await claude_agent.execute({"architecture_analysis": sample_analysis})
        
        print(f"Success: {result.success}")
        print(f"Data keys: {list(result.data.keys()) if result.data else 'None'}")
        
        if result.data and "terraform_code" in result.data:
            terraform_files = result.data["terraform_code"]
            print(f"Terraform files: {list(terraform_files.keys())}")
            print("✅ terraform_code key found!")
        else:
            print("❌ terraform_code key NOT found!")
            print(f"Available keys: {list(result.data.keys()) if result.data else 'None'}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_claude_structure())

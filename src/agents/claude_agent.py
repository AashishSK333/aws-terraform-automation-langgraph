"""Claude agent for Terraform code generation."""

import json
from typing import Dict, Any
import anthropic
from src.agents.base_agent import BaseAgent
from src.graph.state import AgentType


class ClaudeAgent(BaseAgent):
    """Claude agent for generating production-ready Terraform code."""
    
    def __init__(self, api_key: str, model_name: str = "claude-3-5-sonnet-20241022"):
        super().__init__(AgentType.CLAUDE, api_key, model_name)
        self.client = anthropic.Anthropic(api_key=api_key)
    
    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """Validate input contains architecture analysis."""
        if "architecture_analysis" not in input_data:
            raise ValueError("architecture_analysis is required for Claude agent")
    
    async def _process(self, input_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Generate Terraform code from architecture analysis."""
        architecture_analysis = input_data["architecture_analysis"]
        
        # Generate different Terraform files
        terraform_files = {}
        
        # Generate main.tf
        terraform_files["main.tf"] = await self._generate_main_tf(architecture_analysis)
        
        # Generate variables.tf
        terraform_files["variables.tf"] = await self._generate_variables_tf(architecture_analysis)
        
        # Generate outputs.tf
        terraform_files["outputs.tf"] = await self._generate_outputs_tf(architecture_analysis)
        
        # Generate security.tf
        terraform_files["security.tf"] = await self._generate_security_tf(architecture_analysis)
        
        # Generate data.tf if needed
        terraform_files["data.tf"] = await self._generate_data_tf(architecture_analysis)
        
        return {
            "terraform_code": terraform_files,
            "generation_metadata": {
                "files_generated": list(terraform_files.keys()),
                "total_lines": sum(len(content.split('\n')) for content in terraform_files.values()),
                "architecture_source": "claude_generation"
            }
        }
    
    async def _generate_main_tf(self, analysis: Dict[str, Any]) -> str:
        """Generate main.tf with core infrastructure resources."""
        prompt = f"""
        Generate a production-ready main.tf file based on this AWS architecture analysis:
        
        {json.dumps(analysis, indent=2)}
        
        Requirements:
        1. Use AWS provider version ~> 5.0
        2. Include all identified AWS services as Terraform resources
        3. Follow AWS and Terraform best practices
        4. Use proper resource naming conventions
        5. Include appropriate tags for all resources
        6. Implement data flows and connections as shown in analysis
        7. Use variables for configurable values
        8. Include proper resource dependencies
        
        Generate only the Terraform HCL code, no explanations.
        """
        
        response = await self._get_claude_response(prompt)
        return self._clean_terraform_response(response)
    
    async def _generate_variables_tf(self, analysis: Dict[str, Any]) -> str:
        """Generate variables.tf with input variables and defaults."""
        prompt = f"""
        Generate a variables.tf file for this AWS architecture:
        
        {json.dumps(analysis, indent=2)}
        
        Include variables for:
        1. AWS region
        2. Environment (dev/staging/prod)
        3. Project name
        4. All configurable resource parameters
        5. Network CIDR blocks
        6. Instance types and sizes
        7. Any other customizable values
        
        Include descriptions and appropriate default values.
        Generate only Terraform HCL code.
        """
        
        response = await self._get_claude_response(prompt)
        return self._clean_terraform_response(response)
    
    async def _generate_outputs_tf(self, analysis: Dict[str, Any]) -> str:
        """Generate outputs.tf with resource outputs and references."""
        prompt = f"""
        Generate an outputs.tf file for this AWS architecture:
        
        {json.dumps(analysis, indent=2)}
        
        Include outputs for:
        1. Resource IDs and ARNs for major resources
        2. Network information (VPC ID, subnet IDs)
        3. Security group IDs
        4. Load balancer DNS names
        5. Database endpoints
        6. Any other important resource attributes
        
        Include proper descriptions for each output.
        Generate only Terraform HCL code.
        """
        
        response = await self._get_claude_response(prompt)
        return self._clean_terraform_response(response)
    
    async def _generate_security_tf(self, analysis: Dict[str, Any]) -> str:
        """Generate security.tf with security groups and IAM resources."""
        prompt = f"""
        Generate a security.tf file for this AWS architecture:
        
        {json.dumps(analysis, indent=2)}
        
        Include:
        1. Security groups for different tiers (web, app, database)
        2. IAM roles and policies for services
        3. Proper ingress/egress rules based on data flows
        4. Principle of least privilege
        5. Encryption configurations where applicable
        
        Follow AWS security best practices.
        Generate only Terraform HCL code.
        """
        
        response = await self._get_claude_response(prompt)
        return self._clean_terraform_response(response)
    
    async def _generate_data_tf(self, analysis: Dict[str, Any]) -> str:
        """Generate data.tf with data sources and lookups."""
        prompt = f"""
        Generate a data.tf file for this AWS architecture:
        
        {json.dumps(analysis, indent=2)}
        
        Include data sources for:
        1. AWS availability zones
        2. Latest AMI images
        3. AWS caller identity
        4. Default VPC if needed
        5. Any other required lookups
        
        Generate only Terraform HCL code.
        """
        
        response = await self._get_claude_response(prompt)
        return self._clean_terraform_response(response)
    
    async def _get_claude_response(self, prompt: str) -> str:
        """Get response from Claude model."""
        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=4000,
                temperature=0.1,
                system="You are an expert Terraform and AWS infrastructure specialist. Generate production-ready, secure, and well-structured Terraform code following best practices.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return message.content[0].text
            
        except Exception as e:
            self.logger.error(f"Error getting Claude response: {e}")
            raise
    
    def _clean_terraform_response(self, response: str) -> str:
        """Clean and format Terraform response."""
        # Remove any markdown formatting
        clean_response = response.strip()
        if clean_response.startswith("```terraform") or clean_response.startswith("```hcl"):
            lines = clean_response.split('\n')
            clean_response = '\n'.join(lines[1:-1])
        elif clean_response.startswith("```"):
            lines = clean_response.split('\n')
            clean_response = '\n'.join(lines[1:-1])
        
        return clean_response.strip()

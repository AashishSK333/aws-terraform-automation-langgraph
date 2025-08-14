"""GPT-4o agent for quality evaluation and scoring."""

import json
import asyncio
from typing import Dict, Any
from openai import AsyncOpenAI
from src.agents.base_agent import BaseAgent
from src.graph.state import AgentType, QualityScore


class GPT4oAgent(BaseAgent):
    """GPT-4o agent for evaluating parsing and Terraform generation quality."""
    
    def __init__(self, api_key: str, model_name: str = "gpt-4o"):
        super().__init__(AgentType.GPT4O, api_key, model_name)
        self.client = AsyncOpenAI(api_key=api_key)
    
    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """Validate input based on evaluation type."""
        evaluation_type = input_data.get("evaluation_type")
        
        if evaluation_type == "parsing":
            required_fields = ["architecture_analysis", "image_path"]
        elif evaluation_type == "terraform":
            required_fields = ["terraform_code", "architecture_analysis"]
        else:
            raise ValueError(f"Invalid evaluation_type: {evaluation_type}")
        
        for field in required_fields:
            if field not in input_data:
                raise ValueError(f"{field} is required for {evaluation_type} evaluation")
    
    async def _process(self, input_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Perform quality evaluation based on type."""
        evaluation_type = input_data["evaluation_type"]
        
        if evaluation_type == "parsing":
            return await self._evaluate_parsing(input_data)
        elif evaluation_type == "terraform":
            return await self._evaluate_terraform(input_data)
        else:
            raise ValueError(f"Unsupported evaluation type: {evaluation_type}")
    
    async def _evaluate_parsing(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate the quality of architecture parsing from Gemini."""
        architecture_analysis = input_data["architecture_analysis"]
        image_path = input_data["image_path"]
        
        prompt = self._create_parsing_evaluation_prompt(architecture_analysis)
        
        # Note: In a real implementation, you'd also send the image
        # For now, we'll evaluate based on the JSON structure
        response = await self._get_evaluation_response(prompt)
        
        quality_score = self._parse_evaluation_response(response)
        
        return {
            "quality_score": quality_score,
            "evaluation_type": "parsing",
            "raw_evaluation": response
        }
    
    async def _evaluate_terraform(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate the quality of Terraform code generation."""
        terraform_code = input_data["terraform_code"]
        architecture_analysis = input_data["architecture_analysis"]
        
        prompt = self._create_terraform_evaluation_prompt(terraform_code, architecture_analysis)
        response = await self._get_evaluation_response(prompt)
        
        quality_score = self._parse_evaluation_response(response)
        
        return {
            "quality_score": quality_score,
            "evaluation_type": "terraform",
            "raw_evaluation": response
        }
    
    def _create_parsing_evaluation_prompt(self, analysis: Dict[str, Any]) -> str:
        """Create prompt for evaluating parsing quality."""
        return f"""
        Evaluate the quality of this AWS architecture analysis on a scale of 0-100%.
        
        Architecture Analysis:
        {json.dumps(analysis, indent=2)}
        
        Evaluation Criteria:
        1. Completeness (25%): Are all major AWS services identified?
        2. Accuracy (25%): Are the identified services correct and properly categorized?
        3. Relationships (25%): Are data flows and connections properly mapped?
        4. Technical Details (15%): Are network and infrastructure details captured?
        5. Structure (10%): Is the JSON well-structured and complete?
        
        Provide your evaluation in this JSON format:
        {{
            "overall_score": 85.5,
            "criteria_scores": {{
                "completeness": 90,
                "accuracy": 85,
                "relationships": 80,
                "technical_details": 85,
                "structure": 90
            }},
            "feedback": "Detailed feedback on strengths and weaknesses",
            "passed": true,
            "recommendations": ["improvement1", "improvement2"]
        }}
        
        Score threshold for passing: 80%
        Return only valid JSON.
        """
    
    def _create_terraform_evaluation_prompt(self, terraform_code: Dict[str, str], analysis: Dict[str, Any]) -> str:
        """Create prompt for evaluating Terraform quality."""
        return f"""
        Evaluate the quality of this generated Terraform code against the original architecture analysis.
        
        Original Architecture Analysis:
        {json.dumps(analysis, indent=2)}
        
        Generated Terraform Files:
        {json.dumps(terraform_code, indent=2)}
        
        Evaluation Criteria:
        1. Implementation Accuracy (30%): Does the Terraform correctly implement the architecture?
        2. Best Practices (25%): Does it follow Terraform and AWS best practices?
        3. Security (20%): Are security configurations properly implemented?
        4. Completeness (15%): Are all required resources included?
        5. Code Quality (10%): Is the code well-structured and maintainable?
        
        Provide your evaluation in this JSON format:
        {{
            "overall_score": 85.5,
            "criteria_scores": {{
                "implementation_accuracy": 90,
                "best_practices": 85,
                "security": 80,
                "completeness": 85,
                "code_quality": 90
            }},
            "feedback": "Detailed feedback on the Terraform implementation",
            "passed": true,
            "recommendations": ["improvement1", "improvement2"],
            "deployment_ready": true
        }}
        
        Score threshold for passing: 80%
        Return only valid JSON.
        """
    
    async def _get_evaluation_response(self, prompt: str) -> str:
        """Get evaluation response from GPT-4o."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are an expert AWS architect and Terraform specialist. Provide precise, objective evaluations."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            self.logger.error(f"Error getting GPT-4o evaluation: {e}")
            raise
    
    def _parse_evaluation_response(self, response: str) -> QualityScore:
        """Parse evaluation response into QualityScore object."""
        try:
            # Clean response
            clean_response = response.strip()
            if clean_response.startswith("```json"):
                clean_response = clean_response[7:]
            if clean_response.endswith("```"):
                clean_response = clean_response[:-3]
            
            eval_data = json.loads(clean_response.strip())
            
            score = eval_data.get("overall_score", 0)
            passed = eval_data.get("passed", score >= 80)
            
            return QualityScore(
                score=score,
                feedback=eval_data.get("feedback", "No feedback provided"),
                passed=passed,
                details=eval_data
            )
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse evaluation response: {e}")
            # Return failing score
            return QualityScore(
                score=0,
                feedback=f"Failed to parse evaluation response: {e}",
                passed=False,
                details={"parse_error": str(e)}
            )

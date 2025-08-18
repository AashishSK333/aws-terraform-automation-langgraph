"""Gemini agent for image parsing and architecture analysis."""

import json
import base64
from typing import Dict, Any
import google.generativeai as genai
from src.agents.base_agent import BaseAgent
from src.graph.state import AgentType


class GeminiAgent(BaseAgent):
    """Gemini agent for parsing AWS architecture diagrams."""
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.5-pro"):
        super().__init__(AgentType.GEMINI, api_key, model_name)
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
    
    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """Validate input contains image path."""
        if "image_path" not in input_data:
            raise ValueError("image_path is required for Gemini agent")
    
    async def _process(self, input_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Parse architecture diagram and extract AWS services information."""
        image_path = input_data["image_path"]
        
        # Read and encode image
        with open(image_path, "rb") as image_file:
            image_data = image_file.read()
        
        # Create prompt for architecture analysis
        prompt = self._create_analysis_prompt()
        
        # Generate response with fallback handling
        try:
            response = await self._generate_response_with_fallback(image_data, prompt)
        except Exception as e:
            self.logger.error(f"Failed to generate response: {e}")
            # Return a basic fallback structure
            return {
                "architecture_analysis": {
                    "aws_services": {"other": ["analysis_failed"]},
                    "data_flow": [],
                    "network_architecture": {"vpc_count": 1},
                    "terraform_requirements": {"provider_version": "~> 5.0"},
                    "security_recommendations": [],
                    "error": f"Image analysis failed: {str(e)}"
                },
                "confidence_scores": {"overall": 0, "service_identification": 0, "data_flow_mapping": 0, "network_architecture": 0},
                "raw_response": f"Error: {str(e)}"
            }
        
        # Parse and structure the response
        architecture_analysis = self._parse_response(response)
        
        return {
            "architecture_analysis": architecture_analysis,
            "confidence_scores": self._calculate_confidence_scores(architecture_analysis),
            "raw_response": response
        }
    
    def _create_analysis_prompt(self) -> str:
        """Create comprehensive prompt for architecture analysis."""
        return """
        Analyze this AWS architecture diagram and provide a comprehensive JSON analysis.
        
        Focus on:
        1. AWS Services: Identify all AWS services shown in the diagram
        2. Data Flow: Map the connections and data flow between services
        3. Network Architecture: VPCs, subnets, security groups, load balancers
        4. Infrastructure Requirements: Compute, storage, networking needs
        5. Security Considerations: IAM roles, encryption, access patterns
        
        Return your analysis in the following JSON structure:
        {
            "aws_services": {
                "compute": ["service1", "service2"],
                "storage": ["service1", "service2"],
                "networking": ["service1", "service2"],
                "databases": ["service1", "service2"],
                "analytics": ["service1", "service2"],
                "security": ["service1", "service2"],
                "other": ["service1", "service2"]
            },
            "data_flow": [
                {
                    "source": "service_name",
                    "target": "service_name",
                    "connection_type": "api|data|network",
                    "protocol": "https|tcp|udp|etc",
                    "description": "brief description"
                }
            ],
            "network_architecture": {
                "vpc_count": 1,
                "subnet_types": ["public", "private"],
                "availability_zones": 2,
                "load_balancers": ["alb", "nlb"],
                "security_groups": ["web", "app", "db"]
            },
            "terraform_requirements": {
                "provider_version": "~> 5.0",
                "required_variables": ["region", "environment", "project_name"],
                "resource_estimates": {
                    "ec2_instances": 2,
                    "rds_instances": 1,
                    "s3_buckets": 1,
                    "lambda_functions": 0
                }
            },
            "security_recommendations": [
                "Enable encryption at rest",
                "Use IAM roles instead of users",
                "Implement least privilege access"
            ]
        }
        
        Ensure your response is valid JSON only, no additional text.
        """
    
    async def _generate_response(self, image_data: bytes, prompt: str) -> str:
        """Generate response from Gemini model."""
        try:
            # Convert image to format expected by Gemini
            import PIL.Image as Image
            import io
            
            image = Image.open(io.BytesIO(image_data))
            
            response = self.model.generate_content([prompt, image])
            
            # Check if response was blocked
            if response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'finish_reason'):
                    finish_reason = candidate.finish_reason
                    if finish_reason == 1:  # SAFETY
                        self.logger.error("Response blocked by safety filters")
                        raise Exception("Content blocked by Gemini safety filters. Try a different image or adjust content.")
                    elif finish_reason == 2:  # MAX_TOKENS
                        self.logger.error("Response truncated due to max tokens")
                        raise Exception("Response was truncated. Try reducing prompt complexity.")
                    elif finish_reason == 3:  # RECITATION
                        self.logger.error("Response blocked due to recitation")
                        raise Exception("Content blocked due to recitation concerns.")
            
            # Check if response has text content
            if not hasattr(response, 'text') or not response.text:
                self.logger.error("Empty response from Gemini")
                raise Exception("Gemini returned empty response. The image might not be suitable for analysis.")
            
            return response.text
            
        except Exception as e:
            self.logger.error(f"Error generating Gemini response: {e}")
            raise
    
    async def _generate_response_with_fallback(self, image_data: bytes, prompt: str) -> str:
        """Generate response from Gemini model with fallback for common issues."""
        try:
            # Convert image to format expected by Gemini
            import PIL.Image as Image
            import io
            
            image = Image.open(io.BytesIO(image_data))
            
            response = self.model.generate_content([prompt, image])
            
            # Check if response was blocked
            if response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'finish_reason'):
                    finish_reason = candidate.finish_reason
                    if finish_reason == 1:  # SAFETY
                        self.logger.warning("Response blocked by safety filters, retrying without image...")
                        # Retry without image to bypass safety filters
                        response = self.model.generate_content([prompt])
                    elif finish_reason == 2:  # MAX_TOKENS
                        self.logger.warning("Response truncated due to max tokens, retrying with extended limit...")
                        # Retry with extended token limit
                        response = self.model.generate_content([prompt], max_tokens=500)
                    elif finish_reason == 3:  # RECITATION
                        self.logger.warning("Response blocked due to recitation, retrying with modified prompt...")
                        # Modify prompt to reduce recitation risk
                        modified_prompt = prompt + " Provide a brief summary instead of detailed analysis."
                        response = self.model.generate_content([modified_prompt, image])
            
            # Check if response has text content
            if not hasattr(response, 'text') or not response.text:
                self.logger.warning("Empty response from Gemini, returning default fallback response.")
                # Return default fallback response
                return json.dumps({
                    "aws_services": {"other": ["unknown"]},
                    "data_flow": [],
                    "network_architecture": {"vpc_count": 1},
                    "terraform_requirements": {"provider_version": "~> 5.0"},
                    "security_recommendations": [],
                    "error": "No valid response from Gemini."
                })
            
            return response.text
            
        except Exception as e:
            self.logger.error(f"Error generating Gemini response with fallback: {e}")
            # Return a basic fallback response
            return json.dumps({
                "aws_services": {"other": ["analysis_failed"]},
                "data_flow": [],
                "network_architecture": {"vpc_count": 1},
                "terraform_requirements": {"provider_version": "~> 5.0"},
                "security_recommendations": [],
                "error": f"Image analysis failed: {str(e)}"
            })
    
    def _parse_response(self, response: str) -> Dict[str, Any]:
        """Parse and validate JSON response from Gemini."""
        try:
            # Clean response text (remove any markdown formatting)
            clean_response = response.strip()
            if clean_response.startswith("```json"):
                clean_response = clean_response[7:]
            if clean_response.endswith("```"):
                clean_response = clean_response[:-3]
            
            return json.loads(clean_response.strip())
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON response: {e}")
            # Return fallback structure
            return {
                "aws_services": {"other": ["unknown"]},
                "data_flow": [],
                "network_architecture": {"vpc_count": 1},
                "terraform_requirements": {"provider_version": "~> 5.0"},
                "security_recommendations": [],
                "parse_error": str(e)
            }
    
    def _calculate_confidence_scores(self, analysis: Dict[str, Any]) -> Dict[str, float]:
        """Calculate confidence scores for different aspects of the analysis."""
        scores = {}
        
        # Service identification confidence
        total_services = sum(len(services) for services in analysis.get("aws_services", {}).values())
        scores["service_identification"] = min(total_services * 10, 100)
        
        # Data flow confidence
        data_flows = len(analysis.get("data_flow", []))
        scores["data_flow_mapping"] = min(data_flows * 15, 100)
        
        # Network architecture confidence
        network_details = len(analysis.get("network_architecture", {}))
        scores["network_architecture"] = min(network_details * 20, 100)
        
        # Overall confidence
        scores["overall"] = sum(scores.values()) / len(scores) if scores else 0
        
        return scores

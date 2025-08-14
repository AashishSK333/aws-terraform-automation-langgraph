"""JSON validation utilities."""

import json
import jsonschema
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


# JSON Schema for architecture analysis
ARCHITECTURE_ANALYSIS_SCHEMA = {
    "type": "object",
    "required": ["aws_services", "data_flow", "network_architecture", "terraform_requirements"],
    "properties": {
        "aws_services": {
            "type": "object",
            "properties": {
                "compute": {"type": "array", "items": {"type": "string"}},
                "storage": {"type": "array", "items": {"type": "string"}},
                "networking": {"type": "array", "items": {"type": "string"}},
                "databases": {"type": "array", "items": {"type": "string"}},
                "analytics": {"type": "array", "items": {"type": "string"}},
                "security": {"type": "array", "items": {"type": "string"}},
                "other": {"type": "array", "items": {"type": "string"}}
            }
        },
        "data_flow": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["source", "target", "connection_type"],
                "properties": {
                    "source": {"type": "string"},
                    "target": {"type": "string"},
                    "connection_type": {"type": "string"},
                    "protocol": {"type": "string"},
                    "description": {"type": "string"}
                }
            }
        },
        "network_architecture": {
            "type": "object",
            "properties": {
                "vpc_count": {"type": "integer", "minimum": 1},
                "subnet_types": {"type": "array", "items": {"type": "string"}},
                "availability_zones": {"type": "integer", "minimum": 1},
                "load_balancers": {"type": "array", "items": {"type": "string"}},
                "security_groups": {"type": "array", "items": {"type": "string"}}
            }
        },
        "terraform_requirements": {
            "type": "object",
            "properties": {
                "provider_version": {"type": "string"},
                "required_variables": {"type": "array", "items": {"type": "string"}},
                "resource_estimates": {"type": "object"}
            }
        }
    }
}

# JSON Schema for quality evaluation
QUALITY_EVALUATION_SCHEMA = {
    "type": "object",
    "required": ["overall_score", "feedback", "passed"],
    "properties": {
        "overall_score": {"type": "number", "minimum": 0, "maximum": 100},
        "criteria_scores": {"type": "object"},
        "feedback": {"type": "string"},
        "passed": {"type": "boolean"},
        "recommendations": {"type": "array", "items": {"type": "string"}}
    }
}


class JSONValidator:
    """Utility for validating JSON data against schemas."""
    
    @staticmethod
    def validate_architecture_analysis(data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate architecture analysis JSON against schema."""
        try:
            jsonschema.validate(instance=data, schema=ARCHITECTURE_ANALYSIS_SCHEMA)
            logger.info("Architecture analysis JSON validation passed")
            return True, None
        except jsonschema.exceptions.ValidationError as e:
            error_msg = f"Architecture analysis validation failed: {e.message}"
            logger.error(error_msg)
            return False, error_msg
    
    @staticmethod
    def validate_quality_evaluation(data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate quality evaluation JSON against schema."""
        try:
            jsonschema.validate(instance=data, schema=QUALITY_EVALUATION_SCHEMA)
            logger.info("Quality evaluation JSON validation passed")
            return True, None
        except jsonschema.exceptions.ValidationError as e:
            error_msg = f"Quality evaluation validation failed: {e.message}"
            logger.error(error_msg)
            return False, error_msg
    
    @staticmethod
    def sanitize_json_string(json_str: str) -> str:
        """Clean and sanitize JSON string from LLM responses."""
        # Remove markdown formatting
        clean_str = json_str.strip()
        
        if clean_str.startswith("```json"):
            clean_str = clean_str[7:]
        elif clean_str.startswith("```"):
            clean_str = clean_str[3:]
        
        if clean_str.endswith("```"):
            clean_str = clean_str[:-3]
        
        return clean_str.strip()
    
    @staticmethod
    def safe_parse_json(json_str: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Safely parse JSON string with error handling."""
        try:
            clean_str = JSONValidator.sanitize_json_string(json_str)
            data = json.loads(clean_str)
            return data, None
        except json.JSONDecodeError as e:
            error_msg = f"JSON parsing failed: {e}"
            logger.error(error_msg)
            return None, error_msg

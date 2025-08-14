"""
Configuration settings for the A2A Framework.
"""
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def get_env_var(key: str, default: str = "") -> str:
    """Get environment variable with fallback to default."""
    return os.getenv(key, default)

def get_env_float(key: str, default: float) -> float:
    """Get environment variable as float with fallback to default."""
    try:
        return float(os.getenv(key, str(default)))
    except ValueError:
        return default

def get_env_int(key: str, default: int) -> int:
    """Get environment variable as int with fallback to default."""
    try:
        return int(os.getenv(key, str(default)))
    except ValueError:
        return default

def get_env_bool(key: str, default: bool) -> bool:
    """Get environment variable as bool with fallback to default."""
    value = os.getenv(key, str(default)).lower()
    return value in ('true', '1', 'yes', 'on')


class Settings:
    """Application settings with environment variable support."""
    
    def __init__(self):
        # API Keys
        self.openai_api_key = get_env_var("OPENAI_API_KEY")
        self.anthropic_api_key = get_env_var("ANTHROPIC_API_KEY")
        self.google_api_key = get_env_var("GOOGLE_API_KEY")
        
        # LangSmith Configuration
        self.langsmith_tracing = get_env_bool("LANGCHAIN_TRACING_V2", True)
        self.langsmith_api_key = get_env_var("LANGCHAIN_API_KEY")
        self.langsmith_project = get_env_var("LANGCHAIN_PROJECT", "A2A-Framework")
        
        # Quality Gate Configuration
        self.evaluation_threshold = get_env_float("EVALUATION_THRESHOLD", 80.0)
        self.max_retries = get_env_int("MAX_RETRIES", 3)
        
        # Model Configuration
        self.gemini_model = get_env_var("GEMINI_MODEL", "gemini-1.5-pro")
        self.gpt4_model = get_env_var("GPT4_MODEL", "gpt-4o")
        self.claude_model = get_env_var("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")
        
        # Directory Configuration
        self.terraform_output_dir = get_env_var("TERRAFORM_OUTPUT_DIR", "output/terraform")
        self.logs_output_dir = get_env_var("LOGS_OUTPUT_DIR", "output/logs")
        self.examples_dir = get_env_var("EXAMPLES_DIR", "examples/sample_diagrams")
        
        # Workflow Configuration
        self.enable_logging = get_env_bool("ENABLE_LOGGING", True)
        self.log_level = get_env_var("LOG_LEVEL", "INFO")


# Global settings instance
settings = Settings()

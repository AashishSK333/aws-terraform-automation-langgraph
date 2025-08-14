"""State management for the A2A Framework workflow."""

from typing import TypedDict, Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum


class WorkflowStatus(Enum):
    """Workflow execution status."""
    INITIALIZING = "initializing"
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    QUALITY_GATE_FAILED = "quality_gate_failed"
    TERRAFORM_GENERATED = "terraform_generated"


class AgentType(Enum):
    """Types of agents in the workflow."""
    GEMINI = "gemini"
    GPT4O = "gpt4o"
    CLAUDE = "claude"


@dataclass
class QualityScore:
    """Quality score with detailed feedback."""
    score: float
    feedback: str
    passed: bool
    details: Dict[str, Any]


@dataclass
class AgentResult:
    """Result from an agent execution."""
    agent_type: AgentType
    success: bool
    data: Dict[str, Any]
    error_message: Optional[str] = None
    execution_time: Optional[float] = None


class WorkflowState(TypedDict):
    """Complete state for the A2A Framework workflow."""
    
    # Input
    image_path: str
    
    # Workflow Status
    status: WorkflowStatus
    current_step: int
    
    # Step 1: Image Parsing (Gemini)
    image_analysis: Optional[Dict[str, Any]]
    image_analysis_confidence: Optional[Dict[str, float]]
    
    # Step 2: Quality Gate 1 (GPT-4o)
    parsing_evaluation: Optional[QualityScore]
    
    # Step 3: Terraform Generation (Claude)
    terraform_code: Optional[Dict[str, str]]  # filename -> content
    
    # Step 4: Quality Gate 2 (GPT-4o)
    terraform_evaluation: Optional[QualityScore]
    
    # Results and Metadata
    agent_results: List[AgentResult]
    error_messages: List[str]
    execution_times: Dict[str, float]
    final_output_path: Optional[str]
    
    # Configuration
    threshold: float
    max_retries: int

"""
Enhanced Terraform workflow using LangGraph with comprehensive logging.
Supports image-to-Terraform conversion with quality gates and detailed step tracking.
"""

import asyncio
import os
import json
import logging
import time
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from langsmith.run_helpers import traceable
from langsmith import trace

from src.graph.state import WorkflowState, WorkflowStatus, QualityScore, AgentType
from src.agents.gemini_agent import GeminiAgent
from src.agents.gpt4o_agent import GPT4oAgent
from src.agents.claude_agent import ClaudeAgent
from src.config.settings import settings
from src.utils.terraform_writer import TerraformWriter
from src.utils.logging_utils import (
    setup_logging, 
    OrchestrationLogger, 
    ProcessStep, 
    create_step_result
)

logger = logging.getLogger(__name__)


class TerraformWorkflowGraph:
    """Enhanced LangGraph workflow for A2A Framework with comprehensive logging."""
    
    def __init__(self):
        self.setup_logging()
        self.initialize_agents()
        
        # Initialize TerraformWriter with output directory
        self.terraform_writer = TerraformWriter(settings.terraform_output_dir)
        
        # Initialize comprehensive logger
        self.orchestration_logger = OrchestrationLogger(settings.logs_output_dir)
        
        # Log initial configuration
        config_data = {
            "evaluation_threshold": settings.evaluation_threshold,
            "terraform_output_dir": settings.terraform_output_dir,
            "logs_output_dir": settings.logs_output_dir,
            "gemini_model": settings.gemini_model,
            "gpt4_model": settings.gpt4_model,
            "claude_model": settings.claude_model,
            "max_retries": settings.max_retries,
            "langsmith_tracing": settings.langsmith_tracing,
            "langsmith_project": settings.langsmith_project,
        }
        self.orchestration_logger.log_configuration(config_data)
        
        # Log LangSmith status
        if settings.langsmith_tracing and settings.langsmith_api_key:
            logger.info(f"LangSmith tracing enabled for project: {settings.langsmith_project}")
        else:
            logger.info("LangSmith tracing disabled (no API key or tracing disabled)")
    
    def setup_logging(self):
        """Setup logging configuration."""
        setup_logging(
            log_level=settings.log_level,
            log_dir=settings.logs_output_dir
        )
        logger.info("TerraformWorkflowGraph initialized")
    
    def initialize_agents(self):
        """Initialize all agents for the workflow."""
        try:
            self.gemini_agent = GeminiAgent(
                api_key=settings.google_api_key,
                model_name=settings.gemini_model
            )
            self.gpt4o_agent = GPT4oAgent(
                api_key=settings.openai_api_key,
                model_name=settings.gpt4_model
            )
            self.claude_agent = ClaudeAgent(
                api_key=settings.anthropic_api_key,
                model_name=settings.claude_model
            )
            logger.info("All agents initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize agents: {e}")
            raise
    
    def create_workflow(self) -> StateGraph:
        """Create the LangGraph workflow with quality gates."""
        workflow = StateGraph(WorkflowState)
        
        # Add nodes for each step
        workflow.add_node("parse_image", self.parse_image_node)
        workflow.add_node("evaluate_parsing", self.evaluate_parsing_node)
        workflow.add_node("generate_terraform", self.generate_terraform_node)
        workflow.add_node("evaluate_terraform", self.evaluate_terraform_node)
        workflow.add_node("finalize_output", self.finalize_output_node)
        
        # Define edges with conditional routing based on quality gates
        workflow.set_entry_point("parse_image")
        
        workflow.add_edge("parse_image", "evaluate_parsing")
        workflow.add_conditional_edges(
            "evaluate_parsing",
            self.should_continue_after_parsing,
            {
                "continue": "generate_terraform",
                "stop": END
            }
        )
        
        workflow.add_edge("generate_terraform", "evaluate_terraform")
        workflow.add_conditional_edges(
            "evaluate_terraform",
            self.should_continue_after_terraform,
            {
                "continue": "finalize_output",
                "stop": END
            }
        )
        
        workflow.add_edge("finalize_output", END)
        
        return workflow.compile()
    
    @traceable(name="Parse Image Node")
    async def parse_image_node(self, state: WorkflowState) -> WorkflowState:
        """Step 1: Parse architecture diagram using Gemini agent."""
        start_time = time.time()
        
        # Log step start
        self.orchestration_logger.log_step_start(
            step=ProcessStep.IMAGE_PARSING,
            agent_type="Gemini",
            input_data={"image_path": state.get("image_path", "Unknown")}
        )
        
        try:
            logger.info("Starting image parsing with Gemini agent")
            
            # Call Gemini agent
            result = await self.gemini_agent.execute({"image_path": state["image_path"]})
            
            execution_time = time.time() - start_time
            
            if result.success:
                # Update state
                state["image_analysis"] = result.data
                state["image_analysis_confidence"] = result.data.get("confidence_scores", {})
                state["status"] = WorkflowStatus.RUNNING
                
                # Log successful completion
                step_result = create_step_result(
                    step=ProcessStep.IMAGE_PARSING,
                    agent_type="Gemini",
                    success=True,
                    execution_time=execution_time,
                    content=str(result.data),
                    metadata={
                        "agent": "Gemini",
                        "model": settings.gemini_model,
                        "confidence_score": result.data.get("confidence_score") if result.data else None
                    }
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                logger.info("Image parsing completed successfully")
            else:
                # Log failure
                step_result = create_step_result(
                    step=ProcessStep.IMAGE_PARSING,
                    agent_type="Gemini",
                    success=False,
                    execution_time=execution_time,
                    content="",
                    error_message=result.error_message
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                state["status"] = WorkflowStatus.FAILED
                logger.error(f"Image parsing failed: {result.error_message}")
                
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Unexpected error in image parsing: {e}"
            
            # Log exception
            step_result = create_step_result(
                step=ProcessStep.IMAGE_PARSING,
                agent_type="Gemini",
                success=False,
                execution_time=execution_time,
                content="",
                error_message=error_msg
            )
            self.orchestration_logger.log_step_completion(step_result)
            
            state["status"] = WorkflowStatus.FAILED
            logger.error(error_msg)
        
        return state
    
    @traceable(name="Evaluate Parsing Node")
    async def evaluate_parsing_node(self, state: WorkflowState) -> WorkflowState:
        """Step 2: Quality Gate 1 - Evaluate parsing quality using GPT-4o."""
        start_time = time.time()
        
        # Log step start
        self.orchestration_logger.log_step_start(
            step=ProcessStep.MODEL_EVALUATION_1,
            agent_type="GPT-4o",
            input_data={"parsed_architecture": "Architecture analysis from Gemini"}
        )
        
        try:
            logger.info("Starting parsing evaluation with GPT-4o agent")
            
            # Call GPT-4o agent for evaluation
            evaluation_input = {
                "evaluation_type": "parsing",
                "architecture_analysis": state["image_analysis"],
                "image_path": state["image_path"]
            }
            result = await self.gpt4o_agent.execute(evaluation_input)
            
            execution_time = time.time() - start_time
            
            if result.success and result.data and "quality_score" in result.data:
                quality_score = result.data["quality_score"]
                score_value = quality_score.score
                passed_threshold = score_value >= settings.evaluation_threshold
                
                logger.info(f"Setting quality_scores in state. Score: {score_value}, Quality score object: {quality_score}")
                
                # Update state
                state["parsing_evaluation"] = result.data
                state["quality_scores"] = [quality_score]
                
                logger.info(f"State updated. Quality scores length: {len(state.get('quality_scores', []))}")
                
                # Log step completion with score
                step_result = create_step_result(
                    step=ProcessStep.MODEL_EVALUATION_1,
                    agent_type="GPT-4o",
                    success=True,
                    execution_time=execution_time,
                    content=str(result.data),
                    score=score_value,
                    threshold=settings.evaluation_threshold,
                    metadata={
                        "agent": "GPT-4o",
                        "model": settings.gpt4_model,
                        "evaluation_criteria": quality_score.details
                    }
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                # Log quality gate result
                self.orchestration_logger.log_quality_gate(
                    gate_number=1,
                    score=score_value,
                    threshold=settings.evaluation_threshold,
                    passed=passed_threshold
                )
                
                logger.info(f"Parsing evaluation completed. Score: {score_value}%")
                return state
                
            else:
                # Log failure
                step_result = create_step_result(
                    step=ProcessStep.MODEL_EVALUATION_1,
                    agent_type="GPT-4o",
                    success=False,
                    execution_time=execution_time,
                    content=str(result.data) if result else "",
                    error_message=result.error_message if result else "No result returned"
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                state["status"] = WorkflowStatus.FAILED
                logger.error(f"Parsing evaluation failed: {result.error_message if result else 'No result'}")
                
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Unexpected error in parsing evaluation: {e}"
            
            # Log exception
            step_result = create_step_result(
                step=ProcessStep.MODEL_EVALUATION_1,
                agent_type="GPT-4o",
                success=False,
                execution_time=execution_time,
                content="",
                error_message=error_msg
            )
            self.orchestration_logger.log_step_completion(step_result)
            
            state["status"] = WorkflowStatus.FAILED
            logger.error(error_msg)
        
        return state
    
    @traceable(name="Generate Terraform Node")
    async def generate_terraform_node(self, state: WorkflowState) -> WorkflowState:
        """Step 3: Generate Terraform code using Claude agent."""
        start_time = time.time()
        
        # Log step start
        self.orchestration_logger.log_step_start(
            step=ProcessStep.TERRAFORM_CREATION,
            agent_type="Claude",
            input_data={"architecture_input": "Validated architecture analysis"}
        )
        
        try:
            logger.info("Starting Terraform generation with Claude agent")
            
            # Call Claude agent
            result = await self.claude_agent.execute({"architecture_analysis": state["image_analysis"]})
            
            execution_time = time.time() - start_time
            
            if result.success:
                # Update state
                state["terraform_code"] = result.data
                state["status"] = WorkflowStatus.TERRAFORM_GENERATED
                
                # Debug logging to understand data structure
                logger.info(f"Claude result.data keys: {list(result.data.keys()) if result.data else 'None'}")
                logger.info(f"Checking for terraform_code in result.data: {'terraform_code' in result.data if result.data else False}")
                
                # Write Terraform files - result.data contains the terraform_code directly
                if result.data and "terraform_code" in result.data:
                    logger.info("Writing Terraform files to disk...")
                    output_dir = await self.terraform_writer.write_terraform_files(
                        result.data["terraform_code"],
                        state["image_analysis"]
                    )
                    state["terraform_output_dir"] = output_dir
                    logger.info(f"Terraform files written to: {output_dir}")
                else:
                    logger.warning(f"No terraform_code found in result.data. Available keys: {list(result.data.keys()) if result.data else 'None'}")

                # Log successful completion
                step_result = create_step_result(
                    step=ProcessStep.TERRAFORM_CREATION,
                    agent_type="Claude",
                    success=True,
                    execution_time=execution_time,
                    content=str(result.data),
                    metadata={
                        "agent": "Claude",
                        "model": settings.claude_model,
                        "files_generated": len(result.data.get("terraform_code", {})) if result.data else 0,
                        "output_directory": state.get("terraform_output_dir")
                    }
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                logger.info("Terraform generation completed successfully")
            else:
                # Log failure
                step_result = create_step_result(
                    step=ProcessStep.TERRAFORM_CREATION,
                    agent_type="Claude",
                    success=False,
                    execution_time=execution_time,
                    content="",
                    error_message=result.error_message
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                state["status"] = WorkflowStatus.FAILED
                logger.error(f"Terraform generation failed: {result.error_message}")
                
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Unexpected error in Terraform generation: {e}"
            
            # Log exception
            step_result = create_step_result(
                step=ProcessStep.TERRAFORM_CREATION,
                agent_type="Claude",
                success=False,
                execution_time=execution_time,
                content="",
                error_message=error_msg
            )
            self.orchestration_logger.log_step_completion(step_result)
            
            state["status"] = WorkflowStatus.FAILED
            logger.error(error_msg)
        
        return state
    
    @traceable(name="Evaluate Terraform Node")
    async def evaluate_terraform_node(self, state: WorkflowState) -> WorkflowState:
        """Step 4: Quality Gate 2 - Evaluate Terraform code using GPT-4o."""
        start_time = time.time()
        
        # Log step start
        self.orchestration_logger.log_step_start(
            step=ProcessStep.MODEL_EVALUATION_2,
            agent_type="GPT-4o",
            input_data={"terraform_code": "Generated Terraform files"}
        )
        
        try:
            logger.info("Starting Terraform evaluation with GPT-4o agent")
            
            # Call GPT-4o agent for Terraform evaluation
            evaluation_input = {
                "evaluation_type": "terraform",
                "terraform_code": state["terraform_code"],
                "architecture_analysis": state["image_analysis"]
            }
            result = await self.gpt4o_agent.execute(evaluation_input)
            
            execution_time = time.time() - start_time
            
            if result.success and result.data and "quality_score" in result.data:
                quality_score = result.data["quality_score"]
                score_value = quality_score.score
                passed_threshold = score_value >= settings.evaluation_threshold
                
                # Update state
                state["terraform_evaluation"] = result.data
                if "quality_scores" not in state:
                    state["quality_scores"] = []
                state["quality_scores"].append(quality_score)
                
                # Log step completion with score
                step_result = create_step_result(
                    step=ProcessStep.MODEL_EVALUATION_2,
                    agent_type="GPT-4o",
                    success=True,
                    execution_time=execution_time,
                    content=str(result.data),
                    score=score_value,
                    threshold=settings.evaluation_threshold,
                    metadata={
                        "agent": "GPT-4o",
                        "model": settings.gpt4_model,
                        "evaluation_criteria": quality_score.details
                    }
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                # Log quality gate result
                self.orchestration_logger.log_quality_gate(
                    gate_number=2,
                    score=score_value,
                    threshold=settings.evaluation_threshold,
                    passed=passed_threshold
                )
                
                logger.info(f"Terraform evaluation completed. Score: {score_value}%")
                
            else:
                # Log failure
                step_result = create_step_result(
                    step=ProcessStep.MODEL_EVALUATION_2,
                    agent_type="GPT-4o",
                    success=False,
                    execution_time=execution_time,
                    content=str(result.data) if result else "",
                    error_message=result.error_message if result else "No result returned"
                )
                self.orchestration_logger.log_step_completion(step_result)
                
                state["status"] = WorkflowStatus.FAILED
                logger.error(f"Terraform evaluation failed: {result.error_message if result else 'No result'}")
                
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Unexpected error in Terraform evaluation: {e}"
            
            # Log exception
            step_result = create_step_result(
                step=ProcessStep.MODEL_EVALUATION_2,
                agent_type="GPT-4o",
                success=False,
                execution_time=execution_time,
                content="",
                error_message=error_msg
            )
            self.orchestration_logger.log_step_completion(step_result)
            
            state["status"] = WorkflowStatus.FAILED
            logger.error(error_msg)
        
        return state
    
    @traceable(name="Finalize Output Node")
    async def finalize_output_node(self, state: WorkflowState) -> WorkflowState:
        """Finalize the workflow and generate comprehensive summary."""
        logger.info("Finalizing workflow output")
        
        # Calculate summary statistics
        total_execution_time = sum(
            step_data.get("execution_time", 0) 
            for step_data in self.orchestration_logger.session_data["steps"]
        )
        
        successful_steps = len([
            step for step in self.orchestration_logger.session_data["steps"]
            if step.get("success", False)
        ])
        
        failed_steps = len(self.orchestration_logger.session_data["steps"]) - successful_steps
        
        # Check if ready for deployment (all quality gates passed)
        quality_scores = state.get("quality_scores", [])
        ready_for_deployment = (
            len(quality_scores) == 2 and
            all(score.score >= settings.evaluation_threshold for score in quality_scores) and
            state.get("status") != WorkflowStatus.FAILED
        )
        
        # Create threshold summary
        threshold_checks = {
            "evaluation_threshold": settings.evaluation_threshold
        }
        
        if len(quality_scores) >= 1:
            threshold_checks["step_2_score"] = quality_scores[0].score
        if len(quality_scores) >= 2:
            threshold_checks["step_4_score"] = quality_scores[1].score
        
        # Create comprehensive summary
        summary = {
            "total_execution_time": total_execution_time,
            "successful_steps": successful_steps,
            "failed_steps": failed_steps,
            "total_steps": 4,
            "ready_for_deployment": ready_for_deployment,
            "threshold_checks": threshold_checks,
            "terraform_output_dir": state.get("terraform_output_dir"),
            "final_status": state.get("status", WorkflowStatus.FAILED).value
        }
        
        # Log comprehensive session summary
        self.orchestration_logger.log_session_summary(summary)
        
        # Update final state
        if ready_for_deployment:
            state["status"] = WorkflowStatus.COMPLETED
        
        # Store log file references in state
        log_files = self.orchestration_logger.get_log_files()
        state["log_files"] = log_files
        
        logger.info(f"Workflow finalized. Status: {state['status'].value}")
        return state
    
    def should_continue_after_parsing(self, state: WorkflowState) -> str:
        """Quality Gate 1: Decide whether to continue after parsing evaluation."""
        logger.info(f"Checking if workflow should continue after parsing. Status: {state.get('status')}")
        
        if state.get("status") == WorkflowStatus.FAILED:
            logger.info("Workflow failed - stopping")
            return "stop"
        
        # Check parsing_evaluation instead of quality_scores
        parsing_evaluation = state.get("parsing_evaluation")
        logger.info(f"Parsing evaluation found: {parsing_evaluation is not None}")
        
        if parsing_evaluation and "quality_score" in parsing_evaluation:
            quality_score = parsing_evaluation["quality_score"]
            score_value = quality_score.score if hasattr(quality_score, 'score') else quality_score
            threshold = settings.evaluation_threshold
            logger.info(f"Comparing score {score_value} >= threshold {threshold}")
            
            if score_value >= threshold:
                logger.info("Quality gate passed - continuing to Terraform generation")
                return "continue"
            else:
                logger.info("Quality gate failed - stopping")
                return "stop"
        
        logger.info("No parsing evaluation found - stopping")
        return "stop"
    
    def should_continue_after_terraform(self, state: WorkflowState) -> str:
        """Quality Gate 2: Decide whether to continue after Terraform evaluation."""
        if state.get("status") == WorkflowStatus.FAILED:
            return "stop"
        
        quality_scores = state.get("quality_scores", [])
        if len(quality_scores) >= 2 and quality_scores[1].score >= settings.evaluation_threshold:
            return "continue"
        
        return "stop"
    
    @traceable(name="A2A Workflow Run")
    async def run_workflow(self, image_path: str) -> Dict[str, Any]:
        """Run the complete A2A workflow with comprehensive logging."""
        logger.info(f"Starting A2A workflow for image: {image_path}")
        
        # Initialize state
        initial_state: WorkflowState = {
            "image_path": image_path,
            "status": WorkflowStatus.INITIALIZING,
            "quality_scores": [],
            "parsed_architecture": None,
            "terraform_code": None,
            "parsing_evaluation": None,
            "terraform_evaluation": None,
            "terraform_output_dir": None,
            "log_files": None
        }
        
        # Create and run workflow
        workflow = self.create_workflow()
        
        try:
            # Execute workflow
            final_state = await workflow.ainvoke(initial_state)
            
            logger.info("A2A workflow completed successfully")
            return final_state
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            
            # Log workflow failure
            error_summary = {
                "total_execution_time": 0,
                "successful_steps": 0,
                "failed_steps": 1,
                "total_steps": 4,
                "ready_for_deployment": False,
                "error": str(e),
                "final_status": "FAILED"
            }
            self.orchestration_logger.log_session_summary(error_summary)
            
            raise

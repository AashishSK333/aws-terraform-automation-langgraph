"""Base agent class for the A2A Framework."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import asyncio
import time
import logging
from src.graph.state import AgentResult, AgentType

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all agents in the A2A Framework."""
    
    def __init__(self, agent_type: AgentType, api_key: str, model_name: str):
        self.agent_type = agent_type
        self.api_key = api_key
        self.model_name = model_name
        self.logger = logging.getLogger(f"{__name__}.{agent_type.value}")
    
    async def execute(self, input_data: Dict[str, Any], **kwargs) -> AgentResult:
        """Execute the agent with error handling and timing."""
        start_time = time.time()
        
        try:
            self.logger.info(f"Starting {self.agent_type.value} agent execution")
            
            # Validate input
            self._validate_input(input_data)
            
            # Execute agent-specific logic
            result_data = await self._process(input_data, **kwargs)
            
            execution_time = time.time() - start_time
            self.logger.info(f"{self.agent_type.value} agent completed in {execution_time:.2f}s")
            
            return AgentResult(
                agent_type=self.agent_type,
                success=True,
                data=result_data,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"{self.agent_type.value} agent failed: {str(e)}"
            self.logger.error(error_msg)
            
            return AgentResult(
                agent_type=self.agent_type,
                success=False,
                data={},
                error_message=error_msg,
                execution_time=execution_time
            )
    
    @abstractmethod
    async def _process(self, input_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Agent-specific processing logic."""
        pass
    
    @abstractmethod
    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """Validate input data for the agent."""
        pass

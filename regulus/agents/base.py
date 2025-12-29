"""
REGULUS-AI Base Agent

All agents inherit from this abstract base class.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from regulus.types import AgentType, AgentResponse, SystemState
from regulus.config import RegulusConfig, DEFAULT_CONFIG
from regulus.llm import LLMClient


class BaseAgent(ABC):
    """
    Abstract base class for all REGULUS agents.
    
    Each agent:
    - Has a specific type (AgentType enum)
    - Has access to the LLM client for reasoning
    - Has access to the system configuration
    - Implements a process() method that takes SystemState and returns AgentResponse
    - Cannot modify system state directly (returns new state)
    - Cannot access other agents directly (only through orchestrator)
    """
    
    agent_type: AgentType
    
    def __init__(
        self, 
        config: RegulusConfig = DEFAULT_CONFIG,
        llm_client: Optional[LLMClient] = None
    ):
        self.config = config
        self._llm = llm_client
        self._trace_id = str(uuid4())
    
    @property
    def llm(self) -> LLMClient:
        """Lazy initialization of LLM client."""
        if self._llm is None:
            self._llm = LLMClient(self.config.llm)
        return self._llm
    
    @property
    def name(self) -> str:
        """Human-readable name of the agent."""
        return f"{self.agent_type.value.title()}Agent"
    
    @abstractmethod
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Process the current system state and return a response.
        
        This is the core method that each agent must implement.
        It should NOT modify the input state - instead, return data
        that the orchestrator will use to create a new state.
        
        Args:
            state: Current system state (read-only)
            
        Returns:
            AgentResponse containing the agent's output
        """
        pass
    
    def _create_response(
        self, 
        success: bool, 
        data: Any, 
        error: Optional[str] = None
    ) -> AgentResponse:
        """Helper to create a standardized response."""
        return AgentResponse(
            agent=self.agent_type,
            success=success,
            data=data,
            error=error,
            timestamp=datetime.now(),
            trace_id=self._trace_id,
        )
    
    def _log(self, message: str) -> None:
        """Log a message with agent context."""
        timestamp = datetime.now().isoformat()
        print(f"[{timestamp}] [{self.name}] {message}")
    
    def __repr__(self) -> str:
        return f"<{self.name}>"


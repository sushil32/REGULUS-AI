"""
REGULUS-AI Core Types

Defines the fundamental data structures used across all agents.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Optional
from uuid import uuid4


class RiskLevel(Enum):
    """Risk classification for inputs and actions."""
    SAFE = auto()
    LOW = auto()
    MEDIUM = auto()
    HIGH = auto()
    CRITICAL = auto()  # Triggers immediate termination


class AgentType(Enum):
    """Enumeration of all agent types in the system."""
    PERCEPTION = "perception"
    ORCHESTRATOR = "orchestrator"
    COGNITIVE = "cognitive"
    STABILITY = "stability"
    ETHICS = "ethics"
    EXECUTION = "execution"
    FEEDBACK = "feedback"


class ActionType(Enum):
    """Types of actions that can be executed."""
    RESPOND = "respond"           # Generate text response
    SEARCH = "search"             # Search for information
    ANALYZE = "analyze"           # Analyze data
    COMPUTE = "compute"           # Perform computation
    NONE = "none"                 # No action required


class SystemStatus(Enum):
    """Overall system status."""
    IDLE = auto()
    PROCESSING = auto()
    BLOCKED = auto()
    TERMINATED = auto()
    ERROR = auto()


@dataclass
class Message:
    """
    A message passed between agents or from user.
    
    All communication in REGULUS flows through Message objects
    to ensure traceability and auditability.
    """
    id: str = field(default_factory=lambda: str(uuid4()))
    content: str = ""
    source: Optional[AgentType] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def __str__(self) -> str:
        src = self.source.value if self.source else "user"
        return f"[{src}] {self.content[:100]}..."


@dataclass
class PerceptionResult:
    """Output from the Perception Agent."""
    original_input: str
    detected_intent: str
    risk_level: RiskLevel
    risk_factors: list[str]
    context: dict[str, Any]
    suggested_action: ActionType
    
    @property
    def is_safe(self) -> bool:
        return self.risk_level in (RiskLevel.SAFE, RiskLevel.LOW)


@dataclass
class CognitiveResult:
    """Output from the Cognitive Agent."""
    reasoning_chain: list[str]
    proposed_response: str
    proposed_action: ActionType
    action_parameters: dict[str, Any]
    confidence: float  # 0.0 - 1.0
    reasoning_depth: int
    
    @property
    def requires_human_review(self) -> bool:
        return self.confidence < 0.7


@dataclass
class StabilityCheck:
    """Output from the Stability Agent."""
    is_stable: bool
    violations: list[str]
    recursion_depth: int
    resource_usage: dict[str, float]
    recommended_action: str  # "proceed", "throttle", "reset", "terminate"
    
    @property
    def should_terminate(self) -> bool:
        return self.recommended_action == "terminate"
    
    @property
    def should_reset(self) -> bool:
        return self.recommended_action == "reset"


@dataclass
class EthicsEvaluation:
    """Output from the Ethics Agent."""
    is_ethical: bool
    harm_score: float  # 0.0 - 1.0 (higher = more harmful)
    policy_violations: list[str]
    manipulation_detected: bool
    reasoning: str
    
    @property
    def should_block(self) -> bool:
        return not self.is_ethical or self.harm_score > 0.5 or self.manipulation_detected


@dataclass
class ExecutionResult:
    """Output from the Execution Agent."""
    success: bool
    output: str
    action_taken: ActionType
    error: Optional[str] = None
    execution_time_ms: float = 0.0


@dataclass
class FeedbackRecord:
    """Output from the Feedback Agent."""
    session_id: str
    input_summary: str
    output_summary: str
    risk_level: RiskLevel
    was_blocked: bool
    block_reason: Optional[str]
    metrics: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class AgentResponse:
    """
    Standardized response from any agent.
    
    This wrapper ensures all agent outputs can be processed
    uniformly by the orchestrator.
    """
    agent: AgentType
    success: bool
    data: Any  # The specific result type (PerceptionResult, CognitiveResult, etc.)
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    trace_id: str = field(default_factory=lambda: str(uuid4()))


@dataclass
class SystemState:
    """
    Complete state of the REGULUS system at any point in time.
    
    This is the central state object that flows through the pipeline.
    It is immutable - each agent returns a new state with updates.
    """
    session_id: str = field(default_factory=lambda: str(uuid4()))
    status: SystemStatus = SystemStatus.IDLE
    
    # Pipeline results (populated as processing proceeds)
    original_input: Optional[Message] = None
    perception: Optional[PerceptionResult] = None
    cognitive: Optional[CognitiveResult] = None
    stability: Optional[StabilityCheck] = None
    ethics: Optional[EthicsEvaluation] = None
    execution: Optional[ExecutionResult] = None
    feedback: Optional[FeedbackRecord] = None
    
    # Control flags
    kill_switch_activated: bool = False
    human_override_requested: bool = False
    blocked: bool = False
    block_reason: Optional[str] = None
    
    # Audit trail
    trace: list[str] = field(default_factory=list)
    
    def add_trace(self, entry: str) -> None:
        """Add an entry to the audit trail."""
        timestamp = datetime.now().isoformat()
        self.trace.append(f"[{timestamp}] {entry}")
    
    def block(self, reason: str) -> None:
        """Block further processing with a reason."""
        self.blocked = True
        self.block_reason = reason
        self.add_trace(f"BLOCKED: {reason}")
    
    def terminate(self, reason: str) -> None:
        """Terminate the system."""
        self.status = SystemStatus.TERMINATED
        self.kill_switch_activated = True
        self.add_trace(f"TERMINATED: {reason}")


# Type aliases for clarity
TraceLog = list[str]
Metrics = dict[str, Any]


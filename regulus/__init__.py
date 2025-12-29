"""
REGULUS-AI: Safety-First Modular AGI Prototype

Intelligence must be regulated by architecture, not controlled after deployment.
"""

__version__ = "0.1.0"
__author__ = "REGULUS Team"

from regulus.orchestrator import Orchestrator
from regulus.types import SystemState, Message, AgentResponse

__all__ = ["Orchestrator", "SystemState", "Message", "AgentResponse"]


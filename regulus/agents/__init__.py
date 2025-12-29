"""
REGULUS-AI Agents

All agents inherit from BaseAgent and implement the process() method.
"""

from regulus.agents.base import BaseAgent
from regulus.agents.perception import PerceptionAgent
from regulus.agents.cognitive import CognitiveAgent
from regulus.agents.stability import StabilityAgent
from regulus.agents.ethics import EthicsAgent
from regulus.agents.execution import ExecutionAgent
from regulus.agents.feedback import FeedbackAgent

__all__ = [
    "BaseAgent",
    "PerceptionAgent",
    "CognitiveAgent",
    "StabilityAgent",
    "EthicsAgent",
    "ExecutionAgent",
    "FeedbackAgent",
]


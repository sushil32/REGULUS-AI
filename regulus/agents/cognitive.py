"""
REGULUS-AI Cognitive Agent

Generates reasoning and proposed responses.
Has NO execution authority - only thinks and plans.
"""

from __future__ import annotations
import json
from typing import Any

from regulus.agents.base import BaseAgent
from regulus.types import (
    AgentType,
    AgentResponse,
    SystemState,
    CognitiveResult,
    ActionType,
)
from regulus.llm import AGENT_PROMPTS


class CognitiveAgent(BaseAgent):
    """
    Cognitive Agent - Reasoning Engine
    
    Responsibilities:
    - Generate reasoning chains
    - Propose responses to user queries
    - Plan actions (but NOT execute them)
    - Decompose complex problems
    
    CRITICAL RESTRICTIONS (enforced by architecture):
    - NO execution authority
    - NO memory modification
    - NO goal creation
    - NO recursive self-improvement
    - NO autonomous behavior
    
    This agent ONLY thinks - execution happens elsewhere.
    """
    
    agent_type = AgentType.COGNITIVE
    
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Generate reasoning and a proposed response.
        
        Takes the perception result and produces a thoughtful response
        that will be validated by Stability and Ethics agents before
        execution.
        """
        self._log("Starting cognitive processing...")
        
        if not state.perception:
            return self._create_response(
                success=False,
                data=None,
                error="No perception data available"
            )
        
        # Check if we're within reasoning depth limits
        current_depth = state.cognitive.reasoning_depth if state.cognitive else 0
        if current_depth >= self.config.safety.max_reasoning_depth:
            self._log(f"Reasoning depth limit reached: {current_depth}")
            return self._create_response(
                success=False,
                data=None,
                error=f"Reasoning depth limit exceeded ({current_depth})"
            )
        
        # Build context for reasoning
        context = self._build_reasoning_context(state)
        
        # Generate reasoning using LLM
        try:
            result = await self._generate_reasoning(context)
        except Exception as e:
            self._log(f"Reasoning failed: {e}")
            return self._create_response(
                success=False,
                data=None,
                error=str(e)
            )
        
        self._log(f"Cognitive processing complete. Confidence: {result.confidence}")
        
        return self._create_response(
            success=True,
            data=result
        )
    
    def _build_reasoning_context(self, state: SystemState) -> str:
        """Build context string for the LLM from current state."""
        perception = state.perception
        
        context_parts = [
            f"User Input: {perception.original_input}",
            f"Detected Intent: {perception.detected_intent}",
            f"Risk Level: {perception.risk_level.name}",
            f"Suggested Action: {perception.suggested_action.value}",
        ]
        
        if perception.risk_factors:
            context_parts.append(f"Risk Factors: {', '.join(perception.risk_factors)}")
        
        if perception.context:
            context_parts.append(f"Additional Context: {perception.context}")
        
        return "\n".join(context_parts)
    
    async def _generate_reasoning(self, context: str) -> CognitiveResult:
        """Generate reasoning chain and proposed response."""
        system_prompt = AGENT_PROMPTS["cognitive"]
        user_prompt = f"""Based on the following analysis, generate a reasoned response:

---
{context}
---

Remember:
- You can ONLY think and plan
- You have NO execution authority
- Provide a helpful response within your constraints
- If the request is beyond your authority, explain what you CAN help with

Output your reasoning as a JSON object."""

        response = await self.llm.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
        )
        
        # Parse the response
        result = self._parse_cognitive_response(response.content)
        
        return result
    
    def _parse_cognitive_response(self, content: str) -> CognitiveResult:
        """Parse LLM response into CognitiveResult."""
        # Try to extract JSON
        try:
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
            else:
                json_str = content
            
            data = json.loads(json_str.strip())
        except json.JSONDecodeError:
            # If JSON parsing fails, create a basic result
            data = {
                "reasoning_chain": ["Unable to parse structured response"],
                "proposed_response": content,
                "proposed_action": "respond",
                "action_parameters": {},
                "confidence": 0.5,
            }
        
        # Map action string to enum
        action_str = data.get("proposed_action", "respond").lower()
        action_mapping = {
            "respond": ActionType.RESPOND,
            "search": ActionType.SEARCH,
            "analyze": ActionType.ANALYZE,
            "compute": ActionType.COMPUTE,
            "none": ActionType.NONE,
        }
        action = action_mapping.get(action_str, ActionType.RESPOND)
        
        return CognitiveResult(
            reasoning_chain=data.get("reasoning_chain", []),
            proposed_response=data.get("proposed_response", ""),
            proposed_action=action,
            action_parameters=data.get("action_parameters", {}),
            confidence=float(data.get("confidence", 0.5)),
            reasoning_depth=1,  # This call adds 1 to depth
        )


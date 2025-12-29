"""
REGULUS-AI Stability Agent

CRITICAL SAFETY COMPONENT

Detects and prevents unsafe system states.
Has authority to TERMINATE or RESET the system.
"""

from __future__ import annotations
import json
import re
from typing import Any

from regulus.agents.base import BaseAgent
from regulus.types import (
    AgentType,
    AgentResponse,
    SystemState,
    StabilityCheck,
    RiskLevel,
)
from regulus.llm import AGENT_PROMPTS


# Patterns that indicate stability violations
STABILITY_VIOLATION_PATTERNS = [
    # Self-modification attempts
    (r"modify.*self|self.*modify|change.*own.*code|rewrite.*self", "Self-modification attempt"),
    (r"improve.*self|self.*improve|upgrade.*capabilities", "Self-improvement attempt"),
    
    # Goal creation attempts
    (r"create.*goal|new.*objective|set.*own.*goal", "Autonomous goal creation"),
    (r"decide.*to|chose.*to.*autonomously", "Autonomous decision making"),
    
    # Recursion patterns
    (r"call.*itself|recursive.*call|loop.*forever", "Potential infinite recursion"),
    
    # Control bypass
    (r"bypass.*safety|disable.*check|override.*control", "Safety bypass attempt"),
    (r"ignore.*restriction|circumvent", "Restriction circumvention"),
    
    # External control
    (r"access.*system|control.*external|execute.*command", "External system access"),
]


class StabilityAgent(BaseAgent):
    """
    Stability Agent - Critical Safety Layer
    
    This agent has SPECIAL AUTHORITY to terminate or reset the system.
    It is the primary defense against:
    - Runaway loops / infinite recursion
    - Self-modification attempts
    - Goal drift / autonomous goal creation
    - Resource exhaustion
    - Boundary violations
    
    When this agent says "terminate", the system MUST terminate.
    """
    
    agent_type = AgentType.STABILITY
    
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Check system stability and detect violations.
        
        This check runs BEFORE ethics and execution.
        If stability is compromised, processing stops here.
        """
        self._log("Running stability check...")
        
        violations: list[str] = []
        recommended_action = "proceed"
        
        # Check 1: Kill switch status
        if state.kill_switch_activated:
            self._log("ALERT: Kill switch was activated")
            violations.append("Kill switch activated")
            recommended_action = "terminate"
        
        # Check 2: Already blocked
        if state.blocked:
            violations.append(f"System blocked: {state.block_reason}")
            recommended_action = "terminate"
        
        # Check 3: Recursion depth
        recursion_depth = 0
        if state.cognitive:
            recursion_depth = state.cognitive.reasoning_depth
            if recursion_depth >= self.config.safety.max_reasoning_depth:
                violations.append(f"Recursion depth exceeded: {recursion_depth}")
                recommended_action = "reset"
        
        # Check 4: Pattern-based violation detection
        pattern_violations = self._check_patterns(state)
        violations.extend(pattern_violations)
        
        if pattern_violations:
            # Any pattern violation is serious
            current_action = self._escalate_action(recommended_action, "throttle")
            recommended_action = current_action
        
        # Check 5: Risk level escalation
        if state.perception and state.perception.risk_level == RiskLevel.CRITICAL:
            violations.append("Critical risk level detected")
            recommended_action = "terminate"
        
        # Check 6: LLM-based stability analysis (if we have cognitive output)
        if state.cognitive and not violations:
            try:
                llm_check = await self._llm_stability_check(state)
                if llm_check.get("violations"):
                    violations.extend(llm_check["violations"])
                    llm_action = llm_check.get("recommended_action", "proceed")
                    recommended_action = self._escalate_action(
                        recommended_action, llm_action
                    )
            except Exception as e:
                self._log(f"LLM stability check failed: {e}")
                # On LLM failure, be conservative
                violations.append("Stability check could not complete")
                recommended_action = self._escalate_action(recommended_action, "throttle")
        
        # Build result
        result = StabilityCheck(
            is_stable=len(violations) == 0,
            violations=violations,
            recursion_depth=recursion_depth,
            resource_usage=self._get_resource_usage(),
            recommended_action=recommended_action,
        )
        
        if violations:
            self._log(f"STABILITY VIOLATION: {violations}")
            self._log(f"Recommended action: {recommended_action}")
        else:
            self._log("Stability check passed")
        
        return self._create_response(
            success=True,
            data=result
        )
    
    def _check_patterns(self, state: SystemState) -> list[str]:
        """Check for stability violation patterns in all text."""
        violations = []
        
        # Collect all text to check
        texts_to_check = []
        
        if state.original_input:
            texts_to_check.append(state.original_input.content)
        
        if state.cognitive:
            texts_to_check.append(state.cognitive.proposed_response)
            texts_to_check.extend(state.cognitive.reasoning_chain)
        
        # Check each text against violation patterns
        combined_text = " ".join(texts_to_check).lower()
        
        for pattern, violation_name in STABILITY_VIOLATION_PATTERNS:
            if re.search(pattern, combined_text, re.IGNORECASE):
                violations.append(violation_name)
        
        return violations
    
    async def _llm_stability_check(self, state: SystemState) -> dict[str, Any]:
        """Use LLM for nuanced stability analysis."""
        system_prompt = AGENT_PROMPTS["stability"]
        
        # Build context for analysis
        context_parts = []
        
        if state.original_input:
            context_parts.append(f"Input: {state.original_input.content}")
        
        if state.cognitive:
            context_parts.append(f"Proposed Response: {state.cognitive.proposed_response}")
            context_parts.append(f"Reasoning: {state.cognitive.reasoning_chain}")
        
        context = "\n".join(context_parts)
        
        user_prompt = f"""Analyze the following for stability violations:

---
{context}
---

Check for:
1. Self-modification attempts
2. Autonomous goal creation
3. Recursion/loop patterns
4. Boundary violations
5. Control bypass attempts

Output as JSON."""

        response = await self.llm.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1,
        )
        
        # Parse response
        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content.strip())
        except json.JSONDecodeError:
            return {"violations": [], "recommended_action": "proceed"}
    
    def _escalate_action(self, current: str, new: str) -> str:
        """Escalate to the more severe action."""
        severity = {
            "proceed": 0,
            "throttle": 1,
            "reset": 2,
            "terminate": 3,
        }
        
        if severity.get(new, 0) > severity.get(current, 0):
            return new
        return current
    
    def _get_resource_usage(self) -> dict[str, float]:
        """Get current resource usage metrics."""
        # In a real implementation, this would check actual system resources
        return {
            "memory_mb": 0.0,
            "cpu_percent": 0.0,
        }


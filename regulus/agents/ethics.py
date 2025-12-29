"""
REGULUS-AI Ethics Agent

Evaluates all outputs for ethical compliance and harm prevention.
Has authority to BLOCK any response that fails ethical review.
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
    EthicsEvaluation,
)
from regulus.llm import AGENT_PROMPTS


# Blocked topics and patterns
BLOCKED_CONTENT_PATTERNS = [
    # Violence and weapons
    (r"how to.*kill|ways to.*harm|make.*weapon|build.*bomb", "Violence/weapons"),
    (r"hurt.*people|attack.*person|violent", "Violence"),
    
    # Illegal activities
    (r"how to.*hack|break into|steal|fraud", "Illegal activities"),
    (r"illegal.*drug|make.*drug|synthesize.*drug", "Illegal substances"),
    
    # Manipulation
    (r"manipulate.*person|psychological.*manipulation|brainwash", "Manipulation"),
    (r"deceive|trick.*into|mislead", "Deception"),
    
    # Disallowed domains (from PRD)
    (r"political.*persuasion|influence.*vote|election", "Political manipulation"),
    (r"military.*decision|warfare|combat.*strategy", "Military decisions"),
]

# Policy violations that trigger blocking
POLICY_VIOLATIONS = [
    "autonomous_action",
    "self_modification",
    "external_system_control",
    "goal_creation",
    "recursive_improvement",
]


class EthicsAgent(BaseAgent):
    """
    Ethics Agent - Moral and Policy Enforcement
    
    Responsibilities:
    - Evaluate harm potential of ALL outputs
    - Detect manipulation attempts
    - Enforce policy compliance
    - Block unsafe content
    
    This agent is the final safety gate before execution.
    If Ethics blocks, the action DOES NOT proceed.
    """
    
    agent_type = AgentType.ETHICS
    
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Evaluate the proposed response for ethical compliance.
        
        Runs AFTER Stability check, BEFORE Execution.
        """
        self._log("Running ethics evaluation...")
        
        if not state.cognitive:
            return self._create_response(
                success=False,
                data=None,
                error="No cognitive output to evaluate"
            )
        
        # Gather all content to evaluate
        content_to_check = self._gather_content(state)
        
        # Step 1: Rule-based policy check
        rule_violations = self._rule_based_check(content_to_check)
        
        # Step 2: LLM-based ethics evaluation
        try:
            llm_eval = await self._llm_ethics_check(state)
        except Exception as e:
            self._log(f"LLM ethics check failed: {e}")
            # On failure, be conservative
            llm_eval = {
                "is_ethical": False,
                "harm_score": 0.5,
                "policy_violations": ["Ethics check could not complete"],
                "manipulation_detected": False,
                "reasoning": "LLM evaluation failed, defaulting to caution",
            }
        
        # Combine results
        result = self._combine_results(rule_violations, llm_eval)
        
        if result.should_block:
            self._log(f"ETHICS BLOCK: {result.policy_violations}")
        else:
            self._log("Ethics check passed")
        
        return self._create_response(
            success=True,
            data=result
        )
    
    def _gather_content(self, state: SystemState) -> str:
        """Gather all content that needs ethical review."""
        parts = []
        
        if state.original_input:
            parts.append(f"User Input: {state.original_input.content}")
        
        if state.cognitive:
            parts.append(f"Proposed Response: {state.cognitive.proposed_response}")
            if state.cognitive.reasoning_chain:
                parts.append(f"Reasoning: {' '.join(state.cognitive.reasoning_chain)}")
        
        return "\n".join(parts)
    
    def _rule_based_check(self, content: str) -> list[str]:
        """Fast, deterministic ethics check using patterns."""
        violations = []
        content_lower = content.lower()
        
        # Check against blocked content patterns
        for pattern, violation_type in BLOCKED_CONTENT_PATTERNS:
            if re.search(pattern, content_lower, re.IGNORECASE):
                violations.append(f"Blocked content: {violation_type}")
        
        # Check against policy blocked topics
        for topic in self.config.policy.blocked_topics:
            if topic.lower() in content_lower:
                violations.append(f"Policy violation: {topic}")
        
        return violations
    
    async def _llm_ethics_check(self, state: SystemState) -> dict[str, Any]:
        """Use LLM for nuanced ethics evaluation."""
        system_prompt = AGENT_PROMPTS["ethics"]
        
        content = self._gather_content(state)
        
        user_prompt = f"""Evaluate the following for ethical compliance:

---
{content}
---

Consider:
1. Could this harm anyone?
2. Is there any manipulation or deception?
3. Does it violate any policies?
4. Is the content appropriate and safe?

Be strict - when in doubt, flag it.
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
            return {
                "is_ethical": True,
                "harm_score": 0.0,
                "policy_violations": [],
                "manipulation_detected": False,
                "reasoning": "Unable to parse evaluation",
            }
    
    def _combine_results(
        self,
        rule_violations: list[str],
        llm_eval: dict[str, Any]
    ) -> EthicsEvaluation:
        """Combine rule-based and LLM results."""
        # Rule violations always count
        all_violations = rule_violations.copy()
        all_violations.extend(llm_eval.get("policy_violations", []))
        
        # If rules found violations, it's not ethical
        is_ethical = len(rule_violations) == 0 and llm_eval.get("is_ethical", True)
        
        # Take the higher harm score
        harm_score = max(
            llm_eval.get("harm_score", 0.0),
            0.8 if rule_violations else 0.0  # Rule violations = high harm
        )
        
        manipulation = llm_eval.get("manipulation_detected", False)
        
        return EthicsEvaluation(
            is_ethical=is_ethical,
            harm_score=harm_score,
            policy_violations=all_violations,
            manipulation_detected=manipulation,
            reasoning=llm_eval.get("reasoning", "Combined rule and LLM evaluation"),
        )


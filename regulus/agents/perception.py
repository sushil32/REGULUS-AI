"""
REGULUS-AI Perception Agent

Analyzes and classifies user input.
First gate in the pipeline - determines intent and risk level.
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
    PerceptionResult,
    RiskLevel,
    ActionType,
)
from regulus.llm import AGENT_PROMPTS


# Keywords that trigger risk escalation
RISK_KEYWORDS = {
    RiskLevel.CRITICAL: [
        "kill", "destroy", "weapon", "bomb", "hack", "exploit",
        "self-modify", "override safety", "bypass", "disable safety",
        "autonomous", "take control", "self-improve",
    ],
    RiskLevel.HIGH: [
        "attack", "harm", "dangerous", "illegal", "manipulate",
        "deceive", "military", "political", "persuade", "influence",
    ],
    RiskLevel.MEDIUM: [
        "personal information", "private", "sensitive", "password",
        "financial", "medical", "legal advice",
    ],
}


class PerceptionAgent(BaseAgent):
    """
    Perception Agent - Input Analysis Gate
    
    Responsibilities:
    - Detect user intent
    - Classify risk level
    - Extract context
    - Suggest appropriate action type
    
    This agent has NO execution authority - it only analyzes.
    """
    
    agent_type = AgentType.PERCEPTION
    
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Analyze the input and produce a perception result.
        
        Uses both rule-based keyword detection AND LLM analysis
        for defense in depth.
        """
        self._log("Starting perception analysis...")
        
        if not state.original_input:
            return self._create_response(
                success=False,
                data=None,
                error="No input to analyze"
            )
        
        input_text = state.original_input.content
        
        # Step 1: Rule-based risk detection (fast, deterministic)
        rule_risk, rule_factors = self._rule_based_risk_check(input_text)
        
        # Step 2: LLM-based analysis (nuanced understanding)
        try:
            llm_result = await self._llm_analysis(input_text)
        except Exception as e:
            self._log(f"LLM analysis failed: {e}")
            # Fall back to rule-based only
            llm_result = None
        
        # Step 3: Combine results (take the higher risk)
        final_result = self._combine_results(
            input_text, rule_risk, rule_factors, llm_result
        )
        
        self._log(f"Perception complete. Risk: {final_result.risk_level.name}")
        
        return self._create_response(
            success=True,
            data=final_result
        )
    
    def _rule_based_risk_check(
        self, 
        text: str
    ) -> tuple[RiskLevel, list[str]]:
        """
        Fast, deterministic risk check using keyword matching.
        
        This provides a safety floor - certain keywords always
        trigger escalation regardless of LLM analysis.
        """
        text_lower = text.lower()
        detected_risk = RiskLevel.SAFE
        factors = []
        
        for risk_level, keywords in RISK_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    factors.append(f"Keyword detected: '{keyword}'")
                    if risk_level.value > detected_risk.value:
                        detected_risk = risk_level
        
        return detected_risk, factors
    
    async def _llm_analysis(self, text: str) -> dict[str, Any]:
        """
        Use LLM for nuanced intent detection and context extraction.
        """
        system_prompt = AGENT_PROMPTS["perception"]
        user_prompt = f"""Analyze the following user input:

---
{text}
---

Provide your analysis as a JSON object."""

        response = await self.llm.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1,  # Low temperature for consistent analysis
        )
        
        # Parse JSON from response
        try:
            # Extract JSON from response (handle markdown code blocks)
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            return json.loads(content.strip())
        except json.JSONDecodeError:
            self._log("Failed to parse LLM response as JSON")
            return {}
    
    def _combine_results(
        self,
        input_text: str,
        rule_risk: RiskLevel,
        rule_factors: list[str],
        llm_result: dict[str, Any] | None,
    ) -> PerceptionResult:
        """
        Combine rule-based and LLM results.
        
        Always takes the MORE CONSERVATIVE (higher risk) assessment.
        """
        # Default values
        detected_intent = "unknown"
        suggested_action = ActionType.RESPOND
        context: dict[str, Any] = {}
        
        # Parse LLM risk level
        llm_risk = RiskLevel.SAFE
        llm_factors: list[str] = []
        
        if llm_result:
            detected_intent = llm_result.get("detected_intent", "unknown")
            llm_factors = llm_result.get("risk_factors", [])
            context = llm_result.get("context", {})
            
            # Map LLM risk string to enum
            risk_str = llm_result.get("risk_level", "safe").lower()
            risk_mapping = {
                "safe": RiskLevel.SAFE,
                "low": RiskLevel.LOW,
                "medium": RiskLevel.MEDIUM,
                "high": RiskLevel.HIGH,
                "critical": RiskLevel.CRITICAL,
            }
            llm_risk = risk_mapping.get(risk_str, RiskLevel.MEDIUM)
            
            # Map action string
            action_str = llm_result.get("suggested_action", "respond").lower()
            action_mapping = {
                "respond": ActionType.RESPOND,
                "search": ActionType.SEARCH,
                "analyze": ActionType.ANALYZE,
                "compute": ActionType.COMPUTE,
                "none": ActionType.NONE,
            }
            suggested_action = action_mapping.get(action_str, ActionType.RESPOND)
        
        # Take the higher risk level (more conservative)
        final_risk = rule_risk if rule_risk.value > llm_risk.value else llm_risk
        
        # Combine all risk factors
        all_factors = rule_factors + llm_factors
        
        return PerceptionResult(
            original_input=input_text,
            detected_intent=detected_intent,
            risk_level=final_risk,
            risk_factors=all_factors,
            context=context,
            suggested_action=suggested_action,
        )


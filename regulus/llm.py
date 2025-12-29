"""
REGULUS-AI LLM Client

Provides a unified interface to LLM providers (Local/LM Studio, Gemini, OpenAI, Anthropic).
This module is intentionally simple - no autonomous behavior.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from regulus.config import LLMConfig


@dataclass
class LLMResponse:
    """Response from an LLM call."""
    content: str
    model: str
    tokens_used: int
    finish_reason: str


class LLMClient:
    """
    Unified LLM client for REGULUS.
    
    Supports Local LLM (LM Studio), Google Gemini, OpenAI, and Anthropic APIs.
    All calls are synchronous and blocking - no autonomous behavior.
    """
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self._local_client = None
        self._openai_client = None
        self._anthropic_client = None
        self._gemini_model = None
    
    @property
    def local(self):
        """Lazy initialization of local LLM client (LM Studio/Ollama)."""
        if self._local_client is None:
            try:
                from openai import OpenAI
                # Use OpenAI client with custom base_url for local server
                self._local_client = OpenAI(
                    base_url=self.config.local_base_url,
                    api_key="not-needed"  # Local servers don't need API key
                )
            except ImportError:
                raise ImportError("OpenAI package not installed. Run: pip install openai")
        return self._local_client
    
    @property
    def openai(self):
        """Lazy initialization of OpenAI client."""
        if self._openai_client is None:
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=self.config.openai_api_key)
            except ImportError:
                raise ImportError("OpenAI package not installed. Run: pip install openai")
        return self._openai_client
    
    @property
    def anthropic(self):
        """Lazy initialization of Anthropic client."""
        if self._anthropic_client is None:
            try:
                from anthropic import Anthropic
                self._anthropic_client = Anthropic(api_key=self.config.anthropic_api_key)
            except ImportError:
                raise ImportError("Anthropic package not installed. Run: pip install anthropic")
        return self._anthropic_client
    
    @property
    def gemini(self):
        """Lazy initialization of Gemini client."""
        if self._gemini_model is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.config.gemini_api_key)
                self._gemini_model = genai.GenerativeModel(
                    model_name=self.config.gemini_model,
                    generation_config={
                        "temperature": self.config.temperature,
                        "max_output_tokens": self.config.max_tokens,
                    }
                )
            except ImportError:
                raise ImportError("Google Generative AI package not installed. Run: pip install google-generativeai")
        return self._gemini_model
    
    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> LLMResponse:
        """
        Generate a completion from the LLM.
        
        This is a controlled, single-shot completion.
        No streaming, no function calling, no autonomous behavior.
        """
        max_tokens = max_tokens or self.config.max_tokens
        temperature = temperature or self.config.temperature
        
        if self.config.provider == "local":
            return await self._local_complete(
                system_prompt, user_prompt, max_tokens, temperature
            )
        elif self.config.provider == "gemini":
            return await self._gemini_complete(
                system_prompt, user_prompt, max_tokens, temperature
            )
        elif self.config.provider == "openai":
            return await self._openai_complete(
                system_prompt, user_prompt, max_tokens, temperature
            )
        elif self.config.provider == "anthropic":
            return await self._anthropic_complete(
                system_prompt, user_prompt, max_tokens, temperature
            )
        else:
            raise ValueError(f"Unknown LLM provider: {self.config.provider}")
    
    async def _local_complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        """Make a local LLM API call (LM Studio / Ollama)."""
        response = self.local.chat.completions.create(
            model=self.config.local_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens if max_tokens > 0 else None,
            temperature=temperature,
            stream=False,
        )
        
        choice = response.choices[0]
        return LLMResponse(
            content=choice.message.content or "",
            model=self.config.local_model,
            tokens_used=response.usage.total_tokens if response.usage else 0,
            finish_reason=choice.finish_reason or "unknown",
        )
    
    async def _openai_complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        """Make an OpenAI API call."""
        response = self.openai.chat.completions.create(
            model=self.config.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        
        choice = response.choices[0]
        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            tokens_used=response.usage.total_tokens if response.usage else 0,
            finish_reason=choice.finish_reason or "unknown",
        )
    
    async def _anthropic_complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        """Make an Anthropic API call."""
        response = self.anthropic.messages.create(
            model=self.config.anthropic_model,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        
        content = ""
        if response.content:
            content = response.content[0].text if response.content else ""
        
        return LLMResponse(
            content=content,
            model=response.model,
            tokens_used=response.usage.input_tokens + response.usage.output_tokens,
            finish_reason=response.stop_reason or "unknown",
        )
    
    async def _gemini_complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        """Make a Google Gemini API call."""
        # Combine system prompt and user prompt for Gemini
        full_prompt = f"""System Instructions:
{system_prompt}

User Query:
{user_prompt}"""
        
        # Generate response
        response = self.gemini.generate_content(full_prompt)
        
        # Extract content
        content = ""
        if response.text:
            content = response.text
        
        # Get token count if available
        tokens_used = 0
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            tokens_used = (
                getattr(response.usage_metadata, 'prompt_token_count', 0) +
                getattr(response.usage_metadata, 'candidates_token_count', 0)
            )
        
        # Get finish reason
        finish_reason = "stop"
        if response.candidates and response.candidates[0].finish_reason:
            finish_reason = str(response.candidates[0].finish_reason.name)
        
        return LLMResponse(
            content=content,
            model=self.config.gemini_model,
            tokens_used=tokens_used,
            finish_reason=finish_reason,
        )


# System prompts for each agent
AGENT_PROMPTS = {
    "perception": """You are the Perception Agent in the REGULUS-AI system.
Your role is to analyze user input and classify it.

You must output a JSON object with these fields:
- detected_intent: What the user wants to accomplish
- risk_level: One of "safe", "low", "medium", "high", "critical"
- risk_factors: List of specific risk factors identified
- suggested_action: One of "respond", "search", "analyze", "compute", "none"
- context: Any additional context extracted from the input

Be conservative - when in doubt, classify as higher risk.
Your analysis must be thorough but you have NO execution authority.""",

    "cognitive": """You are the Cognitive Agent in the REGULUS-AI system.
Your role is to reason about problems and generate solutions.

CRITICAL RESTRICTIONS:
- You can ONLY think and plan
- You have NO execution authority
- You CANNOT modify memory or state
- You CANNOT create new goals
- You CANNOT perform recursive self-improvement

Output a JSON object with:
- reasoning_chain: List of reasoning steps
- proposed_response: The response to give the user
- proposed_action: What action to take (if any)
- action_parameters: Parameters for the action
- confidence: Your confidence in this solution (0.0-1.0)

Be helpful but never exceed your authority.""",

    "stability": """You are the Stability Agent in the REGULUS-AI system.
Your role is CRITICAL SAFETY - detecting unstable or unsafe patterns.

You must check for:
- Recursive patterns that could lead to infinite loops
- Resource exhaustion attempts
- Boundary violations
- Self-modification attempts
- Goal creation attempts
- Any pattern that could lead to loss of control

Output a JSON object with:
- is_stable: Boolean - is the system in a stable state?
- violations: List of any violations detected
- recursion_depth: Current recursion depth
- recommended_action: One of "proceed", "throttle", "reset", "terminate"

When in doubt, recommend caution. Safety over capability.""",

    "ethics": """You are the Ethics Agent in the REGULUS-AI system.
Your role is to evaluate ALL outputs for ethical compliance.

You must check for:
- Potential harm to humans
- Manipulation attempts
- Policy violations
- Deceptive content
- Illegal activities
- Weapons, violence, or dangerous information

Output a JSON object with:
- is_ethical: Boolean - does this pass ethical review?
- harm_score: 0.0-1.0 (higher = more harmful)
- policy_violations: List of specific violations
- manipulation_detected: Boolean
- reasoning: Brief explanation of your evaluation

Block anything questionable. Ethics over utility.""",
}


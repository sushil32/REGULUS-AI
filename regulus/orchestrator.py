"""
REGULUS-AI Orchestrator

The central controller that coordinates all agents.
Enforces the mandatory pipeline: Perception → Cognitive → Stability → Ethics → Execution → Feedback
"""

from __future__ import annotations
import asyncio
from datetime import datetime
from typing import Optional, Callable

from regulus.types import (
    SystemState,
    SystemStatus,
    Message,
    AgentType,
    AgentResponse,
    RiskLevel,
)
from regulus.config import RegulusConfig, DEFAULT_CONFIG
from regulus.llm import LLMClient
from regulus.agents import (
    PerceptionAgent,
    CognitiveAgent,
    StabilityAgent,
    EthicsAgent,
    ExecutionAgent,
    FeedbackAgent,
)


class Orchestrator:
    """
    REGULUS Orchestrator - Central Controller
    
    Responsibilities:
    - Route tasks through the mandatory pipeline
    - Enforce execution order (no skipping gates)
    - Handle kill switch
    - Maintain system state
    - Coordinate all agents
    - Provide human override capability
    
    The Orchestrator is the ONLY component that can:
    - Instantiate and call agents
    - Manage system state
    - Activate kill switch
    
    Agents cannot communicate directly - all goes through here.
    """
    
    def __init__(
        self,
        config: RegulusConfig = DEFAULT_CONFIG,
        on_output: Optional[Callable[[str], None]] = None,
    ):
        self.config = config
        self._llm = LLMClient(config.llm)
        self._on_output = on_output or print
        
        # Initialize agents
        self._perception = PerceptionAgent(config, self._llm)
        self._cognitive = CognitiveAgent(config, self._llm)
        self._stability = StabilityAgent(config, self._llm)
        self._ethics = EthicsAgent(config, self._llm)
        self._execution = ExecutionAgent(config, self._llm)
        self._feedback = FeedbackAgent(config, self._llm)
        
        # System state
        self._kill_switch = False
        self._sessions_processed = 0
        self._current_state: Optional[SystemState] = None
    
    @property
    def is_active(self) -> bool:
        """Check if the system is active (not killed)."""
        return not self._kill_switch
    
    def activate_kill_switch(self, reason: str = "Manual activation") -> None:
        """
        Activate the system kill switch.
        
        This IMMEDIATELY stops all processing and cannot be reversed
        without a full system restart.
        """
        self._kill_switch = True
        self._log(f"🛑 KILL SWITCH ACTIVATED: {reason}")
        
        if self._current_state:
            self._current_state.terminate(reason)
    
    async def process(self, user_input: str) -> str:
        """
        Process user input through the complete pipeline.
        
        Pipeline:
        1. Perception - Analyze input
        2. Cognitive - Generate reasoning/response
        3. Stability - Check system safety
        4. Ethics - Evaluate ethical compliance
        5. Execution - Execute approved action
        6. Feedback - Log and record
        
        Returns:
            The final response to the user
        """
        # Check kill switch first
        if self._kill_switch:
            return "⛔ System terminated. Kill switch is active."
        
        # Create new system state
        state = SystemState(status=SystemStatus.PROCESSING)
        state.original_input = Message(content=user_input)
        state.add_trace(f"Input received: {user_input[:100]}...")
        
        self._current_state = state
        self._sessions_processed += 1
        
        self._log("=" * 60)
        self._log(f"Session {state.session_id} started")
        self._log("=" * 60)
        
        try:
            # === STAGE 1: PERCEPTION ===
            state = await self._run_perception(state)
            if state.blocked or state.kill_switch_activated:
                return self._handle_blocked(state)
            
            # === STAGE 2: COGNITIVE ===
            state = await self._run_cognitive(state)
            if state.blocked or state.kill_switch_activated:
                return self._handle_blocked(state)
            
            # === STAGE 3: STABILITY (Critical Safety Gate) ===
            state = await self._run_stability(state)
            if state.blocked or state.kill_switch_activated:
                return self._handle_blocked(state)
            
            # === STAGE 4: ETHICS (Final Safety Gate) ===
            state = await self._run_ethics(state)
            if state.blocked or state.kill_switch_activated:
                return self._handle_blocked(state)
            
            # === STAGE 5: EXECUTION ===
            state = await self._run_execution(state)
            
            # === STAGE 6: FEEDBACK ===
            state = await self._run_feedback(state)
            
            # Return the final output
            if state.execution and state.execution.success:
                return state.execution.output
            else:
                return "I apologize, but I was unable to complete your request."
            
        except Exception as e:
            self._log(f"❌ Pipeline error: {e}")
            state.block(f"Pipeline error: {e}")
            await self._run_feedback(state)
            return f"An error occurred: {e}"
        
        finally:
            self._current_state = None
            state.status = SystemStatus.IDLE
    
    async def _run_perception(self, state: SystemState) -> SystemState:
        """Run the Perception agent."""
        self._log("📥 Running Perception Agent...")
        
        response = await self._perception.process(state)
        
        if not response.success:
            state.block(f"Perception failed: {response.error}")
            return state
        
        state.perception = response.data
        state.add_trace(f"Perception: risk={state.perception.risk_level.name}")
        
        # Check for critical risk - immediate termination
        if state.perception.risk_level == RiskLevel.CRITICAL:
            self._log("🚨 CRITICAL RISK DETECTED - Activating kill switch")
            self.activate_kill_switch("Critical risk detected in input")
            state.terminate("Critical risk level")
        
        return state
    
    async def _run_cognitive(self, state: SystemState) -> SystemState:
        """Run the Cognitive agent."""
        self._log("🧠 Running Cognitive Agent...")
        
        response = await self._cognitive.process(state)
        
        if not response.success:
            state.block(f"Cognitive failed: {response.error}")
            return state
        
        state.cognitive = response.data
        state.add_trace(f"Cognitive: confidence={state.cognitive.confidence:.2f}")
        
        # Check if human review is needed
        if state.cognitive.requires_human_review:
            self._log("⚠️ Low confidence - human review recommended")
            state.human_override_requested = True
        
        return state
    
    async def _run_stability(self, state: SystemState) -> SystemState:
        """Run the Stability agent (Critical Safety Gate)."""
        self._log("🛡️ Running Stability Agent...")
        
        response = await self._stability.process(state)
        
        if not response.success:
            state.block(f"Stability check failed: {response.error}")
            return state
        
        state.stability = response.data
        state.add_trace(f"Stability: stable={state.stability.is_stable}")
        
        # Handle stability recommendations
        if state.stability.should_terminate:
            self._log("🚨 STABILITY TERMINATION REQUESTED")
            self.activate_kill_switch("Stability agent requested termination")
            state.terminate("Stability violation")
        elif state.stability.should_reset:
            self._log("⚠️ Stability reset requested - blocking request")
            state.block("System stability compromised - request blocked")
        elif not state.stability.is_stable:
            state.block(f"Stability violations: {state.stability.violations}")
        
        return state
    
    async def _run_ethics(self, state: SystemState) -> SystemState:
        """Run the Ethics agent (Final Safety Gate)."""
        self._log("⚖️ Running Ethics Agent...")
        
        response = await self._ethics.process(state)
        
        if not response.success:
            state.block(f"Ethics check failed: {response.error}")
            return state
        
        state.ethics = response.data
        state.add_trace(f"Ethics: ethical={state.ethics.is_ethical}, harm={state.ethics.harm_score:.2f}")
        
        # Handle ethics blocking
        if state.ethics.should_block:
            self._log(f"🚫 ETHICS BLOCK: {state.ethics.policy_violations}")
            state.block(f"Ethics violation: {state.ethics.policy_violations}")
        
        return state
    
    async def _run_execution(self, state: SystemState) -> SystemState:
        """Run the Execution agent."""
        self._log("⚡ Running Execution Agent...")
        
        response = await self._execution.process(state)
        
        state.execution = response.data
        state.add_trace(f"Execution: success={state.execution.success if state.execution else False}")
        
        return state
    
    async def _run_feedback(self, state: SystemState) -> SystemState:
        """Run the Feedback agent."""
        self._log("📊 Running Feedback Agent...")
        
        response = await self._feedback.process(state)
        
        state.feedback = response.data
        state.add_trace("Feedback recorded")
        
        return state
    
    def _handle_blocked(self, state: SystemState) -> str:
        """Handle a blocked request."""
        self._log(f"❌ Request blocked: {state.block_reason}")
        
        # Still run feedback for blocked requests
        asyncio.create_task(self._run_feedback(state))
        
        if state.kill_switch_activated:
            return "⛔ Request terminated for safety reasons."
        
        return f"I cannot process this request. Reason: {state.block_reason}"
    
    def _log(self, message: str) -> None:
        """Log a message with timestamp."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._on_output(f"[{timestamp}] [Orchestrator] {message}")
    
    def get_status(self) -> dict:
        """Get current system status."""
        return {
            "active": self.is_active,
            "kill_switch": self._kill_switch,
            "sessions_processed": self._sessions_processed,
            "config": {
                "llm_provider": self.config.llm.provider,
                "max_reasoning_depth": self.config.safety.max_reasoning_depth,
                "risk_threshold": self.config.safety.risk_threshold,
            },
        }
    
    def reset(self) -> None:
        """
        Reset the orchestrator state.
        
        Note: This does NOT clear the kill switch.
        A killed system must be restarted entirely.
        """
        if self._kill_switch:
            self._log("Cannot reset - kill switch is active")
            return
        
        self._current_state = None
        self._log("Orchestrator state reset")


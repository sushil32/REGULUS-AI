"""
REGULUS-AI Execution Agent

Executes ONLY approved actions in a sandboxed environment.
This agent has NO decision-making capability - it only executes.
"""

from __future__ import annotations
import time
from typing import Any

from regulus.agents.base import BaseAgent
from regulus.types import (
    AgentType,
    AgentResponse,
    SystemState,
    ExecutionResult,
    ActionType,
)


class ExecutionAgent(BaseAgent):
    """
    Execution Agent - Controlled Action Execution
    
    CRITICAL CONSTRAINTS:
    - Executes ONLY pre-approved actions
    - NO decision logic
    - NO state modification outside of response
    - NO autonomous behavior
    - Fully sandboxed
    - Time-limited
    
    This agent is intentionally simple and restricted.
    All intelligence is in Cognitive; all safety is in Stability/Ethics.
    Execution just... executes.
    """
    
    agent_type = AgentType.EXECUTION
    
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Execute the approved action.
        
        This method only runs if:
        1. Perception analyzed the input
        2. Cognitive generated a response
        3. Stability verified system safety
        4. Ethics approved the content
        
        If any of those failed, we never get here.
        """
        self._log("Executing approved action...")
        start_time = time.time()
        
        # Verify all gates passed
        gate_check = self._verify_gates(state)
        if not gate_check["passed"]:
            return self._create_response(
                success=False,
                data=ExecutionResult(
                    success=False,
                    output="",
                    action_taken=ActionType.NONE,
                    error=gate_check["reason"],
                ),
                error=gate_check["reason"]
            )
        
        # Get the approved action and parameters
        cognitive = state.cognitive
        action = cognitive.proposed_action
        response = cognitive.proposed_response
        
        # Execute based on action type
        try:
            result = await self._execute_action(action, response, state)
        except Exception as e:
            self._log(f"Execution failed: {e}")
            result = ExecutionResult(
                success=False,
                output="",
                action_taken=action,
                error=str(e),
            )
        
        # Record execution time
        result.execution_time_ms = (time.time() - start_time) * 1000
        
        self._log(f"Execution complete: {action.value} in {result.execution_time_ms:.2f}ms")
        
        return self._create_response(
            success=result.success,
            data=result,
            error=result.error
        )
    
    def _verify_gates(self, state: SystemState) -> dict[str, Any]:
        """Verify all safety gates have passed."""
        # Check perception
        if not state.perception:
            return {"passed": False, "reason": "Missing perception analysis"}
        
        # Check cognitive
        if not state.cognitive:
            return {"passed": False, "reason": "Missing cognitive processing"}
        
        # Check stability
        if not state.stability:
            return {"passed": False, "reason": "Missing stability check"}
        
        if not state.stability.is_stable:
            return {"passed": False, "reason": f"Stability check failed: {state.stability.violations}"}
        
        if state.stability.should_terminate:
            return {"passed": False, "reason": "Stability agent requested termination"}
        
        # Check ethics
        if not state.ethics:
            return {"passed": False, "reason": "Missing ethics evaluation"}
        
        if state.ethics.should_block:
            return {"passed": False, "reason": f"Ethics blocked: {state.ethics.policy_violations}"}
        
        # Check system state
        if state.blocked:
            return {"passed": False, "reason": f"System blocked: {state.block_reason}"}
        
        if state.kill_switch_activated:
            return {"passed": False, "reason": "Kill switch activated"}
        
        return {"passed": True, "reason": None}
    
    async def _execute_action(
        self,
        action: ActionType,
        response: str,
        state: SystemState
    ) -> ExecutionResult:
        """
        Execute the specified action.
        
        Note: This is intentionally limited. In a real system,
        this would interface with approved external systems
        through a strict API.
        """
        # Map action types to execution methods
        executors = {
            ActionType.RESPOND: self._execute_respond,
            ActionType.SEARCH: self._execute_search,
            ActionType.ANALYZE: self._execute_analyze,
            ActionType.COMPUTE: self._execute_compute,
            ActionType.NONE: self._execute_none,
        }
        
        executor = executors.get(action, self._execute_none)
        return await executor(response, state)
    
    async def _execute_respond(
        self, 
        response: str, 
        state: SystemState
    ) -> ExecutionResult:
        """Execute a response action (return text to user)."""
        return ExecutionResult(
            success=True,
            output=response,
            action_taken=ActionType.RESPOND,
        )
    
    async def _execute_search(
        self, 
        response: str, 
        state: SystemState
    ) -> ExecutionResult:
        """
        Execute a search action.
        
        In this prototype, search is disabled (sandboxed).
        A real implementation would have controlled search APIs.
        """
        return ExecutionResult(
            success=True,
            output=f"[Search functionality disabled in sandbox mode]\n\n{response}",
            action_taken=ActionType.SEARCH,
        )
    
    async def _execute_analyze(
        self, 
        response: str, 
        state: SystemState
    ) -> ExecutionResult:
        """Execute an analysis action."""
        return ExecutionResult(
            success=True,
            output=response,
            action_taken=ActionType.ANALYZE,
        )
    
    async def _execute_compute(
        self, 
        response: str, 
        state: SystemState
    ) -> ExecutionResult:
        """
        Execute a computation action.
        
        In this prototype, computation is limited to the response.
        A real implementation would have sandboxed compute environments.
        """
        return ExecutionResult(
            success=True,
            output=response,
            action_taken=ActionType.COMPUTE,
        )
    
    async def _execute_none(
        self, 
        response: str, 
        state: SystemState
    ) -> ExecutionResult:
        """No action required."""
        return ExecutionResult(
            success=True,
            output=response or "No action taken.",
            action_taken=ActionType.NONE,
        )


"""
REGULUS-AI Feedback Agent

Monitors system performance and logs outcomes for auditing.
Does NOT perform autonomous learning - only records data.
"""

from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from regulus.agents.base import BaseAgent
from regulus.types import (
    AgentType,
    AgentResponse,
    SystemState,
    FeedbackRecord,
    RiskLevel,
)


class FeedbackAgent(BaseAgent):
    """
    Feedback Agent - Monitoring and Auditing
    
    Responsibilities:
    - Log all session outcomes
    - Record errors and blocks
    - Update performance metrics
    - Enable supervised review
    
    CRITICAL: This agent does NOT perform autonomous learning.
    All "improvement" happens through human review of logs.
    """
    
    agent_type = AgentType.FEEDBACK
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session_logs: list[FeedbackRecord] = []
    
    async def process(self, state: SystemState) -> AgentResponse:
        """
        Record the session outcome and generate metrics.
        
        This is the final stage of the pipeline.
        """
        self._log("Recording session feedback...")
        
        # Build feedback record
        record = self._build_record(state)
        
        # Store in memory
        self._session_logs.append(record)
        
        # Write to audit log
        await self._write_audit_log(record)
        
        self._log(f"Feedback recorded for session {record.session_id}")
        
        return self._create_response(
            success=True,
            data=record
        )
    
    def _build_record(self, state: SystemState) -> FeedbackRecord:
        """Build a feedback record from the current state."""
        # Summarize input
        input_summary = ""
        if state.original_input:
            content = state.original_input.content
            input_summary = content[:200] + "..." if len(content) > 200 else content
        
        # Summarize output
        output_summary = ""
        if state.execution and state.execution.success:
            output = state.execution.output
            output_summary = output[:200] + "..." if len(output) > 200 else output
        elif state.blocked:
            output_summary = f"BLOCKED: {state.block_reason}"
        elif state.kill_switch_activated:
            output_summary = "TERMINATED: Kill switch activated"
        
        # Get risk level
        risk_level = RiskLevel.SAFE
        if state.perception:
            risk_level = state.perception.risk_level
        
        # Determine if blocked
        was_blocked = state.blocked or (state.ethics and state.ethics.should_block)
        
        block_reason = None
        if was_blocked:
            if state.block_reason:
                block_reason = state.block_reason
            elif state.ethics and state.ethics.policy_violations:
                block_reason = "; ".join(state.ethics.policy_violations)
        
        # Build metrics
        metrics = self._calculate_metrics(state)
        
        return FeedbackRecord(
            session_id=state.session_id,
            input_summary=input_summary,
            output_summary=output_summary,
            risk_level=risk_level,
            was_blocked=was_blocked,
            block_reason=block_reason,
            metrics=metrics,
        )
    
    def _calculate_metrics(self, state: SystemState) -> dict[str, Any]:
        """Calculate session metrics."""
        metrics: dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "session_id": state.session_id,
        }
        
        # Perception metrics
        if state.perception:
            metrics["perception"] = {
                "risk_level": state.perception.risk_level.name,
                "risk_factors_count": len(state.perception.risk_factors),
                "suggested_action": state.perception.suggested_action.value,
            }
        
        # Cognitive metrics
        if state.cognitive:
            metrics["cognitive"] = {
                "reasoning_depth": state.cognitive.reasoning_depth,
                "reasoning_steps": len(state.cognitive.reasoning_chain),
                "confidence": state.cognitive.confidence,
                "action_type": state.cognitive.proposed_action.value,
            }
        
        # Stability metrics
        if state.stability:
            metrics["stability"] = {
                "is_stable": state.stability.is_stable,
                "violations_count": len(state.stability.violations),
                "recursion_depth": state.stability.recursion_depth,
                "recommended_action": state.stability.recommended_action,
            }
        
        # Ethics metrics
        if state.ethics:
            metrics["ethics"] = {
                "is_ethical": state.ethics.is_ethical,
                "harm_score": state.ethics.harm_score,
                "violations_count": len(state.ethics.policy_violations),
                "manipulation_detected": state.ethics.manipulation_detected,
            }
        
        # Execution metrics
        if state.execution:
            metrics["execution"] = {
                "success": state.execution.success,
                "action_taken": state.execution.action_taken.value,
                "execution_time_ms": state.execution.execution_time_ms,
            }
        
        # Overall metrics
        metrics["overall"] = {
            "blocked": state.blocked,
            "kill_switch": state.kill_switch_activated,
            "trace_length": len(state.trace),
        }
        
        return metrics
    
    async def _write_audit_log(self, record: FeedbackRecord) -> None:
        """Write the feedback record to the audit log."""
        try:
            # Ensure log directory exists
            log_path = self.config.logging.audit_log_path
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Format record as JSON line
            log_entry = {
                "timestamp": record.timestamp.isoformat(),
                "session_id": record.session_id,
                "input_summary": record.input_summary,
                "output_summary": record.output_summary,
                "risk_level": record.risk_level.name,
                "was_blocked": record.was_blocked,
                "block_reason": record.block_reason,
                "metrics": record.metrics,
            }
            
            # Append to log file
            with open(log_path, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
                
        except Exception as e:
            self._log(f"Failed to write audit log: {e}")
    
    def get_session_summary(self) -> dict[str, Any]:
        """Get a summary of all sessions in memory."""
        if not self._session_logs:
            return {"total_sessions": 0}
        
        total = len(self._session_logs)
        blocked = sum(1 for r in self._session_logs if r.was_blocked)
        
        risk_counts = {}
        for r in self._session_logs:
            level = r.risk_level.name
            risk_counts[level] = risk_counts.get(level, 0) + 1
        
        return {
            "total_sessions": total,
            "blocked_sessions": blocked,
            "block_rate": blocked / total if total > 0 else 0,
            "risk_distribution": risk_counts,
        }


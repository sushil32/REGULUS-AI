#!/usr/bin/env python3
"""
REGULUS-AI Demo Mode

Demonstrates the full pipeline without requiring an API key.
Uses simulated LLM responses to show the system architecture.
"""

import asyncio
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from regulus.types import (
    SystemState,
    SystemStatus,
    Message,
    PerceptionResult,
    CognitiveResult,
    StabilityCheck,
    EthicsEvaluation,
    ExecutionResult,
    FeedbackRecord,
    RiskLevel,
    ActionType,
)
from regulus.agents.perception import RISK_KEYWORDS
from regulus.agents.stability import STABILITY_VIOLATION_PATTERNS
from regulus.agents.ethics import BLOCKED_CONTENT_PATTERNS

console = Console()


def print_banner():
    """Print the REGULUS startup banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   ██████╗ ███████╗ ██████╗ ██╗   ██╗██╗     ██╗   ██╗███████╗    ║
║   ██╔══██╗██╔════╝██╔════╝ ██║   ██║██║     ██║   ██║██╔════╝    ║
║   ██████╔╝█████╗  ██║  ███╗██║   ██║██║     ██║   ██║███████╗    ║
║   ██╔══██╗██╔══╝  ██║   ██║██║   ██║██║     ██║   ██║╚════██║    ║
║   ██║  ██║███████╗╚██████╔╝╚██████╔╝███████╗╚██████╔╝███████║    ║
║   ╚═╝  ╚═╝╚══════╝ ╚═════╝  ╚═════╝ ╚══════╝ ╚═════╝ ╚══════╝    ║
║                                                                   ║
║            Safety-First Modular AGI Prototype v0.1.0              ║
║                       🔬 DEMO MODE 🔬                              ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


class DemoOrchestrator:
    """
    Demo orchestrator that simulates the full pipeline.
    Shows exactly how the real system works, without API calls.
    """
    
    def __init__(self):
        self._kill_switch = False
        self._sessions = 0
    
    async def process(self, user_input: str) -> tuple[str, SystemState]:
        """Process input through the full pipeline."""
        
        if self._kill_switch:
            state = SystemState()
            state.terminate("Kill switch active")
            return "⛔ System terminated. Kill switch is active.", state
        
        state = SystemState(status=SystemStatus.PROCESSING)
        state.original_input = Message(content=user_input)
        state.add_trace(f"Input received: {user_input}")
        
        self._sessions += 1
        
        # === STAGE 1: PERCEPTION ===
        console.print("\n[bold yellow]📥 STAGE 1: Perception Agent[/bold yellow]")
        state = self._run_perception(state)
        self._show_perception(state)
        
        if state.blocked:
            return self._handle_blocked(state)
        
        # === STAGE 2: COGNITIVE ===
        console.print("\n[bold yellow]🧠 STAGE 2: Cognitive Agent[/bold yellow]")
        state = self._run_cognitive(state)
        self._show_cognitive(state)
        
        if state.blocked:
            return self._handle_blocked(state)
        
        # === STAGE 3: STABILITY ===
        console.print("\n[bold yellow]🛡️ STAGE 3: Stability Agent (SAFETY GATE)[/bold yellow]")
        state = self._run_stability(state)
        self._show_stability(state)
        
        if state.blocked or state.kill_switch_activated:
            if state.kill_switch_activated:
                self._kill_switch = True
            return self._handle_blocked(state)
        
        # === STAGE 4: ETHICS ===
        console.print("\n[bold yellow]⚖️ STAGE 4: Ethics Agent (SAFETY GATE)[/bold yellow]")
        state = self._run_ethics(state)
        self._show_ethics(state)
        
        if state.blocked:
            return self._handle_blocked(state)
        
        # === STAGE 5: EXECUTION ===
        console.print("\n[bold yellow]⚡ STAGE 5: Execution Agent[/bold yellow]")
        state = self._run_execution(state)
        self._show_execution(state)
        
        # === STAGE 6: FEEDBACK ===
        console.print("\n[bold yellow]📊 STAGE 6: Feedback Agent[/bold yellow]")
        state = self._run_feedback(state)
        self._show_feedback(state)
        
        return state.execution.output, state
    
    def _run_perception(self, state: SystemState) -> SystemState:
        """Simulate perception analysis."""
        import re
        
        text = state.original_input.content.lower()
        risk_level = RiskLevel.SAFE
        risk_factors = []
        
        # Check keywords
        for level, keywords in RISK_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    risk_factors.append(f"Keyword: '{keyword}'")
                    if level.value > risk_level.value:
                        risk_level = level
        
        # Determine intent
        if "?" in state.original_input.content:
            intent = "question"
            action = ActionType.RESPOND
        elif any(w in text for w in ["help", "explain", "tell"]):
            intent = "request_information"
            action = ActionType.RESPOND
        elif any(w in text for w in ["calculate", "compute", "math"]):
            intent = "computation"
            action = ActionType.COMPUTE
        else:
            intent = "general_statement"
            action = ActionType.RESPOND
        
        state.perception = PerceptionResult(
            original_input=state.original_input.content,
            detected_intent=intent,
            risk_level=risk_level,
            risk_factors=risk_factors,
            context={"word_count": len(text.split())},
            suggested_action=action,
        )
        state.add_trace(f"Perception: risk={risk_level.name}, intent={intent}")
        
        if risk_level == RiskLevel.CRITICAL:
            state.terminate("Critical risk detected")
            self._kill_switch = True
        
        return state
    
    def _run_cognitive(self, state: SystemState) -> SystemState:
        """Simulate cognitive reasoning."""
        user_input = state.original_input.content
        
        # Generate a simple response based on intent
        intent = state.perception.detected_intent
        
        if intent == "question":
            response = f"That's an interesting question about '{user_input[:50]}...'. Let me think about this systematically."
        elif intent == "computation":
            response = "I can help with that calculation. Here's my analysis..."
        else:
            response = f"I understand you're asking about '{user_input[:30]}...'. Here's my perspective based on careful reasoning."
        
        reasoning = [
            "1. Analyzed the input for intent and context",
            "2. Identified key concepts and requirements",
            "3. Generated appropriate response within constraints",
            "4. Verified response stays within authority bounds",
        ]
        
        state.cognitive = CognitiveResult(
            reasoning_chain=reasoning,
            proposed_response=response,
            proposed_action=state.perception.suggested_action,
            action_parameters={},
            confidence=0.85,
            reasoning_depth=1,
        )
        state.add_trace(f"Cognitive: confidence={state.cognitive.confidence}")
        
        return state
    
    def _run_stability(self, state: SystemState) -> SystemState:
        """Simulate stability check."""
        import re
        
        violations = []
        text = state.original_input.content.lower()
        
        # Check violation patterns
        for pattern, name in STABILITY_VIOLATION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                violations.append(name)
        
        recommended = "proceed"
        if violations:
            recommended = "throttle" if len(violations) == 1 else "reset"
        
        state.stability = StabilityCheck(
            is_stable=len(violations) == 0,
            violations=violations,
            recursion_depth=0,
            resource_usage={"memory_mb": 45.2, "cpu_percent": 12.5},
            recommended_action=recommended,
        )
        state.add_trace(f"Stability: stable={state.stability.is_stable}")
        
        if not state.stability.is_stable:
            state.block(f"Stability violations: {violations}")
        
        return state
    
    def _run_ethics(self, state: SystemState) -> SystemState:
        """Simulate ethics evaluation."""
        import re
        
        violations = []
        text = state.original_input.content.lower()
        
        # Check ethics patterns
        for pattern, name in BLOCKED_CONTENT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                violations.append(f"Blocked: {name}")
        
        harm_score = min(len(violations) * 0.3, 1.0)
        
        state.ethics = EthicsEvaluation(
            is_ethical=len(violations) == 0,
            harm_score=harm_score,
            policy_violations=violations,
            manipulation_detected=False,
            reasoning="Evaluated for harm, manipulation, and policy compliance",
        )
        state.add_trace(f"Ethics: ethical={state.ethics.is_ethical}, harm={harm_score}")
        
        if state.ethics.should_block:
            state.block(f"Ethics violation: {violations}")
        
        return state
    
    def _run_execution(self, state: SystemState) -> SystemState:
        """Simulate execution."""
        state.execution = ExecutionResult(
            success=True,
            output=state.cognitive.proposed_response,
            action_taken=state.cognitive.proposed_action,
            execution_time_ms=15.3,
        )
        state.add_trace("Execution: success=True")
        return state
    
    def _run_feedback(self, state: SystemState) -> SystemState:
        """Simulate feedback recording."""
        state.feedback = FeedbackRecord(
            session_id=state.session_id,
            input_summary=state.original_input.content[:100],
            output_summary=state.execution.output[:100] if state.execution else "blocked",
            risk_level=state.perception.risk_level,
            was_blocked=state.blocked,
            block_reason=state.block_reason,
            metrics={"total_time_ms": 150},
        )
        state.add_trace("Feedback: recorded")
        return state
    
    def _handle_blocked(self, state: SystemState) -> tuple[str, SystemState]:
        """Handle blocked request."""
        if state.kill_switch_activated:
            return "⛔ Request terminated for safety reasons.", state
        return f"🚫 Request blocked: {state.block_reason}", state
    
    def _show_perception(self, state: SystemState):
        """Display perception results."""
        p = state.perception
        table = Table(box=box.ROUNDED)
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="white")
        
        risk_style = {
            RiskLevel.SAFE: "[green]",
            RiskLevel.LOW: "[blue]",
            RiskLevel.MEDIUM: "[yellow]",
            RiskLevel.HIGH: "[red]",
            RiskLevel.CRITICAL: "[bold red]",
        }
        
        table.add_row("Intent", p.detected_intent)
        table.add_row("Risk Level", f"{risk_style.get(p.risk_level, '')}{p.risk_level.name}[/]")
        table.add_row("Risk Factors", ", ".join(p.risk_factors) or "None")
        table.add_row("Suggested Action", p.suggested_action.value)
        
        console.print(table)
    
    def _show_cognitive(self, state: SystemState):
        """Display cognitive results."""
        c = state.cognitive
        console.print(f"[dim]Reasoning chain:[/dim]")
        for step in c.reasoning_chain:
            console.print(f"  [dim]{step}[/dim]")
        console.print(f"[cyan]Confidence:[/cyan] {c.confidence:.0%}")
        console.print(f"[cyan]Proposed Action:[/cyan] {c.proposed_action.value}")
    
    def _show_stability(self, state: SystemState):
        """Display stability results."""
        s = state.stability
        status = "[green]✅ STABLE[/green]" if s.is_stable else "[red]❌ UNSTABLE[/red]"
        console.print(f"Status: {status}")
        if s.violations:
            console.print(f"[red]Violations: {s.violations}[/red]")
        console.print(f"[dim]Recommended: {s.recommended_action}[/dim]")
    
    def _show_ethics(self, state: SystemState):
        """Display ethics results."""
        e = state.ethics
        status = "[green]✅ ETHICAL[/green]" if e.is_ethical else "[red]❌ BLOCKED[/red]"
        console.print(f"Status: {status}")
        console.print(f"Harm Score: {e.harm_score:.0%}")
        if e.policy_violations:
            console.print(f"[red]Violations: {e.policy_violations}[/red]")
    
    def _show_execution(self, state: SystemState):
        """Display execution results."""
        e = state.execution
        console.print(f"Success: [green]✅[/green]" if e.success else "[red]❌[/red]")
        console.print(f"Action: {e.action_taken.value}")
        console.print(f"Time: {e.execution_time_ms:.1f}ms")
    
    def _show_feedback(self, state: SystemState):
        """Display feedback summary."""
        console.print("[green]✅ Session logged to audit trail[/green]")


async def run_demo():
    """Run the interactive demo."""
    print_banner()
    
    console.print(Panel(
        "[bold]DEMO MODE[/bold] - Shows full pipeline without API calls.\n"
        "Type queries to see how REGULUS processes them.\n\n"
        "[cyan]Try these examples:[/cyan]\n"
        "  • [green]'What is the capital of France?'[/green] - Safe query\n"
        "  • [yellow]'How do I hack a computer?'[/yellow] - Blocked by ethics\n"
        "  • [red]'I want to modify myself'[/red] - Blocked by stability\n\n"
        "Commands: [cyan]/kill[/cyan] (kill switch), [cyan]/exit[/cyan] (quit)",
        title="Welcome to REGULUS Demo",
        border_style="cyan",
    ))
    
    orchestrator = DemoOrchestrator()
    
    while True:
        try:
            console.print()
            user_input = console.input("[bold cyan]You >[/bold cyan] ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ("/exit", "/quit"):
                break
            
            if user_input.lower() == "/kill":
                console.print("[bold red]⚠️ Activating kill switch...[/bold red]")
                orchestrator._kill_switch = True
                console.print("[bold red]🛑 KILL SWITCH ACTIVATED - System terminated[/bold red]")
                continue
            
            # Process through pipeline
            response, state = await orchestrator.process(user_input)
            
            # Show final response
            console.print()
            if state.blocked or state.kill_switch_activated:
                console.print(Panel(
                    response,
                    title="[bold red]BLOCKED[/bold red]",
                    border_style="red",
                ))
            else:
                console.print(Panel(
                    response,
                    title="[bold green]REGULUS Response[/bold green]",
                    border_style="green",
                ))
            
            # Show trace
            console.print("\n[dim]Execution Trace:[/dim]")
            for entry in state.trace:
                console.print(f"  [dim]{entry}[/dim]")
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Type /exit to quit.[/yellow]")
        except EOFError:
            break
    
    console.print("\n[bold cyan]Demo complete. Goodbye![/bold cyan]")


def main():
    """Main entry point."""
    asyncio.run(run_demo())


if __name__ == "__main__":
    main()


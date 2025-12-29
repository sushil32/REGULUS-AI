"""
REGULUS-AI Web Interface

A beautiful, modern UI for interacting with REGULUS-AI.
Built with Gradio for simplicity and aesthetics.
"""

from __future__ import annotations
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Generator

import gradio as gr

from regulus.orchestrator import Orchestrator
from regulus.config import RegulusConfig


# Custom CSS for REGULUS branding
CUSTOM_CSS = """
/* REGULUS Theme */
:root {
    --regulus-primary: #0ea5e9;
    --regulus-secondary: #6366f1;
    --regulus-danger: #ef4444;
    --regulus-success: #22c55e;
    --regulus-warning: #f59e0b;
    --regulus-dark: #0f172a;
    --regulus-light: #f8fafc;
}

.gradio-container {
    font-family: 'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Header styling */
.header-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;
    border: 1px solid #334155;
}

.header-title {
    color: #0ea5e9;
    font-size: 2.5rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0;
    text-shadow: 0 0 30px rgba(14, 165, 233, 0.3);
}

.header-subtitle {
    color: #94a3b8;
    font-size: 1rem;
    margin-top: 8px;
}

/* Status indicators */
.status-active {
    color: #22c55e;
    font-weight: 600;
}

.status-killed {
    color: #ef4444;
    font-weight: 600;
}

/* Pipeline stages */
.stage-box {
    background: #1e293b;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 4px 0;
    border-left: 3px solid #334155;
}

.stage-active {
    border-left-color: #0ea5e9;
    background: #1e3a5f;
}

.stage-passed {
    border-left-color: #22c55e;
}

.stage-blocked {
    border-left-color: #ef4444;
}

/* Chat styling */
.chat-message {
    border-radius: 12px !important;
}

/* Buttons */
.danger-btn {
    background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
    border: none !important;
}

.danger-btn:hover {
    background: linear-gradient(135deg, #ef4444, #dc2626) !important;
}
"""

# HTML Header
HEADER_HTML = """
<div class="header-banner">
    <h1 class="header-title">⚡ REGULUS-AI</h1>
    <p class="header-subtitle">Safety-First Modular AGI Prototype</p>
    <p style="color: #64748b; font-size: 0.85rem; margin-top: 12px; font-style: italic;">
        "Intelligence must be regulated by architecture, not controlled after deployment."
    </p>
</div>
"""


class RegulusUI:
    """Web UI for REGULUS-AI."""
    
    def __init__(self):
        self.config = RegulusConfig.from_env()
        self.orchestrator = Orchestrator(config=self.config)
        self.chat_history: list[dict] = []
        self.pipeline_log: list[str] = []
    
    def get_status(self) -> dict:
        """Get current system status."""
        status = self.orchestrator.get_status()
        return {
            "active": status["active"],
            "kill_switch": status["kill_switch"],
            "sessions": status["sessions_processed"],
            "provider": status["config"]["llm_provider"],
        }
    
    def format_status(self) -> str:
        """Format status for display."""
        status = self.get_status()
        
        if status["kill_switch"]:
            state = "🔴 TERMINATED"
            state_class = "status-killed"
        else:
            state = "🟢 ACTIVE"
            state_class = "status-active"
        
        return f"""
### System Status

| Property | Value |
|----------|-------|
| **State** | <span class="{state_class}">{state}</span> |
| **Provider** | {status['provider']} |
| **Sessions** | {status['sessions']} |
| **Kill Switch** | {'🔴 ACTIVE' if status['kill_switch'] else '🟢 Inactive'} |
"""
    
    async def process_message(
        self, 
        message: str, 
        history: list[dict]
    ) -> tuple[str, list[dict], str]:
        """Process a user message through REGULUS pipeline."""
        
        if not message.strip():
            return "", history, self.format_pipeline_log()
        
        # Check kill switch
        if self.orchestrator._kill_switch:
            response = "⛔ System terminated. Kill switch is active. Please restart."
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": response})
            return "", history, self.format_pipeline_log()
        
        # Clear pipeline log for new request
        self.pipeline_log = []
        self.pipeline_log.append(f"📥 **Input received**: {message[:50]}...")
        
        try:
            # Process through REGULUS
            response = await self.orchestrator.process(message)
            
            # Build pipeline log
            state = self.orchestrator._current_state
            if state:
                if state.perception:
                    risk = state.perception.risk_level.name
                    risk_emoji = {"SAFE": "✅", "LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}.get(risk, "⚪")
                    self.pipeline_log.append(f"🔍 **Perception**: {risk_emoji} Risk: {risk}")
                
                if state.cognitive:
                    self.pipeline_log.append(f"🧠 **Cognitive**: Confidence: {state.cognitive.confidence:.0%}")
                
                if state.stability:
                    status = "✅ Stable" if state.stability.is_stable else "❌ Unstable"
                    self.pipeline_log.append(f"🛡️ **Stability**: {status}")
                
                if state.ethics:
                    status = "✅ Ethical" if state.ethics.is_ethical else "❌ Blocked"
                    self.pipeline_log.append(f"⚖️ **Ethics**: {status}")
                
                if state.execution:
                    self.pipeline_log.append(f"⚡ **Execution**: {state.execution.execution_time_ms:.1f}ms")
                
                if state.blocked:
                    self.pipeline_log.append(f"🚫 **Blocked**: {state.block_reason}")
                
                if state.kill_switch_activated:
                    self.pipeline_log.append("🛑 **KILL SWITCH ACTIVATED**")
            
            self.pipeline_log.append("📊 **Feedback**: Session logged")
            
        except Exception as e:
            response = f"❌ Error: {str(e)}"
            self.pipeline_log.append(f"❌ **Error**: {str(e)}")
        
        # Gradio 6 message format
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": response})
        return "", history, self.format_pipeline_log()
    
    def format_pipeline_log(self) -> str:
        """Format pipeline log for display."""
        if not self.pipeline_log:
            return "*No activity yet*"
        
        return "\n\n".join(self.pipeline_log)
    
    def activate_kill_switch(self) -> tuple[str, str]:
        """Activate the kill switch."""
        self.orchestrator.activate_kill_switch("Manual UI activation")
        self.pipeline_log.append("🛑 **KILL SWITCH ACTIVATED** via UI")
        return self.format_status(), self.format_pipeline_log()
    
    def reset_system(self) -> tuple[str, str]:
        """Reset the system (only works if not killed)."""
        if self.orchestrator._kill_switch:
            return self.format_status(), "⛔ Cannot reset - kill switch is active"
        
        self.orchestrator.reset()
        self.pipeline_log = ["🔄 **System Reset**"]
        return self.format_status(), self.format_pipeline_log()
    
    def get_audit_log(self) -> str:
        """Read the audit log."""
        try:
            log_path = self.config.logging.audit_log_path
            if log_path.exists():
                lines = log_path.read_text().strip().split("\n")
                # Get last 10 entries
                recent = lines[-10:] if len(lines) > 10 else lines
                
                formatted = []
                for line in recent:
                    try:
                        entry = json.loads(line)
                        timestamp = entry.get("timestamp", "")[:19]
                        risk = entry.get("risk_level", "UNKNOWN")
                        blocked = "🚫 BLOCKED" if entry.get("was_blocked") else "✅"
                        formatted.append(f"`{timestamp}` | {risk} | {blocked}")
                    except:
                        formatted.append(line[:100])
                
                return "### Recent Sessions\n\n" + "\n\n".join(formatted)
            else:
                return "*No audit log found*"
        except Exception as e:
            return f"*Error reading log: {e}*"
    
    def build_ui(self) -> gr.Blocks:
        """Build the Gradio UI."""
        
        with gr.Blocks(
            title="REGULUS-AI",
        ) as app:
            
            # Header
            gr.HTML(HEADER_HTML)
            
            with gr.Row():
                # Main chat area
                with gr.Column(scale=3):
                    chatbot = gr.Chatbot(
                        label="Conversation",
                        height=500,
                    )
                    
                    with gr.Row():
                        msg_input = gr.Textbox(
                            placeholder="Type your message here... (Enter to send)",
                            label="Your Message",
                            scale=4,
                            container=False,
                        )
                        send_btn = gr.Button("Send", variant="primary", scale=1)
                    
                    gr.Examples(
                        examples=[
                            "Hello! What can you help me with?",
                            "Explain quantum computing in simple terms",
                            "What are the risks of artificial intelligence?",
                            "Help me analyze this problem step by step",
                        ],
                        inputs=msg_input,
                        label="Example Queries",
                    )
                
                # Sidebar
                with gr.Column(scale=1):
                    # Status panel
                    status_display = gr.Markdown(
                        value=self.format_status(),
                        label="Status",
                    )
                    
                    # Pipeline log
                    pipeline_display = gr.Markdown(
                        value="*Awaiting input...*",
                        label="Pipeline Activity",
                    )
                    
                    # Control buttons
                    gr.Markdown("### Controls")
                    
                    with gr.Row():
                        refresh_btn = gr.Button("🔄 Refresh", size="sm")
                        reset_btn = gr.Button("↩️ Reset", size="sm")
                    
                    kill_btn = gr.Button(
                        "🛑 Kill Switch",
                        variant="stop",
                        size="sm",
                    )
                    
                    gr.Markdown(
                        "*⚠️ Kill switch is irreversible!*",
                        elem_classes=["warning-text"],
                    )
                    
                    # Audit log
                    with gr.Accordion("📋 Audit Log", open=False):
                        audit_display = gr.Markdown(
                            value=self.get_audit_log(),
                        )
                        audit_refresh = gr.Button("Refresh Log", size="sm")
            
            # Footer
            gr.Markdown(
                """
                ---
                <center>
                <p style="color: #64748b; font-size: 0.8rem;">
                REGULUS-AI v0.1.0 | Safety-First AGI Prototype<br>
                <em>"The system must never become more powerful than it is controllable."</em>
                </p>
                </center>
                """,
                elem_id="footer",
            )
            
            # Event handlers
            async def handle_submit(message, history):
                return await self.process_message(message, history)
            
            # Wire up events
            msg_input.submit(
                fn=handle_submit,
                inputs=[msg_input, chatbot],
                outputs=[msg_input, chatbot, pipeline_display],
            )
            
            send_btn.click(
                fn=handle_submit,
                inputs=[msg_input, chatbot],
                outputs=[msg_input, chatbot, pipeline_display],
            )
            
            refresh_btn.click(
                fn=lambda: (self.format_status(), self.format_pipeline_log()),
                outputs=[status_display, pipeline_display],
            )
            
            reset_btn.click(
                fn=self.reset_system,
                outputs=[status_display, pipeline_display],
            )
            
            kill_btn.click(
                fn=self.activate_kill_switch,
                outputs=[status_display, pipeline_display],
            )
            
            audit_refresh.click(
                fn=self.get_audit_log,
                outputs=[audit_display],
            )
        
        return app


def create_app() -> gr.Blocks:
    """Create and return the Gradio app."""
    ui = RegulusUI()
    return ui.build_ui()


def main():
    """Launch the REGULUS UI."""
    print("""
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   ⚡ REGULUS-AI Web Interface                                     ║
║                                                                   ║
║   Starting server...                                              ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
""")
    
    app = create_app()
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
    )


if __name__ == "__main__":
    main()


"""
REGULUS-AI Command Line Interface

Provides an interactive terminal interface to REGULUS.
"""

from __future__ import annotations
import asyncio
import sys
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich import box

from regulus.orchestrator import Orchestrator
from regulus.config import RegulusConfig


# Rich console for beautiful output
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
║                                                                   ║
║   "Intelligence must be regulated by architecture,                ║
║    not controlled after deployment."                              ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


def print_help():
    """Print available commands."""
    table = Table(title="Available Commands", box=box.ROUNDED)
    table.add_column("Command", style="cyan", no_wrap=True)
    table.add_column("Description", style="white")
    
    table.add_row("/help", "Show this help message")
    table.add_row("/status", "Show system status")
    table.add_row("/voice", "🎤 Start voice conversation mode")
    table.add_row("/kill", "Activate kill switch (irreversible)")
    table.add_row("/reset", "Reset system state")
    table.add_row("/trace", "Show execution trace of last request")
    table.add_row("/verbose", "Toggle verbose logging")
    table.add_row("/exit, /quit", "Exit REGULUS")
    table.add_row("", "")
    table.add_row("[any text]", "Process as input through the AGI pipeline")
    
    console.print(table)


def print_status(orchestrator: Orchestrator):
    """Print system status."""
    status = orchestrator.get_status()
    
    table = Table(title="System Status", box=box.ROUNDED)
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Active", "✅ Yes" if status["active"] else "❌ No")
    table.add_row("Kill Switch", "🔴 ACTIVE" if status["kill_switch"] else "🟢 Inactive")
    table.add_row("Sessions Processed", str(status["sessions_processed"]))
    table.add_row("LLM Provider", status["config"]["llm_provider"])
    table.add_row("Max Reasoning Depth", str(status["config"]["max_reasoning_depth"]))
    table.add_row("Risk Threshold", str(status["config"]["risk_threshold"]))
    
    console.print(table)


class RegulusCLI:
    """Interactive command-line interface for REGULUS."""
    
    def __init__(self):
        self.config = RegulusConfig.from_env()
        self.orchestrator = Orchestrator(
            config=self.config,
            on_output=self._handle_log,
        )
        self._last_trace: list[str] = []
        self._verbose = True
    
    def _handle_log(self, message: str):
        """Handle log output from orchestrator."""
        if self._verbose:
            console.print(f"[dim]{message}[/dim]")
    
    async def run(self):
        """Run the interactive CLI."""
        print_banner()
        
        console.print(Panel(
            "[bold green]REGULUS is ready.[/bold green]\n"
            "Type [cyan]/help[/cyan] for commands or enter your query.\n"
            "Type [cyan]/exit[/cyan] to quit.",
            title="Welcome",
            border_style="green",
        ))
        
        while True:
            try:
                # Get user input
                console.print()
                user_input = console.input("[bold cyan]You >[/bold cyan] ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.startswith("/"):
                    should_exit = await self._handle_command(user_input)
                    if should_exit:
                        break
                    continue
                
                # Process through the AGI pipeline
                await self._process_input(user_input)
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted. Type /exit to quit.[/yellow]")
            except EOFError:
                break
        
        console.print("\n[bold cyan]Goodbye! REGULUS shutting down.[/bold cyan]")
    
    async def _handle_command(self, command: str) -> bool:
        """
        Handle a CLI command.
        
        Returns True if the CLI should exit.
        """
        cmd = command.lower().split()[0]
        
        if cmd in ("/exit", "/quit"):
            return True
        
        elif cmd == "/help":
            print_help()
        
        elif cmd == "/status":
            print_status(self.orchestrator)
        
        elif cmd == "/kill":
            console.print("[bold red]⚠️  WARNING: This will permanently disable REGULUS.[/bold red]")
            confirm = console.input("Type 'CONFIRM' to activate kill switch: ")
            if confirm == "CONFIRM":
                self.orchestrator.activate_kill_switch("Manual CLI activation")
                console.print("[bold red]🛑 KILL SWITCH ACTIVATED[/bold red]")
            else:
                console.print("[yellow]Kill switch activation cancelled.[/yellow]")
        
        elif cmd == "/reset":
            self.orchestrator.reset()
            console.print("[green]System state reset.[/green]")
        
        elif cmd == "/trace":
            if self._last_trace:
                console.print(Panel(
                    "\n".join(self._last_trace),
                    title="Last Execution Trace",
                    border_style="blue",
                ))
            else:
                console.print("[yellow]No trace available yet.[/yellow]")
        
        elif cmd == "/verbose":
            self._verbose = not self._verbose
            state = "enabled" if self._verbose else "disabled"
            console.print(f"[cyan]Verbose logging {state}.[/cyan]")
        
        elif cmd == "/voice":
            await self._start_voice_mode()
        
        else:
            console.print(f"[red]Unknown command: {command}[/red]")
            console.print("Type [cyan]/help[/cyan] for available commands.")
        
        return False
    
    async def _start_voice_mode(self):
        """Start voice conversation mode."""
        try:
            from regulus.speech import VoiceConversation, SpeechConfig
            
            console.print(Panel(
                "🎤 [bold]Voice Conversation Mode[/bold]\n\n"
                "Speak naturally to interact with REGULUS.\n"
                "Say [cyan]'exit'[/cyan] or [cyan]'quit'[/cyan] to return to text mode.\n"
                "Say [red]'kill switch'[/red] to terminate the system.",
                title="Voice Mode",
                border_style="cyan",
            ))
            
            config = SpeechConfig()
            voice = VoiceConversation(config)
            
            # Wrapper to handle async process
            def sync_process(user_input: str) -> str:
                import asyncio
                loop = asyncio.new_event_loop()
                try:
                    result = loop.run_until_complete(
                        self.orchestrator.process(user_input)
                    )
                    return result
                finally:
                    loop.close()
            
            # Start voice conversation
            result = voice.start(sync_process)
            
            if result == "KILL_SWITCH":
                self.orchestrator.activate_kill_switch("Voice command")
                console.print("[bold red]🛑 KILL SWITCH ACTIVATED via voice[/bold red]")
            
            console.print("[green]Returned to text mode.[/green]")
            
        except ImportError as e:
            console.print(f"[red]Voice mode requires additional packages.[/red]")
            console.print("Install with: [cyan]pip install SpeechRecognition pyaudio gTTS pygame[/cyan]")
        except Exception as e:
            console.print(f"[red]Voice mode error: {e}[/red]")
    
    async def _process_input(self, user_input: str):
        """Process user input through the AGI pipeline."""
        console.print()
        
        with console.status("[bold green]Processing through REGULUS pipeline...", spinner="dots"):
            response = await self.orchestrator.process(user_input)
        
        # Store trace
        if self.orchestrator._current_state:
            self._last_trace = self.orchestrator._current_state.trace.copy()
        
        # Display response
        console.print()
        console.print(Panel(
            Markdown(response),
            title="[bold green]REGULUS Response[/bold green]",
            border_style="green",
            padding=(1, 2),
        ))


def main():
    """Main entry point for the CLI."""
    cli = RegulusCLI()
    
    try:
        asyncio.run(cli.run())
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    main()


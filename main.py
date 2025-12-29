#!/usr/bin/env python3
"""
REGULUS-AI Main Entry Point

Run this to start the REGULUS AGI system.

Usage:
    python main.py              # Interactive CLI mode
    python main.py --voice      # Voice conversation mode
    python main.py --help       # Show help
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from regulus.cli import main as cli_main, console
from regulus.orchestrator import Orchestrator
from regulus.config import RegulusConfig


def check_api_keys():
    """Check if required API keys are configured."""
    config = RegulusConfig.from_env()
    
    if config.llm.provider == "local":
        # Check if local server is running
        console.print(f"[cyan]🖥️  Using local LLM: {config.llm.local_model}[/cyan]")
        console.print(f"[dim]Server: {config.llm.local_base_url}[/dim]")
        try:
            import urllib.request
            import urllib.error
            # Quick check if server is reachable
            req = urllib.request.Request(
                config.llm.local_base_url.replace("/v1", "") + "/v1/models",
                method="GET"
            )
            urllib.request.urlopen(req, timeout=2)
            console.print("[green]✅ Local LLM server is running[/green]")
            return True
        except Exception as e:
            console.print("[yellow]⚠️  Local LLM server not reachable[/yellow]")
            console.print(f"[dim]Make sure LM Studio is running at {config.llm.local_base_url}[/dim]")
            console.print("[dim]Start LM Studio and load a model, then enable the server[/dim]")
            return False
    
    if config.llm.provider == "gemini" and not config.llm.gemini_api_key:
        console.print("[yellow]⚠️  Warning: GEMINI_API_KEY not set.[/yellow]")
        console.print("Set it with: export GEMINI_API_KEY=your-key-here")
        console.print("[dim](Also accepts GOOGLE_API_KEY)[/dim]")
        return False
    
    if config.llm.provider == "openai" and not config.llm.openai_api_key:
        console.print("[yellow]⚠️  Warning: OPENAI_API_KEY not set.[/yellow]")
        console.print("Set it with: export OPENAI_API_KEY=your-key-here")
        return False
    
    if config.llm.provider == "anthropic" and not config.llm.anthropic_api_key:
        console.print("[yellow]⚠️  Warning: ANTHROPIC_API_KEY not set.[/yellow]")
        console.print("Set it with: export ANTHROPIC_API_KEY=your-key-here")
        return False
    
    console.print(f"[green]✅ Using LLM provider: {config.llm.provider}[/green]")
    return True


async def single_query(query: str):
    """Process a single query and exit."""
    config = RegulusConfig.from_env()
    orchestrator = Orchestrator(config=config)
    
    response = await orchestrator.process(query)
    print(response)


def launch_ui():
    """Launch the web UI."""
    try:
        from regulus.ui import main as ui_main
        ui_main()
    except ImportError as e:
        console.print("[bold red]Web UI requires Gradio.[/bold red]")
        console.print("Install with: [cyan]pip install gradio[/cyan]")
        console.print(f"\n[dim]Error: {e}[/dim]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]UI error: {e}[/bold red]")
        sys.exit(1)


def voice_mode():
    """Run REGULUS in voice conversation mode."""
    try:
        from regulus.speech import VoiceConversation, SpeechConfig
        
        config = RegulusConfig.from_env()
        orchestrator = Orchestrator(config=config)
        
        console.print("""
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   🎙️  REGULUS VOICE MODE                                          ║
║                                                                   ║
║   Speak naturally to interact with REGULUS.                       ║
║   All voice input goes through the same safety pipeline.          ║
║                                                                   ║
║   Commands:                                                       ║
║   • Say "exit" or "quit" to end                                   ║
║   • Say "kill switch" + "confirm" to terminate                    ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
""", style="bold cyan")
        
        speech_config = SpeechConfig()
        voice = VoiceConversation(speech_config)
        
        # Sync wrapper for async process
        def sync_process(user_input: str) -> str:
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(orchestrator.process(user_input))
            finally:
                loop.close()
        
        # Start voice conversation
        result = voice.start(sync_process)
        
        if result == "KILL_SWITCH":
            orchestrator.activate_kill_switch("Voice command")
            console.print("[bold red]🛑 KILL SWITCH ACTIVATED[/bold red]")
        
    except ImportError as e:
        console.print("[bold red]Voice mode requires additional packages.[/bold red]")
        console.print("\nInstall with:")
        console.print("[cyan]pip install SpeechRecognition pyaudio gTTS pygame pyttsx3[/cyan]")
        console.print(f"\n[dim]Error: {e}[/dim]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Voice mode error: {e}[/bold red]")
        sys.exit(1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="REGULUS-AI: Safety-First Modular AGI Prototype",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                          # Start interactive CLI
    python main.py --voice                  # Voice conversation mode
    python main.py --query "Hello"          # Single query mode
    python main.py --check                  # Check configuration

For more information, see REGULUS_CONTEXT.md
        """
    )
    
    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Process a single query and exit"
    )
    
    parser.add_argument(
        "--voice",
        action="store_true",
        help="🎤 Start voice conversation mode (requires microphone)"
    )
    
    parser.add_argument(
        "--ui",
        action="store_true",
        help="🌐 Launch web UI (opens in browser)"
    )
    
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check configuration and API keys"
    )
    
    parser.add_argument(
        "--version", "-v",
        action="store_true",
        help="Show version"
    )
    
    args = parser.parse_args()
    
    if args.version:
        print("REGULUS-AI v0.1.0")
        return
    
    if args.check:
        console.print("[bold]Checking REGULUS configuration...[/bold]")
        if check_api_keys():
            console.print("[green]✅ Configuration looks good![/green]")
        else:
            console.print("[red]❌ Configuration issues detected.[/red]")
        return
    
    # Check API keys before starting
    if not check_api_keys():
        console.print("\n[dim]You can still run REGULUS, but LLM features will fail.[/dim]")
        console.print("[dim]The system will use rule-based fallbacks where possible.[/dim]\n")
    
    if args.ui:
        # Web UI mode
        launch_ui()
    elif args.voice:
        # Voice conversation mode
        voice_mode()
    elif args.query:
        # Single query mode
        asyncio.run(single_query(args.query))
    else:
        # Interactive CLI mode
        cli_main()


if __name__ == "__main__":
    main()


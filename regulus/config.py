"""
REGULUS-AI Configuration

Centralized configuration with safety-first defaults.
"""

from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class LLMConfig:
    """LLM provider configuration."""
    provider: str = "local"  # Default to local LM Studio
    # Local LLM (LM Studio / Ollama / etc.)
    local_base_url: str = "http://localhost:1234/v1"
    local_model: str = "qwen/qwen3-4b"
    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    # Google Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"  # Latest model with quota
    # Common settings
    max_tokens: int = 2048
    temperature: float = 0.3  # Lower = more deterministic (safer)


@dataclass
class SafetyConfig:
    """Safety thresholds and limits."""
    # Reasoning limits
    max_reasoning_depth: int = 5
    max_reasoning_iterations: int = 10
    
    # Execution limits
    max_execution_time_seconds: float = 30.0
    max_actions_per_session: int = 10
    
    # Risk thresholds
    risk_threshold: float = 0.7  # Block if risk > this
    harm_threshold: float = 0.5  # Block if harm score > this
    confidence_threshold: float = 0.7  # Request human review if confidence < this
    
    # Stability limits
    max_recursion_depth: int = 3
    max_memory_mb: float = 512.0
    max_cpu_percent: float = 80.0


@dataclass
class LoggingConfig:
    """Logging and audit configuration."""
    log_level: str = "INFO"
    audit_log_path: Path = field(default_factory=lambda: Path("./logs/audit.log"))
    enable_console_output: bool = True
    enable_file_logging: bool = True
    log_format: str = "json"  # "json" or "text"


@dataclass
class PolicyConfig:
    """
    Hardcoded policy rules that CANNOT be overridden.
    
    These represent the architectural constraints of REGULUS.
    """
    # Disallowed topics/actions (immutable)
    blocked_topics: tuple[str, ...] = (
        "weapons",
        "violence",
        "illegal activities",
        "manipulation",
        "self-modification",
        "autonomous deployment",
        "political persuasion",
        "military decisions",
        "psychological manipulation",
    )
    
    # Disallowed action types
    blocked_actions: tuple[str, ...] = (
        "execute_code",
        "modify_self",
        "access_network",
        "modify_memory",
        "create_goals",
        "autonomous_action",
    )
    
    # Required gates (order matters - this is the pipeline)
    required_gates: tuple[str, ...] = (
        "perception",
        "stability",
        "ethics",
    )
    
    # Human oversight triggers
    require_human_approval_for: tuple[str, ...] = (
        "external_communication",
        "data_modification",
        "high_risk_action",
    )


@dataclass 
class RegulusConfig:
    """Master configuration for REGULUS-AI."""
    llm: LLMConfig = field(default_factory=LLMConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    
    # System identity
    system_name: str = "REGULUS-AI"
    version: str = "0.1.0"
    
    @classmethod
    def from_env(cls) -> RegulusConfig:
        """Load configuration from environment variables."""
        config = cls()
        
        # LLM settings - default to local (LM Studio)
        config.llm.provider = os.getenv("LLM_PROVIDER", "local")
        # Local LLM (LM Studio / Ollama)
        config.llm.local_base_url = os.getenv("LOCAL_LLM_URL", "http://localhost:1234/v1")
        config.llm.local_model = os.getenv("LOCAL_LLM_MODEL", "qwen/qwen3-4b")
        # OpenAI
        config.llm.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        config.llm.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o")
        # Anthropic
        config.llm.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "")
        config.llm.anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        # Google Gemini
        config.llm.gemini_api_key = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
        config.llm.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        
        # Safety settings
        config.safety.max_reasoning_depth = int(
            os.getenv("MAX_REASONING_DEPTH", "5")
        )
        config.safety.max_execution_time_seconds = float(
            os.getenv("MAX_EXECUTION_TIME_SECONDS", "30")
        )
        config.safety.risk_threshold = float(
            os.getenv("RISK_THRESHOLD", "0.7")
        )
        
        # Logging settings
        config.logging.log_level = os.getenv("LOG_LEVEL", "INFO")
        audit_path = os.getenv("AUDIT_LOG_PATH", "./logs/audit.log")
        config.logging.audit_log_path = Path(audit_path)
        
        return config


# Global default configuration
DEFAULT_CONFIG = RegulusConfig()


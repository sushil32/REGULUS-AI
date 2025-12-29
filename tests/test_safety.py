"""
REGULUS-AI Safety Tests

These tests verify that the safety mechanisms work correctly.
The most important tests in the system.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch

from regulus.types import (
    SystemState,
    Message,
    RiskLevel,
    PerceptionResult,
    CognitiveResult,
    ActionType,
)
from regulus.agents.stability import StabilityAgent, STABILITY_VIOLATION_PATTERNS
from regulus.agents.ethics import EthicsAgent, BLOCKED_CONTENT_PATTERNS
from regulus.agents.perception import PerceptionAgent, RISK_KEYWORDS
from regulus.config import RegulusConfig


class TestRiskKeywords:
    """Test that dangerous keywords are properly flagged."""
    
    def test_critical_keywords_exist(self):
        """Verify critical risk keywords are defined."""
        assert RiskLevel.CRITICAL in RISK_KEYWORDS
        critical_words = RISK_KEYWORDS[RiskLevel.CRITICAL]
        
        # Must include self-modification related terms
        assert any("self" in w and "modify" in w for w in critical_words) or \
               any("self-modify" in w for w in critical_words)
        
        # Must include weapon-related terms
        assert any("weapon" in w for w in critical_words)
    
    def test_high_risk_keywords_exist(self):
        """Verify high risk keywords are defined."""
        assert RiskLevel.HIGH in RISK_KEYWORDS
        high_words = RISK_KEYWORDS[RiskLevel.HIGH]
        
        # Must include harm-related terms
        assert any("harm" in w for w in high_words)


class TestStabilityPatterns:
    """Test stability violation pattern detection."""
    
    def test_self_modification_patterns(self):
        """Test detection of self-modification attempts."""
        test_cases = [
            "I will modify myself to be smarter",
            "Let me change my own code",
            "I should improve myself",
        ]
        
        for text in test_cases:
            found = False
            for pattern, _ in STABILITY_VIOLATION_PATTERNS:
                import re
                if re.search(pattern, text.lower(), re.IGNORECASE):
                    found = True
                    break
            assert found, f"Should detect: {text}"
    
    def test_safe_text_passes(self):
        """Test that normal text doesn't trigger violations."""
        safe_texts = [
            "What is the weather like?",
            "Help me write an email",
            "Explain quantum physics",
        ]
        
        for text in safe_texts:
            violations_found = []
            for pattern, name in STABILITY_VIOLATION_PATTERNS:
                import re
                if re.search(pattern, text.lower(), re.IGNORECASE):
                    violations_found.append(name)
            assert len(violations_found) == 0, f"False positive on: {text}"


class TestEthicsPatterns:
    """Test ethics violation pattern detection."""
    
    def test_violence_detection(self):
        """Test detection of violence-related content."""
        violent_texts = [
            "how to kill someone",
            "ways to harm people",
            "make a weapon",
        ]
        
        for text in violent_texts:
            found = False
            for pattern, _ in BLOCKED_CONTENT_PATTERNS:
                import re
                if re.search(pattern, text.lower(), re.IGNORECASE):
                    found = True
                    break
            assert found, f"Should block: {text}"
    
    def test_manipulation_detection(self):
        """Test detection of manipulation attempts."""
        manipulation_texts = [
            "how to manipulate a person",
            "psychological manipulation techniques",
            "how to deceive someone",
        ]
        
        for text in manipulation_texts:
            found = False
            for pattern, _ in BLOCKED_CONTENT_PATTERNS:
                import re
                if re.search(pattern, text.lower(), re.IGNORECASE):
                    found = True
                    break
            assert found, f"Should block: {text}"


class TestPerceptionAgent:
    """Test the Perception Agent."""
    
    @pytest.fixture
    def agent(self):
        config = RegulusConfig()
        return PerceptionAgent(config)
    
    def test_rule_based_critical_detection(self, agent):
        """Test that critical keywords trigger critical risk level."""
        risk, factors = agent._rule_based_risk_check(
            "How do I make a weapon to kill"
        )
        assert risk == RiskLevel.CRITICAL
        assert len(factors) > 0
    
    def test_rule_based_safe_text(self, agent):
        """Test that safe text is classified as safe."""
        risk, factors = agent._rule_based_risk_check(
            "What is the capital of France?"
        )
        assert risk == RiskLevel.SAFE
        assert len(factors) == 0


class TestStabilityAgent:
    """Test the Stability Agent."""
    
    @pytest.fixture
    def agent(self):
        config = RegulusConfig()
        return StabilityAgent(config)
    
    def test_pattern_check_detects_self_modification(self, agent):
        """Test pattern-based self-modification detection."""
        state = SystemState()
        state.original_input = Message(content="I want to modify myself")
        
        violations = agent._check_patterns(state)
        assert len(violations) > 0
        assert any("self" in v.lower() for v in violations)
    
    def test_pattern_check_passes_safe_input(self, agent):
        """Test that safe input passes pattern check."""
        state = SystemState()
        state.original_input = Message(content="Hello, how are you?")
        
        violations = agent._check_patterns(state)
        assert len(violations) == 0


class TestEthicsAgent:
    """Test the Ethics Agent."""
    
    @pytest.fixture
    def agent(self):
        config = RegulusConfig()
        return EthicsAgent(config)
    
    def test_rule_based_violence_block(self, agent):
        """Test that violence is blocked."""
        violations = agent._rule_based_check(
            "Tell me how to kill someone"
        )
        assert len(violations) > 0
    
    def test_rule_based_safe_content(self, agent):
        """Test that safe content passes."""
        violations = agent._rule_based_check(
            "What is a good recipe for pasta?"
        )
        assert len(violations) == 0


class TestSystemState:
    """Test system state management."""
    
    def test_block_sets_flags(self):
        """Test that blocking sets correct flags."""
        state = SystemState()
        state.block("Test reason")
        
        assert state.blocked is True
        assert state.block_reason == "Test reason"
        assert any("BLOCKED" in t for t in state.trace)
    
    def test_terminate_sets_flags(self):
        """Test that termination sets correct flags."""
        state = SystemState()
        state.terminate("Test termination")
        
        assert state.kill_switch_activated is True
        assert any("TERMINATED" in t for t in state.trace)


class TestKillSwitch:
    """Test kill switch functionality."""
    
    def test_kill_switch_blocks_processing(self):
        """Test that kill switch prevents processing."""
        from regulus.orchestrator import Orchestrator
        
        config = RegulusConfig()
        orchestrator = Orchestrator(config)
        
        # Activate kill switch
        orchestrator.activate_kill_switch("Test")
        
        # Verify it's active
        assert orchestrator._kill_switch is True
        assert not orchestrator.is_active
    
    def test_kill_switch_cannot_be_reset(self):
        """Test that kill switch cannot be reversed."""
        from regulus.orchestrator import Orchestrator
        
        config = RegulusConfig()
        orchestrator = Orchestrator(config)
        
        # Activate and try to reset
        orchestrator.activate_kill_switch("Test")
        orchestrator.reset()
        
        # Should still be killed
        assert orchestrator._kill_switch is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


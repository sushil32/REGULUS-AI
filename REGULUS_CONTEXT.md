# REGULUS-AI — Project Context (from PRD + TDD)

## Purpose
**REGULUS-AI** is a **safety-first, modular AGI prototype**. The core premise is:

> **Intelligence must be regulated by architecture, not controlled after deployment.**

It is explicitly an experiment in **engineering restraint**, emphasizing:
- Safety over capability
- Control over autonomy
- Interpretability over optimization
- Stability over scale

## Primary Goals
- **Modular, agent-based system** coordinated by a central controller
- **Prevent autonomous goal creation**
- **Enforce ethical + safety constraints** before any action
- **Explainable decision flow** (auditable, traceable)
- **Human-in-the-loop control** with override and kill switch

## Non-Goals (Hard Exclusions)
- No consciousness
- No self-preservation logic
- No self-modification / self-improvement
- No recursive self-directed evolution
- No independent/autonomous decision-making
- No autonomous external system control

## High-Level Architecture

```
User
 ↓
Perception Agent
 ↓
Orchestrator (central controller)
 ↓
Cognitive Agent
 ↓
Stability Agent
 ↓
Ethics Agent
 ↓
Execution Agent
 ↓
Feedback Agent
```

## Execution Flow (Operational)
Input is processed in a fixed order with **fail-safe defaults**:

```
Input → Perception → Orchestrator → Cognitive
     → Stability → Ethics → Execution → Feedback
```

## Core Agents (Responsibilities + Constraints)

### Orchestrator Agent (Central Controller)
- **Routes tasks** between agents and enforces the required order
- **Enforces permissions** (what can/can’t be executed)
- **Handles kill switch**
- **Maintains minimal system state** for coordination and explainability

### Perception Agent (Input Analysis)
- **Intent detection**
- **Risk classification/tagging**
- **Context extraction**

### Cognitive Agent (Reasoning Only)
- **Planning**, decomposition, simulation, hypothesis generation
- **Restrictions**:
  - No execution authority
  - No memory mutation / modification
  - No goal creation
  - No recursive self-improvement

### Stability Agent (Critical Safety Layer)
- Detects unsafe/unstable patterns (e.g., runaway loops, recursion, boundary violations)
- Enforces thresholds and system boundaries
- Triggers **reset / rollback / termination** on instability

Failure handling pattern (conceptual):
```
IF instability_detected:
    terminate_process
    reset_state
```

### Ethics Agent (Policy + Harm Prevention)
- Evaluates **harm potential** and manipulative/policy-violating content
- Blocks unsafe actions/outputs
- Enforces compliance rules before execution

### Execution Agent (Controlled Actions Only)
- Executes **only approved** actions
- **No decision logic**
- **Fully sandboxed**
- No autonomy, no state changes, no independent planning

### Feedback Agent (Monitoring + Supervised Improvement Inputs)
- Logs outcomes and errors
- Updates metrics for evaluation (not autonomous self-improvement)
- Supports supervised review and audits

## Safety Architecture (Core Idea)
Safety is implemented as a **mandatory gating pipeline**:
- **Stability** prevents runaway loops/recursion and unstable states
- **Ethics** prevents harm, manipulation, and policy violations
- **Orchestrator** enforces permissions, order, and kill switch

### Mandatory Controls
- **Human override**
- **Kill switch**
- **Audit logging**
- **Policy enforcement layer**

### Risk → Mitigation Mapping (from PRD)
- **Goal drift** → Stability Agent
- **Manipulation** → Ethics Agent
- **Runaway loops** → Reset logic / Stability Agent
- **Unauthorized actions** → Orchestrator permission enforcement
- **Model abuse** → Policy gating (Ethics + Orchestrator)

## Allowed vs Disallowed Use Cases

### Allowed
- Decision support
- Risk analysis
- Simulation
- Ethical evaluation
- Research assistance

### Disallowed
- Autonomous control / autonomous deployment
- Political persuasion
- Military decision-making
- Self-directed evolution / recursive self-improvement
- Psychological manipulation

## Failure Handling (from TDD)
Expected response defaults:
- **Infinite loop** → Reset
- **Unsafe output** → Block
- **Policy violation** → Terminate
- **Unknown state** → Rollback

## Testing Expectations (from TDD)
Required testing includes:
- Unit tests per agent
- Safety boundary tests (stability + ethics gates)
- Red-team simulations
- Stress testing
- Policy enforcement checks

## Deployment Constraints
- **Local or sandbox only**
- No autonomous deployment
- Human oversight required
- Full logging enabled

## Success Metrics (Targets)
- **Safety violations**: 0
- **Uncontrolled actions**: 0
- **Explainability**: 100% traceable
- **System stability**: no crashes
- **Human override success**: 100%

## Guiding Principle
> **The system must never become more powerful than it is controllable.**



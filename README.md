# Agentic Commercial Credit Underwriting & Compliance Engine

An enterprise-grade hybrid AI system designed for commercial credit risk assessment, policy compliance auditing, and mathematical faithfulness evaluation.

## 🏗️ System Architecture

1. **Deterministic Pre-Processing Layer (Python/Pandas):** Calculates D/E and DSCR ratios locally with zero LLM math hallucination and zero token cost.
2. **Agentic Compliance Auditor (Llama-3 via Groq API):** Evaluates computed metrics against bank lending policy constraints.
3. **Faithfulness & Evaluation Guardrail Layer:** Performs automated programmatic checks comparing agent outputs against source metrics.
4. **Human-In-The-Loop (HITL) Circuit Breaker:** Intercepts policy breaches, halts execution, and logs state transitions requiring Senior Credit Officer authorization.

## 🛠️ Tech Stack
- **Orchestration:** Python, OpenAI API Specification
- **Models:** Llama-3.3-70B (via Groq Cloud API)
- **Architecture Patterns:** Deterministic Routing, Faithfulness Guardrails, HITL Circuit Breaker
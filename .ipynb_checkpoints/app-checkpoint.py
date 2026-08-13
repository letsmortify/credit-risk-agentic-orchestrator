import json
import os
from openai import OpenAI

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY", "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")
)

def calculate_financial_metrics(borrower):
    total_debt = borrower["total_debt"]
    total_equity = borrower["total_equity"]
    ebitda = borrower["ebitda"]
    debt_service = borrower["annual_debt_service"]

    de_ratio = round(total_debt / total_equity, 2) if total_equity > 0 else 999.0
    dscr = round(ebitda / debt_service, 2) if debt_service > 0 else 0.0

    return {
        "company_name": borrower["company_name"],
        "industry": borrower["industry"],
        "de_ratio": de_ratio,
        "dscr": dscr
    }

def run_compliance_agent(metrics, policy_text):
    prompt = f"""
    You are a Senior Credit Compliance Auditor at a commercial bank.
    
    BANK CREDIT POLICY RULES:
    {policy_text}

    BORROWER COMPUTED METRICS:
    - Company Name: {metrics['company_name']}
    - Industry: {metrics['industry']}
    - Debt-to-Equity (D/E) Ratio: {metrics['de_ratio']}x
    - Debt Service Coverage Ratio (DSCR): {metrics['dscr']}x

    TASK:
    1. Check if D/E ratio exceeds max limit (2.5x).
    2. Check if DSCR falls below min limit (1.25x).
    3. Check if industry is in Prohibited List.
    
    OUTPUT FORMAT (STRICT JSON ONLY, NO MARKDOWN):
    {{
      "compliance_status": "APPROVED" | "ESCALATE" | "REJECT",
      "reported_de_ratio": {metrics['de_ratio']},
      "reported_dscr": {metrics['dscr']},
      "policy_violations": ["List of specific breaches"],
      "auditor_summary": "Concise rationale."
    }}
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are a JSON generator. Respond only with raw, valid JSON."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.0
    )

    raw_output = response.choices[0].message.content.strip()
    if raw_output.startswith("```json"):
        raw_output = raw_output[7:-3].strip()
    return json.loads(raw_output)

def run_evaluation_guardrail(source_metrics, agent_output):
    """
    EVALUATION & VERIFICATION LAYER (EVAL GATE):
    Cross-checks LLM output parameters against original source math ground truth.
    Calculates a Faithfulness Score.
    """
    print("\n--- RUNNING EVALUATION & FAITHFULNESS GUARDRAIL ---")
    
    ground_truth_de = source_metrics["de_ratio"]
    ground_truth_dscr = source_metrics["dscr"]
    
    agent_de = agent_output.get("reported_de_ratio")
    agent_dscr = agent_output.get("reported_dscr")
    
    # Check absolute numeric alignment (Tolerance: 0.01)
    de_match = abs(ground_truth_de - agent_de) < 0.01 if agent_de is not None else False
    dscr_match = abs(ground_truth_dscr - agent_dscr) < 0.01 if agent_dscr is not None else False
    
    checks_passed = sum([de_match, dscr_match])
    faithfulness_score = round(checks_passed / 2.0, 2)
    
    eval_result = {
        "faithfulness_score": faithfulness_score,
        "is_faithful": faithfulness_score == 1.0,
        "discrepancies": []
    }
    
    if not de_match:
        eval_result["discrepancies"].append(f"D/E Mismatch: Expected {ground_truth_de}, Agent reported {agent_de}")
    if not dscr_match:
        eval_result["discrepancies"].append(f"DSCR Mismatch: Expected {ground_truth_dscr}, Agent reported {agent_dscr}")
        
    print(f"📊 Evaluation Score: {faithfulness_score * 100}% Faithfulness")
    if eval_result["is_faithful"]:
        print("✅ EVAL PASSED: Agent output reflects ground truth data with 100% precision.")
    else:
        print(f"❌ EVAL FAILED: Hallucination/Extraction Error Detected! {eval_result['discrepancies']}")
        
    return eval_result

def human_in_the_loop_gate(borrower_name, audit_data, eval_data):
    print("\n--------------------------------------------------")
    print(f"⚠️  POLICY DEVIATION / RISKS DETECTED FOR: {borrower_name}")
    print(f"Status Flagged: {audit_data['compliance_status']}")
    print(f"Faithfulness Verification: {'PASSED' if eval_data['is_faithful'] else 'FAILED'}")
    print(f"Violations: {', '.join(audit_data['policy_violations'])}")
    print(f"Summary: {audit_data['auditor_summary']}")
    print("--------------------------------------------------")
    
    user_input = input("👉 Senior Officer Decision required: Approve Exception? (y/n): ")
    
    if user_input.lower() == 'y':
        reason = input("👉 Enter justification for policy override: ")
        return {
            "final_decision": "OVERRIDDEN_APPROVED",
            "officer_notes": reason
        }
    else:
        return {
            "final_decision": "DECLINED",
            "officer_notes": "Policy breach confirmed by Senior Officer."
        }

if __name__ == "__main__":
    with open("bank_credit_policy.txt", "r") as f:
        policy = f.read()

    with open("borrower_profiles.json", "r") as f:
        borrowers = json.load(f)

    for borrower in borrowers:
        metrics = calculate_financial_metrics(borrower)
        audit = run_compliance_agent(metrics, policy)
        
        # Step C: Evaluation & Faithfulness Guardrail Audit
        eval_report = run_evaluation_guardrail(metrics, audit)
        
        status = audit.get("compliance_status")
        
        if status == "APPROVED" and eval_report["is_faithful"]:
            print(f"\n✅ AUTOMATED APPROVAL: {metrics['company_name']} verified & approved.")
        else:
            override_record = human_in_the_loop_gate(metrics['company_name'], audit, eval_report)
            print(f"Final State Recorded: {override_record['final_decision']}")
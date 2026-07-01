from pydantic import BaseModel, Field
from typing import List
from pipeline.llm import LLMClient
from pipeline.config import OUTPUT_DIR, INVESTMENT_THESIS

class RecommendationCall(BaseModel):
    call_to_action: str = Field(..., description="Must be exactly one of: 'Pass', 'Watch', or 'Take a meeting'")
    rationale: str = Field(..., description="Clear, concise, partner-facing rationale for this call (2-3 sentences max)")
    triggers_to_change_mind: List[str] = Field(..., description="2-3 specific, measurable things that would change your mind about this decision (e.g. 'Founder signs a pilot with a top-3 logistics carrier', 'Product achieves >$10k MRR', 'Competitor X raises a massive Series A').")
    questions_for_founders: List[str] = Field(..., description="2-3 highly targeted questions we would ask the founders if we took a meeting or sent a follow-up.")

def generate_memo(analysis_data: dict, client: LLMClient) -> str:
    """
    Recommendation Stage: Synthesizes analysis data into a final memo with a Pass/Watch/Take a meeting recommendation.
    Outputs a structured markdown memo saved in the outputs/ folder.
    """
    name = analysis_data["company_name"]
    website = analysis_data["website"]
    overall_score = analysis_data["overall_score"]
    
    print(f"[*] Generating investment recommendation and memo for {name}...")
    
    # 1. Ask LLM to make the investment call
    prompt = f"""
    You are a venture capital investment committee. You must make a final recommendation call on the startup: "{name}".
    
    We evaluated this startup against our investment thesis:
    {INVESTMENT_THESIS['statement']}
    
    The startup scored {overall_score}/100 overall.
    Here is the detailed due diligence report:
    - Product: {analysis_data['product_summary']}
    - Team: {analysis_data['team_summary']}
    - Market: {analysis_data['market_summary']}
    - Risks: {", ".join(analysis_data['risks'])}
    
    Dimension Scores:
    {json_serialize_scores(analysis_data['dimension_scores'])}
    
    Make the investment call.
    The call must be one of:
    - "Take a meeting" (Typically for scores >= 75: strong team, extreme thesis alignment, clear vertical workflow replacement)
    - "Watch" (Typically for scores 50-74: interesting product/market, but team signal is light or workflow lock-in is unproven)
    - "Pass" (Typically for scores < 50: weak thesis alignment, horizontal product, tech-native target, or excessive structural risks)
    
    Specify 2-3 high-impact triggers that would change your mind (e.g. if we Pass, what milestone makes us Watch or Meet? If we Meet/Watch, what deal-breaker would make us Pass?).
    Specify 2-3 sharp founder questions.
    """
    
    try:
        rec_call = client.generate_structured(
            prompt=prompt,
            response_model=RecommendationCall,
            system_instruction="You are a decisive, experienced venture capital partner. You make high-conviction calls based on clear parameters.",
            call_type="investment_recommendation"
        )
    except Exception as e:
        print(f"[!] Recommendation LLM call failed for {name}: {e}. Creating fallback recommendation.")
        # Fallback call
        cta = "Watch" if overall_score >= 50 else "Pass"
        if overall_score >= 75:
            cta = "Take a meeting"
        rec_call = RecommendationCall(
            call_to_action=cta,
            rationale="Automated call generated due to LLM synthesis failure. Fits general scoring boundaries.",
            triggers_to_change_mind=["Direct validation of MRR growth.", "Founder reference check on technical depth."],
            questions_for_founders=["What is your current GTM strategy?", "How do you handle customer churn?"]
        )

    # 2. Compile into a beautiful, professional markdown memo
    cta_symbol = "🟢"
    if rec_call.call_to_action.lower() == "watch":
        cta_symbol = "🟡"
    elif rec_call.call_to_action.lower() == "pass":
        cta_symbol = "🔴"
        
    memo_md = f"""# Investment Memo: {name}

| Metric | Details |
|---|---|
| **Startup** | [{name}]({website}) |
| **Website** | {website} |
| **Thesis Fit Score** | **{overall_score}/100** |
| **Recommendation** | **{cta_symbol} {rec_call.call_to_action.upper()}** |
| **Date** | {datetime_date_today()} |

---

## 1. Executive Summary & Recommendation Call
**Decision:** **{rec_call.call_to_action.upper()}**

{rec_call.rationale}

### What would change our mind?
* **{rec_call.triggers_to_change_mind[0]}**
* {rec_call.triggers_to_change_mind[1] if len(rec_call.triggers_to_change_mind) > 1 else ""}
* {rec_call.triggers_to_change_mind[2] if len(rec_call.triggers_to_change_mind) > 2 else ""}

---

## 2. Thesis Alignment & Score Breakdown
Our thesis evaluates startups based on vertical focus, B2B workflow replacement, traditional SMB adoption, and capital efficiency.

| Dimension | Score (0-100) | Rationale |
|---|---|---|
"""
    
    # Add table rows for dimension scores
    for dim in analysis_data["dimension_scores"]:
        memo_md += f"| **{dim['dimension_name']}** | {dim['score']} | {dim['rationale']} |\n"
        
    memo_md += f"""
**Overall Weighted Score:** **{overall_score}/100**

---

## 3. Business & Technical Deep Dive

### Founding Team
{analysis_data['team_summary']}

### Product & Solution
{analysis_data['product_summary']}

### Market Size & Competition
{analysis_data['market_summary']}

---

## 4. Risks & Questions for Founders

### Core Risks
"""
    for risk in analysis_data["risks"]:
        memo_md += f"* {risk}\n"
        
    memo_md += """
### Critical Questions for Founders
"""
    for q in rec_call.questions_for_founders:
        memo_md += f"* {q}\n"

    memo_md += """
---

## 5. Traceability & Verifiable Sources
*Every claim in this memo is traced back to the following documented data inputs:*
"""
    for src in analysis_data["sources_cited"]:
        memo_md += f"* {src}\n"
        
    # 3. Write memo to outputs/
    safe_name = "".join(x for x in name if x.isalnum() or x in " -_").strip().replace(" ", "_").lower()
    file_path = OUTPUT_DIR / f"{safe_name}_memo.md"
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(memo_md)
        
    print(f"[+] Saved memo to: {file_path}")
    return str(file_path)

def json_serialize_scores(scores: list) -> str:
    """Helper to serialize scores list for prompt context."""
    import json
    return json.dumps(scores, indent=2)

def datetime_date_today() -> str:
    """Helper to return current date in ISO format."""
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d")

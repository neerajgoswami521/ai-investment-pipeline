import json
from pydantic import BaseModel, Field
from typing import List, Optional
from pipeline.llm import LLMClient
from pipeline.scraper import scrape_homepage_and_extract_info, search_ddg
from pipeline.config import INVESTMENT_THESIS

class DimensionScore(BaseModel):
    dimension_name: str = Field(..., description="Name of the thesis dimension (must correspond to one of: B2B Vertical Focus, Workflow Replacement, Traditional/Low-Digitized SMB Target, Capital Efficiency & Viability)")
    score: int = Field(..., description="Score from 0 to 100 reflecting how well the startup fits this dimension")
    rationale: str = Field(..., description="Detailed explanation/rationale referencing sources or facts")

class AnalysisReport(BaseModel):
    company_name: str = Field(..., description="Name of the startup")
    website: str = Field(..., description="Official homepage URL")
    product_summary: str = Field(..., description="Plain-language description of what they build, the workflow they automate, and how they solve the problem.")
    team_summary: str = Field(..., description="Founder backgrounds, technical depth, and prior exits. Use quotes or specific details from search results where available. If no team details are found, state 'No founder backgrounds found in public data.'")
    market_summary: str = Field(..., description="Market size indicators, competitive landscape, why now, and vertical market characteristics.")
    risks: List[str] = Field(..., description="What could kill this startup? List of technical, GTM, execution, or industry-adoption risks.")
    dimension_scores: List[DimensionScore] = Field(..., description="Evaluations for each of the core thesis dimensions.")
    sources_cited: List[str] = Field(..., description="Verifiable facts and quotes along with their source (e.g. '[Source: website] Product automates HVAC dispatching', '[Source: search] Founder was previously a Director of Eng at Uber'). Ensure every major claim has a source.")

def analyze_startup(startup: dict, client: LLMClient) -> dict:
    """
    Analysis Stage: Scrape homepage, perform external searches for founding team & funding,
    and generate a structured analysis including thesis dimensions scoring.
    """
    name = startup.get("name")
    website = startup.get("website")
    
    print(f"\n[*] Starting detailed analysis for: {name} ({website})")
    
    # 1. Scrape Homepage to get primary source information
    site_info = scrape_homepage_and_extract_info(website)
    homepage_text = site_info["raw_text"]
    
    # 2. Run external search to get team, funding, and press information
    # We query name, founders, funding to pull down external context
    search_query = f'"{name}" startup AND (founders OR funding OR linkedin OR crunchbase)'
    external_search_results = search_ddg(search_query, max_results=5)
    
    ext_lines = []
    for r in external_search_results:
        ext_lines.append(f"Title: {r['title']}\nLink: {r['link']}\nSnippet: {r['snippet']}\n")
    ext_context_dump = "\n".join(ext_lines)
    
    # 3. Assemble LLM prompt containing thesis, homepage details, and search snippets
    thesis_str = json.dumps(INVESTMENT_THESIS, indent=2)
    
    prompt = f"""
    You are a principal investment analyst at a seed-stage venture capital firm. 
    Conduct a detailed due diligence analysis on the startup: "{name}" (Website: {website}).
    
    We evaluate startups against our investment thesis:
    {thesis_str}
    
    We have collected two sources of data for your review.
    
    Source 1: Startup Homepage Scraped Markdown (First-Party Product/Company Copy)
    --- START HOMEPAGE COPY ---
    {homepage_text[:7000]}
    --- END HOMEPAGE COPY ---
    
    Source 2: External Web Search Snippets (Founders, Funding, Press, Profiles)
    --- START SEARCH DATA ---
    {ext_context_dump}
    --- END SEARCH DATA ---
    
    Conduct a highly objective, fact-driven analysis of the team, product, market, and risks.
    For each thesis dimension, score it from 0 to 100 based on how strongly the startup aligns with our criteria:
    - B2B Vertical Focus: specific niche B2B vs broad horizontal
    - Workflow Replacement: replacing labor hours vs thin wrappers / copilots
    - Traditional/Low-Digitized SMB Target: HVAC, logistics, local service, legal clinics vs tech-native developers/marketers
    - Capital Efficiency & Viability: lean scaling, clear GTM, high gross margin potential
    
    Citations are critical. For EVERY major claim (e.g. founder background, product feature, funding status), include a citation in the 'sources_cited' list. Format: '[Source: homepage/search] description of fact'.
    """
    
    print(f"[*] Analyzing data and running thesis evaluations via LLM...")
    try:
        report = client.generate_structured(
            prompt=prompt,
            response_model=AnalysisReport,
            system_instruction="You are a strict, skeptical, and highly analytical venture capital partner. You verify and cite every claim.",
            call_type="startup_analysis"
        )
    except Exception as e:
        print(f"[!] Analysis LLM call failed for {name}: {e}. Creating fallback report.")
        # Return a fallback dictionary if analysis completely fails
        return {
            "company_name": name,
            "website": website,
            "product_summary": startup.get("one_line_description", "No product details available."),
            "team_summary": startup.get("founders") or "No founder details available.",
            "market_summary": "Analysis failed.",
            "risks": ["Unable to analyze due to LLM error."],
            "dimension_scores": [],
            "sources_cited": ["Fallback created from sourcing results."],
            "overall_score": 0
        }

    # 4. Programmatically calculate the overall weighted score based on weights in config.py
    dimension_weights = {d["name"].lower().strip(): d["weight"] for d in INVESTMENT_THESIS["dimensions"]}
    weighted_score_sum = 0.0
    weight_total = 0.0
    
    analysis_data = report.model_dump()
    
    for dim_score in analysis_data["dimension_scores"]:
        name_key = dim_score["dimension_name"].lower().strip()
        matched_weight = None
        
        # Check if the generated dimension name matches or is a substring of any config dimension
        for config_name, weight in dimension_weights.items():
            if config_name in name_key or name_key in config_name:
                matched_weight = weight
                break
                
        if matched_weight is not None:
            weighted_score_sum += dim_score["score"] * matched_weight
            weight_total += matched_weight
        else:
            # Fallback to equal weight if there's a naming mismatch
            weighted_score_sum += dim_score["score"] * 25
            weight_total += 25
            
    overall_score = int(weighted_score_sum / weight_total + 0.5) if weight_total > 0 else 0
    analysis_data["overall_score"] = overall_score
    
    print(f"[*] Scored {name}: {overall_score}/100")
    return analysis_data

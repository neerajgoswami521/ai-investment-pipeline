from pydantic import BaseModel, Field
from typing import List, Optional
from pipeline.llm import LLMClient
from pipeline.scraper import search_ddg, search_hn, scrape_homepage_and_extract_info

class CandidateStartup(BaseModel):
    name: str = Field(..., description="Name of the startup")
    website: str = Field(..., description="Official website URL (e.g. https://example.com)")
    one_line_description: str = Field(..., description="A clean, one-line summary of what the company does")
    founders: Optional[str] = Field(None, description="Names of founders and brief backgrounds, if found in the search text")
    traction_signal: str = Field(..., description="At least one freshness or traction signal (e.g. launched recently, GitHub stars, HN points, comments, launch post)")

class StartupList(BaseModel):
    startups: List[CandidateStartup]

def source_startups(query: str, client: LLMClient) -> List[dict]:
    """
    Sourcing Stage: Search DuckDuckGo and Hacker News to find candidate startups.
    Uses LLM to filter, deduplicate, and output structured candidates.
    """
    print(f"[*] Starting sourcing layer for query: '{query}'")
    
    # 1. Run targeted searches
    ddg_results = search_ddg(f"'{query}' startups OR launch OR site:producthunt.com", max_results=15)
    ddg_results_2 = search_ddg(f"new startups building {query}", max_results=10)
    hn_results = search_hn(query, max_results=15)
    
    # 2. Compile results into a clean context block
    context_lines = []
    
    context_lines.append("--- HACKER NEWS RELEVANT LAUNCHES & DISCUSSIONS ---")
    for r in hn_results:
        context_lines.append(f"Title: {r['title']}\nWebsite Link: {r['link']}\nHN Thread: {r['hn_link']}\nTraction: {r['snippet']}\n")
        
    context_lines.append("--- DUCKDUCKGO SEARCH HIGHLIGHTS ---")
    for r in ddg_results + ddg_results_2:
        # Ignore obvious massive companies or news portals if possible, let LLM handle it
        context_lines.append(f"Title: {r['title']}\nLink: {r['link']}\nSnippet: {r['snippet']}\n")
        
    search_dump = "\n".join(context_lines)
    
    # 3. LLM extraction call
    prompt = f"""
    You are a sourcing analyst at a seed-stage venture capital firm. We are looking for promising early-stage startups matching: "{query}".
    
    Based on the search results below, identify 10-20 distinct early-stage startup candidates.
    For each startup, you must extract:
    1. The name of the company.
    2. The official website URL (must be the startup's own site, not a news link or HN link).
    3. A clear one-line description of what they build.
    4. Founder name(s) and background if explicitly mentioned.
    5. A freshness or traction signal (e.g. 'Launched on HN with 45 points', 'Active GitHub repo found', 'Featured in recent article').
    
    CRITICAL: Avoid listing mature horizontal giants (e.g., OpenAI, Anthropic, Microsoft, Slack, Zoom). We only want early-stage or seed-stage startups matching the query.
    
    Search Results Data:
    {search_dump}
    """
    
    print("[*] Parsing search results with LLM to extract candidates...")
    try:
        parsed_response = client.generate_structured(
            prompt=prompt,
            response_model=StartupList,
            system_instruction="You are an expert VC associate specializing in structured startup extraction and signals intelligence.",
            call_type="sourcing_search_extract"
        )
    except Exception as e:
        print(f"[!] Error extracting candidates via LLM: {e}. Falling back to empty candidate list.")
        return []

    # 4. Deduplicate candidates by website domain
    seen_domains = set()
    deduped_candidates = []
    
    for startup in parsed_response.startups:
        url = startup.website.strip().lower()
        if not url:
            continue
            
        # Basic domain extraction to avoid duplicate subpages
        domain = url.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
        
        if domain not in seen_domains:
            seen_domains.add(domain)
            deduped_candidates.append(startup.model_dump())
            
    print(f"[*] Sourced {len(deduped_candidates)} unique candidate startups.")
    return deduped_candidates

def source_from_urls(urls: List[str], client: LLMClient) -> List[dict]:
    """
    Sourcing Stage (Alternative): Takes direct URLs, scrapes homepages,
    and returns candidates.
    """
    print(f"[*] Sourcing directly from {len(urls)} URLs...")
    candidates = []
    
    for url in urls:
        url = url.strip()
        if not url:
            continue
            
        site_info = scrape_homepage_and_extract_info(url)
        if site_info["is_error"]:
            print(f"[!] Scraper failed for {url}. Creating fallback candidate.")
            candidates.append({
                "name": url.split("//")[-1].split("/")[0],
                "website": url,
                "one_line_description": "Scrape failed: Homepage was unreachable or blocked.",
                "founders": None,
                "traction_signal": "Provided as direct URL input"
            })
            continue
            
        prompt = f"""
        Extract the startup details from this homepage scraped text:
        URL: {url}
        
        Scraped text content:
        {site_info['raw_text'][:5000]}
        """
        
        try:
            startup_details = client.generate_structured(
                prompt=prompt,
                response_model=CandidateStartup,
                system_instruction="Extract startup name, website, and a concise description from homepage copy.",
                call_type="sourcing_url_extract"
            )
            data = startup_details.model_dump()
            # If the LLM failed to find a traction signal, set a default
            if not data.get("traction_signal"):
                data["traction_signal"] = "Direct URL input"
            candidates.append(data)
        except Exception as e:
            print(f"[!] Error parsing details for {url}: {e}")
            candidates.append({
                "name": url.split("//")[-1].split("/")[0],
                "website": url,
                "one_line_description": "Failed to parse homepage details.",
                "founders": None,
                "traction_signal": "Provided as direct URL input"
            })
            
    return candidates

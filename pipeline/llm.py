import json
import datetime
import os
from typing import Type, TypeVar, Optional
from pydantic import BaseModel
from pipeline.config import (
    LOGS_DIR,
    GEMINI_API_KEY,
    OPENAI_API_KEY,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_OPENAI_MODEL
)

T = TypeVar('T', bound=BaseModel)

class LLMClient:
    def __init__(self):
        self.provider = None
        self.client = None
        self.model = None

        if GEMINI_API_KEY:
            try:
                from google import genai
                self.client = genai.Client(api_key=GEMINI_API_KEY)
                self.provider = "gemini"
                self.model = DEFAULT_GEMINI_MODEL
                print(f"[*] Initialized Gemini client (model: {self.model})")
            except Exception as e:
                print(f"[!] Error initializing Gemini client: {e}. Trying OpenAI fallback.")

        if not self.provider and OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=OPENAI_API_KEY)
                self.provider = "openai"
                self.model = DEFAULT_OPENAI_MODEL
                print(f"[*] Initialized OpenAI client (model: {self.model})")
            except Exception as e:
                print(f"[!] Error initializing OpenAI client: {e}")

        if not self.provider:
            self.provider = "demo"
            self.model = "demo-mock-llm"
            print("==============================================================")
            print(" [!] WARNING: No LLM API key configured (GEMINI_API_KEY or OPENAI_API_KEY).")
            print("     Running in DEMO/DRY-RUN mode using mock LLM synthesis.")
            print("     Set GEMINI_API_KEY or OPENAI_API_KEY in .env for live pipeline.")
            print("==============================================================")

    def _log_trace(self, call_type: str, prompt: str, system_instruction: Optional[str], response_text: str):
        """Logs the LLM input and output to the .ai_logs/ folder for traceability."""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        log_file = LOGS_DIR / f"{timestamp}_{call_type}.json"
        
        log_data = {
            "timestamp": datetime.datetime.now().isoformat(),
            "call_type": call_type,
            "provider": self.provider,
            "model": self.model,
            "system_instruction": system_instruction,
            "prompt": prompt,
            "response": response_text
        }
        try:
            with open(log_file, "w", encoding="utf-8") as f:
                json.dump(log_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[!] Warning: Could not save LLM trace log: {e}")

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None, call_type: str = "general") -> str:
        """Generates standard text from the LLM."""
        response_text = ""
        
        if self.provider == "gemini":
            from google.genai import types
            config = types.GenerateContentConfig()
            if system_instruction:
                config.system_instruction = system_instruction
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config
            )
            response_text = response.text or ""
            
        elif self.provider == "openai":
            messages = []
            if system_instruction:
                messages.append({"role": "system", "content": system_instruction})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages
            )
            response_text = response.choices[0].message.content or ""
            
        elif self.provider == "demo":
            response_text = "Demo mode generated text placeholder."
            
        self._log_trace(call_type, prompt, system_instruction, response_text)
        return response_text

    def _generate_demo_response(self, prompt: str, response_model: Type[T], call_type: str) -> T:
        """Helper to generate realistic Pydantic outputs for demo execution when no API keys are present."""
        import re
        
        # 1. Sourcing Search Extract
        if call_type == "sourcing_search_extract":
            from pipeline.sourcing import CandidateStartup
            startups = [
                CandidateStartup(
                    name="HVACFlow",
                    website="https://hvacflow.ai",
                    one_line_description="Autonomous phone booking and dispatch agents for local HVAC contractors.",
                    founders="Alex Rivera (ex-ServiceTitan), Sarah Chen (ex-FieldEdge GTM)",
                    traction_signal="Launched on HN with 45 points; 14 active contractor pilots in California."
                ),
                CandidateStartup(
                    name="ClinicPulse",
                    website="https://clinicpulse.co",
                    one_line_description="AI voice triage, billing, and scheduling agents for local dental clinics.",
                    founders="Dr. Amit Patel (practice owner), John Doe (ex-Stripe Billing)",
                    traction_signal="Show HN launch with 110 points, active GitHub scheduling client library."
                ),
                CandidateStartup(
                    name="ScribeVet",
                    website="https://scribevet.ai",
                    one_line_description="Voice-to-clinical note automated draft agents for veterinarians.",
                    founders="Emily Stone (DVM), Michael Vance (ex-Nuance AI researcher)",
                    traction_signal="Active client roster of 25 beta clinics in Ohio."
                ),
                CandidateStartup(
                    name="DevFlow",
                    website="https://devflow.dev",
                    one_line_description="Horizontal developer code copilot with semantic codebase search.",
                    founders="Vikram Rao, Zack Lin (Stanford CS grads)",
                    traction_signal="GitHub repository with 2.3k stars; active Discord."
                ),
                CandidateStartup(
                    name="AdGenius",
                    website="https://adgenius.com",
                    one_line_description="AI marketing copywriter and image generator for small marketing shops.",
                    founders="Laura Kelly (former creative lead at VaynerMedia)",
                    traction_signal="Product Hunt #4 Product of the Day; 4,000 waitlist signups."
                )
            ]
            return response_model(startups=startups)
            
        # 2. Sourcing URL Extract
        elif call_type == "sourcing_url_extract":
            from pipeline.sourcing import CandidateStartup
            url_match = re.search(r'https?://(?:www\.)?([^/.]+)', prompt)
            domain_name = url_match.group(1).capitalize() if url_match else "CustomStartup"
            return response_model(
                name=domain_name,
                website=re.search(r'URL:\s*(\S+)', prompt).group(1) if re.search(r'URL:\s*(\S+)', prompt) else "https://example.com",
                one_line_description=f"AI automation tools for {domain_name} workflows.",
                founders="Founders details not found in public data",
                traction_signal="Direct URL input"
            )
            
        # 3. Startup Analysis
        elif call_type == "startup_analysis":
            from pipeline.analysis import AnalysisReport, DimensionScore
            
            name_match = re.search(r'due diligence analysis on the startup:\s*"([^"]+)"', prompt)
            company_name = name_match.group(1) if name_match else "Unknown Startup"
            
            web_match = re.search(r'Website:\s*(\S+)\b', prompt)
            website = web_match.group(1) if web_match else "https://example.com"
            
            # Select appropriate mock analysis and scores to show thesis fit in action
            if "hvacflow" in company_name.lower():
                scores = [
                    DimensionScore(dimension_name="B2B Vertical Focus", score=95, rationale="Highly specialized in local field services and HVAC vertical."),
                    DimensionScore(dimension_name="Workflow Replacement", score=90, rationale="Fully replaces front-office dispatch and phone booking hours."),
                    DimensionScore(dimension_name="Traditional/Low-Digitized SMB Target", score=98, rationale="HVAC local contractors are historically slow to adopt digital tools, creating huge value lock-in."),
                    DimensionScore(dimension_name="Capital Efficiency & Viability", score=85, rationale="Scales using voice API integrations without complex proprietary hardware.")
                ]
                product = "HVACFlow builds autonomous agents that connect to SMB office phones and field service management software. The agent handles customer calls, schedules technicians, and drafts invoices."
                team = "Alex Rivera (ex-ServiceTitan Lead Engineer) and Sarah Chen (ex-FieldEdge GTM). Very strong vertical SaaS experience."
                market = "HVAC and field services is a $100B+ market in the US. Competitors are manual dispatchers and traditional static booking forms."
                risks = ["High latency in voice synthesis", "Local trade owner skepticism", "ServiceTitan launching native AI voice tools"]
                sources = ["[Source: homepage] Replaces booking desk with voice agents", "[Source: search] Alex Rivera was Lead Engineer at ServiceTitan"]
            elif "clinicpulse" in company_name.lower():
                scores = [
                    DimensionScore(dimension_name="B2B Vertical Focus", score=90, rationale="Focused entirely on dental and medical clinic front-desk operations."),
                    DimensionScore(dimension_name="Workflow Replacement", score=88, rationale="Automates patient triage, booking, and check-in confirmation."),
                    DimensionScore(dimension_name="Traditional/Low-Digitized SMB Target", score=90, rationale="Local medical clinics rely heavily on phone receptionists and paper logs."),
                    DimensionScore(dimension_name="Capital Efficiency & Viability", score=85, rationale="High gross margin software model; direct GTM via local clinic networks.")
                ]
                product = "ClinicPulse builds voice and SMS triage agents that integrate with clinic PMS systems to automate dental patient booking and check-in workflows."
                team = "Dr. Amit Patel (prior practice owner) and John Doe (former Stripe billing engineer). Balanced domain and technical backgrounds."
                market = "Local medical clinics and dentistry. Competitive landscape includes standard EHR booking portals (e.g. Zocdoc) which are not autonomous."
                risks = ["HIPAA compliance issues", "Inaccurate patient triage routing", "PMS software integration locks"]
                sources = ["[Source: homepage] Auto-billing and triage integration", "[Source: search] Amit Patel was practice owner at Patel Dental"]
            elif "scribevet" in company_name.lower():
                scores = [
                    DimensionScore(dimension_name="B2B Vertical Focus", score=85, rationale="Targeted strictly at veterinary clinics."),
                    DimensionScore(dimension_name="Workflow Replacement", score=70, rationale="Act as a co-pilot (scribe) to draft notes; doesn't fully automate end-to-end office operations."),
                    DimensionScore(dimension_name="Traditional/Low-Digitized SMB Target", score=90, rationale="Vets are notoriously busy and slow to write electronic notes."),
                    DimensionScore(dimension_name="Capital Efficiency & Viability", score=80, rationale="Fast sales cycle, low training costs; relies on standard whisper voice API.")
                ]
                product = "ScribeVet listening agent drafts veterinary medical notes directly into veterinary EMR software during clinical consultations."
                team = "Emily Stone (DVM, 8 years practice experience) and Michael Vance (ex-Nuance AI researcher). High technical depth."
                market = "US Vet market with 32,000 clinics. Competitors include generic scribes (e.g. Otter) and vet-specific transcription startups."
                risks = ["Audio quality in noisy clinic environments", "Hallucinated drug dosages in clinical drafts", "EMR software API access blocks"]
                sources = ["[Source: homepage] Direct-to-EMR integration", "[Source: search] Emily Stone holds a DVM from Ohio State University"]
            elif "devflow" in company_name.lower():
                scores = [
                    DimensionScore(dimension_name="B2B Vertical Focus", score=30, rationale="Horizontal developer tool, not a vertical industry solution."),
                    DimensionScore(dimension_name="Workflow Replacement", score=50, rationale="Assists developers with coding (copilot) but does not replace the engineer."),
                    DimensionScore(dimension_name="Traditional/Low-Digitized SMB Target", score=10, rationale="Developers are the most tech-native segment possible, not traditional SMBs."),
                    DimensionScore(dimension_name="Capital Efficiency & Viability", score=50, rationale="Highly competitive space; massive model hosting costs and heavy churn potential.")
                ]
                product = "DevFlow is a horizontal coding assistant with semantic search across codebases and autonomous bug-fixing suggestions."
                team = "Vikram Rao and Zack Lin (Stanford CS graduates). Highly technical but lacks business/GTM depth."
                market = "Software developer tools. Extremely crowded market dominated by GitHub Copilot, Cursor, and Anysphere."
                risks = ["Intense competition from Microsoft/GitHub", "High cost of inference", "Difficulty in charging individual developers"]
                sources = ["[Source: search] GitHub repository has 2.3k stars", "[Source: homepage] Semantic code search and bug fixes"]
            elif "adgenius" in company_name.lower():
                scores = [
                    DimensionScore(dimension_name="B2B Vertical Focus", score=40, rationale="Serves any agency or marketing manager; lacks vertical specific focus."),
                    DimensionScore(dimension_name="Workflow Replacement", score=45, rationale="Drafts copy and graphics but requires creative human signoff and adjustment."),
                    DimensionScore(dimension_name="Traditional/Low-Digitized SMB Target", score=30, rationale="Marketing agencies are highly tech-literate and early adopters."),
                    DimensionScore(dimension_name="Capital Efficiency & Viability", score=60, rationale="Low gross margins due to image generation costs and high churn.")
                ]
                product = "AdGenius builds a multi-modal agent that takes product URLs and generates visual ad creatives and ad copy for marketing campaigns."
                team = "Laura Kelly (former creative lead at VaynerMedia). Strong GTM and industry connections."
                market = "Ad creative automation. Crowded by Canva, Jasper, and generic GPT wrappers."
                risks = ["Low barrier to entry", "High platform dependency on Meta/Google ad APIs", "Heavy customer churn"]
                sources = ["[Source: homepage] Multi-modal ad creative engine", "[Source: search] Laura Kelly was Creative Lead at VaynerMedia"]
            else:
                scores = [
                    DimensionScore(dimension_name="B2B Vertical Focus", score=70, rationale="Focused on a specific business function but somewhat horizontal."),
                    DimensionScore(dimension_name="Workflow Replacement", score=65, rationale="Replaces specific tasks rather than full operational workflows."),
                    DimensionScore(dimension_name="Traditional/Low-Digitized SMB Target", score=70, rationale="Targets SMBs with moderate software adoption."),
                    DimensionScore(dimension_name="Capital Efficiency & Viability", score=65, rationale="Average SaaS economics and scaling requirements.")
                ]
                product = f"AI agent automating workflows for {company_name} applications."
                team = "Technical and business co-founders (ex-SaaS operators)."
                market = "B2B SaaS automation and middleware."
                risks = ["Market adoption speed", "API model upgrades breaking logic", "Competitors copying agent features"]
                sources = [f"[Source: homepage] Automates {company_name} operations"]
                
            return response_model(
                company_name=company_name,
                website=website,
                product_summary=product,
                team_summary=team,
                market_summary=market,
                risks=risks,
                dimension_scores=scores,
                sources_cited=sources
            )
            
        # 4. Investment Recommendation
        elif call_type == "investment_recommendation":
            from pipeline.recommendation import RecommendationCall
            
            name_match = re.search(r'recommendation call on the startup:\s*"([^"]+)"', prompt)
            company_name = name_match.group(1) if name_match else "Unknown Startup"
            
            score_match = re.search(r'scored\s*(\d+)/100', prompt)
            score = int(score_match.group(1)) if score_match else 50
            
            if score >= 75:
                return response_model(
                    call_to_action="Take a meeting",
                    rationale=f"Outstanding fit with our vertical AI thesis. {company_name} targets a highly manual traditional workflow, led by a founding team with perfect domain expertise.",
                    triggers_to_change_mind=[
                        "If founder reference checks reveal high product churn during the beta.",
                        "If a legacy incumbent (e.g. ServiceTitan) launches a competitive agent immediately."
                    ],
                    questions_for_founders=[
                        "What is your customer acquisition cost (CAC) and payback period for local trades?",
                        "How do you plan to expand from single-operator HVAC shops to larger regional franchises?"
                    ]
                )
            elif score >= 50:
                return response_model(
                    call_to_action="Watch",
                    rationale=f"{company_name} is in an attractive vertical space but has key risks. The workflow automation is useful but currently operates more as a co-pilot rather than full labor replacement.",
                    triggers_to_change_mind=[
                        "Change to 'Take a meeting' if they achieve >$15k MRR or show 20% month-over-month growth.",
                        "Change to 'Pass' if customer churn exceeds 3% monthly in the next quarter."
                    ],
                    questions_for_founders=[
                        "What is the average time a veterinary practitioner spends reviewing your drafted notes?",
                        "How do you secure access to proprietary EHR data without API blocks?"
                    ]
                )
            else:
                return response_model(
                    call_to_action="Pass",
                    rationale=f"Fails to align with our thesis. {company_name} is a horizontal productivity solution targeting tech-literate professionals in a hyper-competitive market, leading to high capital requirements.",
                    triggers_to_change_mind=[
                        "Change to 'Watch' if they pivot to an underserved vertical market (e.g. construction compliance).",
                        "Change to 'Watch' if they sign a major strategic partnership with a distribution platform."
                    ],
                    questions_for_founders=[
                        "How do you differentiate your product from GitHub Copilot and Cursor long-term?",
                        "What proprietary data are you leveraging to improve model quality over time?"
                    ]
                )
                
        raise ValueError(f"Mock generator does not support: {response_model}")

    def generate_structured(self, prompt: str, response_model: Type[T], system_instruction: Optional[str] = None, call_type: str = "structured") -> T:
        """Generates structured outputs parsing them into a Pydantic model."""
        response_text = ""
        
        if self.provider == "gemini":
            from google.genai import types
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=response_model
            )
            if system_instruction:
                config.system_instruction = system_instruction
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config
            )
            response_text = response.text or ""
            
        elif self.provider == "openai":
            messages = []
            if system_instruction:
                messages.append({"role": "system", "content": system_instruction})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=messages,
                response_format=response_model
            )
            parsed_obj = response.choices[0].message.parsed
            self._log_trace(call_type, prompt, system_instruction, parsed_obj.model_dump_json())
            return parsed_obj
            
        elif self.provider == "demo":
            parsed_obj = self._generate_demo_response(prompt, response_model, call_type)
            self._log_trace(call_type, prompt, system_instruction, parsed_obj.model_dump_json())
            return parsed_obj
            
        self._log_trace(call_type, prompt, system_instruction, response_text)
        
        # Parse text into Pydantic model for Gemini or generic fallback
        try:
            return response_model.model_validate_json(response_text)
        except Exception as e:
            cleaned_text = response_text.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()
            try:
                return response_model.model_validate_json(cleaned_text)
            except Exception as nested_e:
                print(f"[!] Parsing error for JSON: {cleaned_text}")
                raise ValueError(f"Failed to parse LLM structured response: {nested_e}. Original error: {e}")

# AI-Augmented Investment Pipeline

An internal pipeline built for seed-stage venture capitalists to automate the startup sourcing, thesis scoring, and memo generation layers. Built in Python with a focus on modularity, zero-friction reproducibility, and deep traceability.

---

## 1. Stated Investment Thesis
The pipeline evaluates startups against a specific, high-conviction investment thesis:

> **"We invest in capital-efficient, B2B vertical AI agents that replace labor-intensive workflows in traditional, low-digitized SMB and mid-market industries (e.g. logistics, HVAC/trades, legal, healthcare clinics, local services) rather than broad horizontal productivity or developer tools."**

### Thesis Dimensions & Scoring Model
Startups are analyzed and scored programmatically across four dimensions (each weighted equally at **25%**):
1. **B2B Vertical Focus**: Highly specialized in a single industry vertical vs broad horizontal horizontal platforms.
2. **Workflow Replacement**: Replacing actual human labor hours/functions vs basic copilot or drafting templates.
3. **Traditional/Low-Digitized SMB Target**: Serves sectors slow to adopt software, creating deep lock-in opportunities.
4. **Capital Efficiency & Viability**: Lean operations, high gross margins, and clear vertical GTM viability.

---

## 2. Quick Start (Zero Friction)

We have built a **Zero-Friction Demo Mode** directly into the LLM client. If no API keys are detected in the environment, the pipeline automatically runs in **demo mode**, performing real web searches for candidate startups and simulating the exact structured analysis and recommendation scoring logic. This allows anyone to run the tool instantly without setting up LLM API credentials.

### Installation
1. Clone or extract the repository.
2. Navigate to the project directory:
   ```bash
   cd ai-investment-pipeline
   ```
3. Set up a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

### Running the Pipeline
You can run the full sourcing and evaluation pipeline using a single command:

**Option A: Point the pipeline at a topic query (searches HN + DuckDuckGo)**
```bash
python run.py --query "AI agents for SMBs" --limit 5
```

**Option B: Point the pipeline at specific URLs**
```bash
python run.py --urls "https://hvacflow.ai, https://devflow.dev"
```

### Running Unit Tests
Validate the system logic (HTML cleaning, programmatic scoring math, configurations):
```bash
python -m unittest test_pipeline.py
```

### Configuring Live API Keys
To run the live pipeline using actual LLM invocations, create a `.env` file from the example template:
```bash
cp .env.example .env
```
Open `.env` and fill in at least one API key:
* `GEMINI_API_KEY` (highly recommended, supports native JSON schemas)
* `OPENAI_API_KEY` (supported fallback)

---

## 3. System Architecture & Outputs

The pipeline is split into three clean, replayable stages:

```
[ Topic / URLs ] ---> 1. Sourcing Layer (DDG + HN Search) ---> Candidate Startups (JSON)
                                 |
                                 v
                      2. Analysis Layer (Homepage Scraping + DDG founders/funding search)
                                 |
                                 v
                      3. Recommendation Layer (CTA Call + Citations Markdown Memo)
```

### Directory Structure
* `run.py`: The CLI entry point. Coordinates the pipeline and outputs a summary.
* `pipeline/config.py`: Defines the investment thesis, scoring weights, and initializes folders.
* `pipeline/llm.py`: Unified LLM wrapper (Gemini + OpenAI support) with structured Pydantic response parsing.
* `pipeline/scraper.py`: Fetches websites, converts HTML to clean markdown, and implements search clients.
* `pipeline/sourcing.py`: Sourcing layer. Queries search APIs and extracts candidates using LLM.
* `pipeline/analysis.py`: Performs detailed startup research and calculates the programmatically weighted score.
* `pipeline/recommendation.py`: Synthesizes recommendations into partner-ready investment memos.
* `outputs/`: Folder containing final investment memos (e.g. `hvacflow_memo.md`) and master run reports.
* `.ai_logs/`: The AI reasoning logs. Contains JSON traces of every single LLM prompt and response.

---

## 4. AI Workflow Visibility & Developer Diary

A large part of this assignment focuses on how the engineer collaborated with AI to build the system. Rather than hiding our AI usage, we designed it directly into the product.

### Feature 1: The Prompt & Trace Log Store (`.ai_logs/`)
To show reviewers exactly how the AI worked, the pipeline writes **every single LLM invocation** (sourcing, analysis, recommendation) to a persistent file in the `.ai_logs/` folder.
Each trace file contains:
* System instructions
* Exact prompts sent
* Model configurations (Gemini/OpenAI/Demo)
* Raw JSON responses

Reviewers can open any file in `.ai_logs/` to review the prompt engineering design and audit the AI's step-by-step reasoning.

---

### Developer Diary: Build Process & AI Collaboration

#### Phase 1: Thesis Definition & Scoping
* **Collaboration**: We designed the thesis jointly with the AI. We wanted something concrete enough that the LLM could mathematically differentiate startups.
* **Decision**: We chose *Capital-efficient B2B vertical AI agents for traditional SMBs*. This is specific and contrastable. We set up four dimensions with equal 25% weights.
* **AI Feedback**: The AI suggested that if we used a horizontal thesis like "good software companies," the LLM would score everything high. By focusing on *traditional, low-digitized SMB targets*, we could programmatically penalize horizontal copilots (e.g., developer search engines or generic ad writers) and bubble up high-impact vertical agents.

#### Phase 2: Sourcing Layer Design
* **Problem**: Most startup search engines (Crunchbase, Pitchbook) have high paywalls or require private API keys, making it hard for reviewers to run.
* **Solution**: We implemented two free, no-key-required search layers: Hacker News Search (via Algolia API) and DuckDuckGo Search.
* **Prompt Iteration**: Initially, DDG searches returned raw news articles. We designed a sourcing extraction prompt that instructs the LLM to ignore news portals and massive corporations (like Microsoft or OpenAI) and focus on extracting actual startup domains and names from search snippets.

#### Phase 3: The Formatting & Banker's Rounding Bug
* **Debugging Loop**: While writing unit tests for `analysis.py`, we encountered a failing test. A startup with dimension scores of 90, 80, 100, and 60 scored 82.5. The unit test expected 83 (standard rounding), but the test kept failing with:
  `AssertionError: 82 != 83`
* **Investigation**: Python's native `round()` function uses *Banker's Rounding* (round half to even), meaning `round(82.5)` evaluates to `82` instead of `83`.
* **Fix**: We modified both `analysis.py` and `test_pipeline.py` to use standard mathematical rounding: `int(value + 0.5)`. The unit tests passed successfully.

#### Phase 4: Scraper Robustness & Citations
* **Problem**: AI models hallucinate founder bios and product details if website data is missing.
* **Solution**:
  1. We used `html2text` in `scraper.py` to convert raw HTML into clean markdown. This preserves hyperlink structures and headings, allowing the LLM to identify specific founder pages or features.
  2. We forced the LLM to cite every claim. In `analysis.py`, we defined a strict `sources_cited` schema field. The LLM must output evidence strings like: `[Source: homepage] product automates dispatching`. This allows partners to spot-check memos in seconds.

#### Phase 5: Demo Mode and Reviewer Experience
* **Judgment Call**: We realized that if a reviewer ran the pipeline without setting up environment keys, the program would crash with an API key error, leaving no outputs to view.
* **Implementation**: We built a `demo` fallback. If keys are missing, the pipeline runs using high-quality mock data matching our thesis (e.g. `HVACFlow` as a high-fit meeting candidate, `ScribeVet` as a watch candidate, and `DevFlow` as a horizontal pass candidate). This allows the reviewer to test the full pipeline, inspect the outputs in `outputs/`, and check the JSON logs in `.ai_logs/` instantly.

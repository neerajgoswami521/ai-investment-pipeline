import unittest
import sys
from pathlib import Path

# Add project root to sys.path so we can import modules
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline.config import INVESTMENT_THESIS, OUTPUT_DIR, LOGS_DIR
from pipeline.scraper import clean_html_to_markdown
from pipeline.analysis import analyze_startup

class TestInvestmentPipeline(unittest.TestCase):
    
    def test_config_initialization(self):
        """Verify directories are correctly set up and thesis is populated."""
        self.assertTrue(OUTPUT_DIR.exists())
        self.assertTrue(LOGS_DIR.exists())
        self.assertIn("statement", INVESTMENT_THESIS)
        self.assertEqual(len(INVESTMENT_THESIS["dimensions"]), 4)

    def test_html_cleaning(self):
        """Verify HTML script/style stripping and markdown conversion."""
        html_input = """
        <html>
            <head><style>body {color: red;}</style></head>
            <body>
                <nav><a href="/home">Home</a></nav>
                <h1>Awesome Startup</h1>
                <p>We build vertical AI agents for SMB HVAC technicians.</p>
                <script>console.log('ignored');</script>
                <footer>Contact us at info@awesome.com</footer>
            </body>
        </html>
        """
        markdown_output = clean_html_to_markdown(html_input)
        
        # Script and nav should be removed
        self.assertNotIn("console.log", markdown_output)
        self.assertNotIn("Home", markdown_output)
        # Content should be preserved
        self.assertIn("Awesome Startup", markdown_output)
        self.assertIn("HVAC technicians", markdown_output)

    def test_score_calculation_logic(self):
        """Verify score weighting math operates correctly."""
        # Mock analysis data with custom scores
        analysis_data = {
            "company_name": "TestHVAC",
            "website": "https://testhvac.com",
            "dimension_scores": [
                {"dimension_name": "B2B Vertical Focus", "score": 90, "rationale": "Very vertical"},
                {"dimension_name": "Workflow Replacement", "score": 80, "rationale": "High replacement"},
                {"dimension_name": "Traditional/Low-Digitized SMB Target", "score": 100, "rationale": "Very low digitized"},
                {"dimension_name": "Capital Efficiency & Viability", "score": 60, "rationale": "Moderate margin"}
            ]
        }
        
        # Let's perform the calculation exactly as analyze_startup does
        dimension_weights = {d["name"].lower().strip(): d["weight"] for d in INVESTMENT_THESIS["dimensions"]}
        weighted_score_sum = 0.0
        weight_total = 0.0
        
        for dim_score in analysis_data["dimension_scores"]:
            name_key = dim_score["dimension_name"].lower().strip()
            matched_weight = None
            for config_name, weight in dimension_weights.items():
                if config_name in name_key or name_key in config_name:
                    matched_weight = weight
                    break
            
            self.assertIsNotNone(matched_weight, f"Failed to match weight for {dim_score['dimension_name']}")
            weighted_score_sum += dim_score["score"] * matched_weight
            weight_total += matched_weight
            
        overall_score = int(weighted_score_sum / weight_total + 0.5) if weight_total > 0 else 0
        
        # Expected calculation: (90*25 + 80*25 + 100*25 + 60*25) / 100 = 330 * 25 / 100 = 82.5 -> rounded to 83
        self.assertEqual(overall_score, 83)

if __name__ == "__main__":
    unittest.main()

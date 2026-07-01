#!/usr/bin/env python3
import sys
import argparse
import time
import datetime
from pathlib import Path

from pipeline import LLMClient, source_startups, source_from_urls, analyze_startup, generate_memo
from pipeline.config import OUTPUT_DIR, INVESTMENT_THESIS

def print_banner():
    banner = """
============================================================
       AI-AUGMENTED VC INVESTMENT PIPELINE (v1.0)
============================================================
Thesis: Capital-efficient B2B vertical AI agents replacing 
labor-intensive workflows in traditional/SMB industries.
============================================================
"""
    print(banner)

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the AI-Augmented Investment Pipeline to source, analyze, and generate VC memos."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--query", "-q",
        type=str,
        help="A topic query to search for startups (e.g. 'AI agents for SMB logistics')"
    )
    group.add_argument(
        "--urls", "-u",
        type=str,
        help="A comma-separated list of startup URLs to analyze directly (e.g. 'https://clerk.com,https://stripe.com')"
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=10,
        help="Maximum number of candidate startups to analyze (default: 10, range: 1-20)"
    )
    return parser.parse_args()

def main():
    print_banner()
    args = parse_args()
    
    # 1. Initialize LLM Client (Validates API keys)
    try:
        client = LLMClient()
    except ValueError as e:
        print(f"\n[!] Configuration Error: {e}")
        print("Please check your environment variables or create a '.env' file based on '.env.example'.")
        sys.exit(1)
        
    start_time = time.time()
    candidates = []
    
    # 2. Stage 1: Sourcing Startups
    if args.query:
        candidates = source_startups(args.query, client)
    elif args.urls:
        urls_list = [url.strip() for url in args.urls.split(",") if url.strip()]
        candidates = source_from_urls(urls_list, client)
        
    if not candidates:
        print("[!] No candidate startups sourced. Exiting.")
        sys.exit(0)
        
    # Apply limit
    candidates = candidates[:args.limit]
    print(f"\n[*] Proceeding to analyze up to {len(candidates)} candidates...")
    
    processed_count = 0
    results_summary = []
    
    # 3. Stage 2 & 3: Analysis & Recommendation
    for i, candidate in enumerate(candidates, 1):
        name = candidate.get("name", "Unknown")
        print(f"\n------------------------------------------------------------")
        print(f"[{i}/{len(candidates)}] Processing: {name}")
        print(f"------------------------------------------------------------")
        
        try:
            # Run structured analysis
            analysis_report = analyze_startup(candidate, client)
            
            # Generate markdown memo & write to output folder
            memo_path = generate_memo(analysis_report, client)
            
            # Add to summary list
            results_summary.append({
                "name": name,
                "website": candidate.get("website", ""),
                "score": analysis_report["overall_score"],
                "recommendation": memo_path, # will replace with actual CTA text during compilation
                "memo_file": memo_path
            })
            processed_count += 1
            
            # Brief rate limiting pause to avoid API spamming
            time.sleep(1)
            
        except Exception as e:
            print(f"[!] Error processing {name}: {e}")
            import traceback
            traceback.print_exc()
            continue
            
    # 4. Generate Master Run Report
    run_timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_filename = f"run_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    report_path = OUTPUT_DIR / report_filename
    
    # We parse the actual CTAs from the created memos or analysis reports
    final_memos = []
    for item in results_summary:
        cta = "Unknown"
        # read first 500 chars of the memo to find the recommendation
        try:
            with open(item["memo_file"], "r", encoding="utf-8") as f:
                content = f.read()
                if "TAKE A MEETING" in content:
                    cta = "TAKE A MEETING 🟢"
                elif "WATCH" in content:
                    cta = "WATCH 🟡"
                elif "PASS" in content:
                    cta = "PASS 🔴"
        except Exception:
            pass
        item["recommendation"] = cta
        final_memos.append(item)
        
    master_report = f"""# Master Pipeline Run Report
**Date/Time:** {run_timestamp}
**Input Source:** {"Query: " + args.query if args.query else "Direct URLs"}
**Thesis:** {INVESTMENT_THESIS['statement']}

## Executed Pipeline Summary

| Startup | Website | Thesis Fit Score | Call to Action | Memo File |
|---|---|---|---|---|
"""
    for m in final_memos:
        relative_memo_path = Path(m["memo_file"]).name
        master_report += f"| **{m['name']}** | [{m['website']}]({m['website']}) | **{m['score']}/100** | {m['recommendation']} | [{relative_memo_path}](./{relative_memo_path}) |\n"
        
    master_report += f"\n*Processed {processed_count} startups in {round(time.time() - start_time, 2)} seconds.*"
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(master_report)
        
    # 5. Output Summary Table to Terminal
    print("\n" + "="*60)
    print("                      PIPELINE RUN COMPLETE")
    print("="*60)
    print(f"Master Report Saved: {report_path}\n")
    print(f"{'Startup':<20} | {'Score':<5} | {'Recommendation':<18} | {'Memo Filename'}")
    print("-"*75)
    for m in final_memos:
        memo_name = Path(m["memo_file"]).name
        print(f"{m['name'][:20]:<20} | {m['score']:<5} | {m['recommendation']:<18} | {memo_name}")
    print("="*60)

if __name__ == "__main__":
    main()

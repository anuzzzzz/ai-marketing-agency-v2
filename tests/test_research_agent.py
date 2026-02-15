"""
AI Marketing Agency - Research Agent Test
==========================================
Test the Research Agent with sample briefs
"""

import asyncio
import json
from pathlib import Path

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.research_agent import ResearchAgent
import config


# Sample briefs for testing - all India market
SAMPLE_BRIEFS = {
    "chai_brand": {
        "project_type": "new_brand",
        "product_description": "premium chai tea brand",
        "market": "India",  # Added market
        "price_point": "premium",
        "specific_price": "₹500 per 100g",
        "sales_channels": ["D2C", "Retail stores"],
        "competitors": ["Vahdam", "Teabox", "Chaayos"],
        "differentiator": "Single-origin leaves with modern minimal design",
        "ideal_customer": {
            "name": "Priya",
            "age": "32",
            "job": "Product Designer",
            "city": "Bangalore"
        },
        "brand_film": {
            "film": "Grand Budapest Hotel",
            "why": "The precision, the color, the whimsy but with substance"
        },
        "brand_personality": "Sophisticated but approachable",
        "admired_brands": [
            {"brand": "Aesop", "why": "Ingredient-led, intellectual"},
            {"brand": "Blue Bottle Coffee", "why": "Minimal, quality-focused"}
        ],
        "brand_anti_feel": "Traditional, ethnic, grandmother's kitchen",
        "unexpected_element": "Chai that feels Scandinavian"
    },
    
    "skincare_brand": {
        "project_type": "new_brand",
        "product_description": "clean skincare brand for men",
        "market": "India",  # Added market
        "price_point": "mid_market",
        "specific_price": "₹800 per product",
        "sales_channels": ["D2C", "Marketplaces"],
        "competitors": ["Minimalist", "Bombay Shaving Company", "Ustraa"],
        "differentiator": "Dermatologist-developed, no fragrance, simple routines",
        "ideal_customer": {
            "name": "Rahul",
            "age": "28",
            "job": "Software Engineer",
            "city": "Pune"
        },
        "brand_film": {
            "film": "Fight Club",
            "why": "No-nonsense, direct, masculine without being aggressive"
        },
        "brand_personality": "Your smart friend who happens to know about skincare",
        "admired_brands": [
            {"brand": "Ordinary", "why": "Transparent, science-led"},
            {"brand": "Hims", "why": "Modern approach to men's health"}
        ],
        "brand_anti_feel": "Metrosexual, overly groomed, complicated",
        "unexpected_element": "Skincare for men who don't want to think about skincare"
    },
    
    "furniture_brand": {
        "project_type": "new_brand",
        "product_description": "sustainable furniture for small apartments",
        "market": "India",  # Added market
        "price_point": "mid_market",
        "specific_price": "₹15000-50000 per piece",
        "sales_channels": ["D2C", "Experience centers"],
        "competitors": ["Urban Ladder", "Pepperfry", "IKEA"],
        "differentiator": "Modular, space-saving, moves with you",
        "ideal_customer": {
            "name": "Ananya",
            "age": "26",
            "job": "Marketing Manager",
            "city": "Mumbai"
        },
        "brand_film": {
            "film": "Her",
            "why": "Warm tech, soft futurism, human-centered"
        },
        "brand_personality": "The friend who makes small spaces feel intentional",
        "admired_brands": [
            {"brand": "Muji", "why": "Thoughtful simplicity"},
            {"brand": "Floyd", "why": "Modern, moves with you"}
        ],
        "brand_anti_feel": "Cheap, disposable, showroom-y",
        "unexpected_element": "Furniture that celebrates small living instead of apologizing for it"
    }
}


async def test_research_agent(brief_name: str = "chai_brand"):
    """Test the Research Agent with a sample brief."""
    
    print(f"\n{'='*60}")
    print(f"TESTING RESEARCH AGENT")
    print(f"Brief: {brief_name}")
    print(f"{'='*60}\n")
    
    # Validate config
    try:
        config.validate_config()
        print("✓ Configuration validated")
    except ValueError as e:
        print(f"✗ Configuration error: {e}")
        print("\nPlease create a .env file with your API keys.")
        print("Copy .env.example to .env and fill in the values.")
        return
    
    # Get sample brief
    brief = SAMPLE_BRIEFS.get(brief_name)
    if not brief:
        print(f"✗ Unknown brief: {brief_name}")
        print(f"Available: {list(SAMPLE_BRIEFS.keys())}")
        return
    
    # Create minimal state
    state = {
        "client_brief": brief,
        "thread_id": f"test_{brief_name}",
        "status": "in_progress",
        "current_step": "research"
    }
    
    # Run research agent
    agent = ResearchAgent()
    
    print(f"\nMarket: {brief.get('market', 'Not specified')}")
    print("\nStarting research...")
    print("-" * 40)
    
    try:
        result = await agent.run(state)
        
        print("\n" + "="*60)
        print("RESEARCH BRIEF OUTPUT")
        print("="*60 + "\n")
        
        research_brief = result.get("research_brief", {})
        
        # Pretty print the result
        print(json.dumps(research_brief, indent=2))
        
        # Save to file for review
        output_path = config.DATA_DIR / f"test_output_{brief_name}.json"
        with open(output_path, "w") as f:
            json.dump(research_brief, f, indent=2)
        
        print(f"\n✓ Output saved to: {output_path}")
        
        # Summary stats
        print("\n" + "-"*40)
        print("SUMMARY")
        print("-"*40)
        
        if research_brief:
            cat = research_brief.get("category_analysis", {})
            print(f"Competitors found: {cat.get('total_competitors_found', 'N/A')}")
            print(f"Market saturation: {cat.get('market_saturation', 'N/A')}")
            
            success = research_brief.get("success_patterns", {}).get("what_works", [])
            print(f"Success patterns: {len(success)}")
            
            cliches = research_brief.get("cliches_to_avoid", {})
            visual_cliches = len(cliches.get("visual", []))
            verbal_cliches = len(cliches.get("verbal", []))
            print(f"Clichés identified: {visual_cliches} visual, {verbal_cliches} verbal")
            
            white_space = research_brief.get("white_space", [])
            print(f"White space opportunities: {len(white_space)}")
            
            ref = research_brief.get("reference_extraction")
            print(f"Film reference extracted: {'Yes' if ref else 'No'}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()


async def test_all_briefs():
    """Test Research Agent with all sample briefs."""
    for brief_name in SAMPLE_BRIEFS.keys():
        await test_research_agent(brief_name)
        print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        brief_name = sys.argv[1]
        if brief_name == "all":
            asyncio.run(test_all_briefs())
        else:
            asyncio.run(test_research_agent(brief_name))
    else:
        print("Usage: python test_research_agent.py [brief_name|all]")
        print(f"Available briefs: {list(SAMPLE_BRIEFS.keys())}")
        print("\nRunning default (chai_brand)...")
        asyncio.run(test_research_agent("chai_brand"))

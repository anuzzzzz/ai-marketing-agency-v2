"""
AI Marketing Agency - Full Workflow Test
=========================================
Test the complete 3-agent workflow:
1. ResearchNamingAgent (research + names + validation)
2. BrandCreativeAgent (content + design)
3. AccountManagerAgent (after approval)
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph import run_workflow, resume_workflow, get_workflow_state
import config


# Sample briefs for testing
SAMPLE_BRIEFS = {
    "chai_brand": {
        "project_type": "new_brand",
        "product_description": "premium chai tea brand",
        "market": "India",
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
        "unexpected_element": "Chai that feels Scandinavian",
        "design_direction": ["Minimal", "Premium/Luxurious"],
        "colors_love": "Deep greens, cream, copper accents",
        "colors_hate": "Orange, bright red, gold",
        "typography_feel": "Modern / Sans-serif / Clean",
        "imagery_style": "Photography (real products/people)",
        "must_exclude_words": "authentic, traditional, masala, desi",
        "domain_requirements": [".com required", ".in acceptable"],
        "budget_tier": "growth"
    },
    
    "skincare_brand": {
        "project_type": "new_brand",
        "product_description": "clean skincare brand for men",
        "market": "India",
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
        "unexpected_element": "Skincare for men who don't want to think about skincare",
        "design_direction": ["Minimal", "Bold"],
        "colors_love": "Black, white, navy",
        "colors_hate": "Pink, pastels, gold",
        "typography_feel": "Modern / Sans-serif / Clean",
        "imagery_style": "Photography (real products/people)",
        "must_exclude_words": "glow, radiant, pamper, indulge",
        "domain_requirements": [".com required", ".in acceptable"],
        "budget_tier": "growth"
    },
    
    "furniture_brand": {
        "project_type": "new_brand",
        "product_description": "sustainable furniture for small apartments",
        "market": "India",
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
        "unexpected_element": "Furniture that celebrates small living instead of apologizing for it",
        "design_direction": ["Minimal", "Playful"],
        "colors_love": "Warm wood tones, soft whites, terracotta",
        "colors_hate": "Black, chrome, industrial gray",
        "typography_feel": "Modern / Sans-serif / Clean",
        "imagery_style": "Photography (real products/people)",
        "must_exclude_words": "affordable, budget, compact",
        "domain_requirements": [".com required", ".in acceptable"],
        "budget_tier": "growth"
    }
}


async def test_full_workflow(brief_name: str = "chai_brand", require_approval: bool = True):
    """Test the complete 3-agent workflow."""
    
    print(f"\n{'='*70}")
    print(f"TESTING FULL 3-AGENT WORKFLOW")
    print(f"Brief: {brief_name}")
    print(f"Human gate: {'ENABLED' if require_approval else 'DISABLED'}")
    print(f"{'='*70}\n")
    
    # Validate config
    try:
        config.validate_config()
        print("✓ Configuration validated\n")
    except ValueError as e:
        print(f"✗ Configuration error: {e}")
        print("\nPlease create a .env file with your API keys.")
        return
    
    # Get sample brief
    brief = SAMPLE_BRIEFS.get(brief_name)
    if not brief:
        print(f"✗ Unknown brief: {brief_name}")
        print(f"Available: {list(SAMPLE_BRIEFS.keys())}")
        return
    
    # Run workflow
    thread_id = f"test_{brief_name}_{datetime.now().strftime('%H%M%S')}"
    
    try:
        thread_id, state = await run_workflow(
            client_brief=brief,
            thread_id=thread_id,
            require_approval=require_approval
        )
        
        # Save intermediate output
        output_data = {
            "thread_id": thread_id,
            "status": state.values.get("status"),
            "current_step": state.values.get("current_step"),
            "research_brief": state.values.get("research_brief"),
            "validated_names": state.values.get("validated_names"),
            "killed_names": state.values.get("killed_names"),
            "brand_package": state.values.get("brand_package")
        }
        
        output_path = config.DATA_DIR / f"test_output_{brief_name}_full.json"
        with open(output_path, "w") as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"\n✓ Output saved to: {output_path}")
        
        # Print summary
        print_summary(state.values)
        
        # If human gate is enabled, show how to resume
        if require_approval and state.values.get("status") == "pending_approval":
            print(f"\n{'='*70}")
            print("TO RESUME AFTER CD APPROVAL:")
            print(f"{'='*70}")
            print(f"""
# In Python:
from graph import resume_workflow
import asyncio

# Simple approval (no edits)
asyncio.run(resume_workflow('{thread_id}'))

# With CD edits
cd_edits = {{
    "edited_by": "Creative Director",
    "changes_made": ["Refined taglines", "Adjusted color palette"],
    "notes_for_client": "Strong direction, minor refinements made"
}}
asyncio.run(resume_workflow('{thread_id}', cd_edits))
""")
        
        return thread_id, state
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def print_summary(state_values: dict):
    """Print a summary of the workflow output."""
    
    print(f"\n{'='*70}")
    print("WORKFLOW SUMMARY")
    print(f"{'='*70}")
    
    print(f"\nStatus: {state_values.get('status')}")
    print(f"Current step: {state_values.get('current_step')}")
    
    # Research summary
    research = state_values.get("research_brief", {})
    if research:
        cat = research.get("category_analysis", {})
        print(f"\nRESEARCH:")
        print(f"  Competitors found: {cat.get('total_competitors_found', 'N/A')}")
        print(f"  Market saturation: {cat.get('market_saturation', 'N/A')}")
        
        cliches = research.get("cliches_to_avoid", {})
        print(f"  Clichés identified: {len(cliches.get('visual', []))} visual, {len(cliches.get('verbal', []))} verbal, {len(cliches.get('naming', []))} naming")
        
        tension = research.get("tension_suggestion", {})
        if tension:
            print(f"  Tension: {tension.get('paradox', 'N/A')}")
    
    # Names summary
    validated = state_values.get("validated_names", [])
    killed = state_values.get("killed_names", [])
    
    print(f"\nNAMES:")
    print(f"  Validated: {len(validated)}")
    print(f"  Killed: {len(killed)}")
    
    if validated:
        print(f"\n  Validated names:")
        for name in validated[:5]:
            status = name.get("validation", {}).get("status", "unknown")
            print(f"    - {name.get('name')} [{status}]")
    
    if killed:
        print(f"\n  Killed names (trademark conflicts):")
        for name in killed[:3]:
            reason = name.get("validation", {}).get("reason", "unknown")
            print(f"    - {name.get('name')}: {reason}")
    
    # Brand package summary
    package = state_values.get("brand_package", {})
    if package:
        print(f"\nBRAND PACKAGE:")
        print(f"  Brand story: {len(package.get('brand_story', ''))} chars")
        print(f"  Voice guidelines: {'Yes' if package.get('voice_guidelines') else 'No'}")
        print(f"  Color palette: {'Yes' if package.get('color_palette') else 'No'}")
        print(f"  Typography: {'Yes' if package.get('typography') else 'No'}")
        print(f"  Logomark concepts: {len(package.get('logomark_concepts', []))}")
        
        # Show taglines for first name
        names_with_taglines = package.get("name_options", [])
        if names_with_taglines:
            first = names_with_taglines[0]
            print(f"\n  Sample (first name):")
            print(f"    Name: {first.get('name')}")
            print(f"    Taglines: {first.get('taglines', [])}")


async def test_no_approval(brief_name: str = "chai_brand"):
    """Test workflow without human gate (straight through)."""
    return await test_full_workflow(brief_name, require_approval=False)


async def test_with_resume(brief_name: str = "chai_brand"):
    """Test workflow with approval and resume."""
    
    # First run (pauses at human gate)
    thread_id, state = await test_full_workflow(brief_name, require_approval=True)
    
    if not thread_id or state.values.get("status") != "pending_approval":
        print("Workflow did not pause for approval, skipping resume test")
        return
    
    print(f"\n{'='*70}")
    print("SIMULATING CD APPROVAL AND RESUME")
    print(f"{'='*70}\n")
    
    # Simulate CD approval
    cd_edits = {
        "edited_by": "Test CD",
        "changes_made": ["Approved all names", "Minor copy edits"],
        "notes_for_client": "Excellent direction, ready for presentation"
    }
    
    final_state = await resume_workflow(thread_id, cd_edits)
    
    print(f"\nFinal status: {final_state.values.get('status')}")
    print(f"Final output ready: {'Yes' if final_state.values.get('final_output') else 'No'}")
    
    return final_state


if __name__ == "__main__":
    import sys
    
    # Parse arguments
    brief_name = "chai_brand"
    test_mode = "approval"  # "approval", "no-approval", "resume"
    
    for arg in sys.argv[1:]:
        if arg in SAMPLE_BRIEFS:
            brief_name = arg
        elif arg == "--no-approval":
            test_mode = "no-approval"
        elif arg == "--resume":
            test_mode = "resume"
        elif arg == "all":
            brief_name = "all"
    
    print(f"Test mode: {test_mode}")
    print(f"Brief: {brief_name}")
    
    if brief_name == "all":
        # Test all briefs
        for name in SAMPLE_BRIEFS.keys():
            asyncio.run(test_full_workflow(name, require_approval=(test_mode == "approval")))
    elif test_mode == "resume":
        asyncio.run(test_with_resume(brief_name))
    elif test_mode == "no-approval":
        asyncio.run(test_no_approval(brief_name))
    else:
        asyncio.run(test_full_workflow(brief_name, require_approval=True))

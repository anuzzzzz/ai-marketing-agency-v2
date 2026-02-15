"""
AI Marketing Agency - LangGraph Workflow
=========================================
3-Agent orchestration with configurable human gate

Flow:
1. ResearchNamingAgent → research + names + validation
2. BrandCreativeAgent → content + design (validated names only)
3. [INTERRUPT for CD approval - configurable]
4. AccountManagerAgent → client-ready output
"""

import asyncio
from typing import Any, Dict
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver

from state import AgencyState, create_initial_state
from agents import (
    ResearchNamingAgent,
    BrandCreativeAgent,
    AccountManagerAgent
)
import config


# Initialize agents
research_naming_agent = ResearchNamingAgent()
brand_creative_agent = BrandCreativeAgent()
account_manager_agent = AccountManagerAgent()


# Node functions
async def research_naming_node(state: AgencyState) -> Dict[str, Any]:
    """Agent 1: Research + Naming + Validation."""
    return await research_naming_agent.run(state)


async def brand_creative_node(state: AgencyState) -> Dict[str, Any]:
    """Agent 2: Content + Design for validated names."""
    return await brand_creative_agent.run(state)


async def account_manager_node(state: AgencyState) -> Dict[str, Any]:
    """Agent 3: Client-facing output (after CD approval)."""
    return await account_manager_agent.run(state)


def build_graph() -> StateGraph:
    """Build the 3-agent LangGraph workflow."""
    
    workflow = StateGraph(AgencyState)
    
    # Add nodes
    workflow.add_node("research_naming", research_naming_node)
    workflow.add_node("brand_creative", brand_creative_node)
    workflow.add_node("account_manager", account_manager_node)
    
    # Define edges (linear flow)
    workflow.set_entry_point("research_naming")
    workflow.add_edge("research_naming", "brand_creative")
    workflow.add_edge("brand_creative", "account_manager")
    workflow.add_edge("account_manager", END)
    
    return workflow


def compile_graph(checkpoint_db: str = None, require_approval: bool = True):
    """
    Compile the graph with checkpointing and optional human gate.
    
    Args:
        checkpoint_db: Path to SQLite checkpoint database
        require_approval: If True, pause before account_manager for CD approval
                         If False, run straight through (for testing)
    """
    
    db_path = checkpoint_db or config.CHECKPOINT_DB_PATH
    memory = SqliteSaver.from_conn_string(db_path)
    
    workflow = build_graph()
    
    if require_approval:
        # Production: pause for CD review before account_manager
        app = workflow.compile(
            checkpointer=memory,
            interrupt_before=["account_manager"]
        )
        print("Graph compiled with human gate ENABLED (interrupt before account_manager)")
    else:
        # Dev/testing: run straight through
        app = workflow.compile(checkpointer=memory)
        print("Graph compiled with human gate DISABLED (straight through)")
    
    return app


# Global compiled app instance
_app = None
_require_approval = True


def get_app(require_approval: bool = True):
    """Get or create the compiled app."""
    global _app, _require_approval
    
    if _app is None or _require_approval != require_approval:
        _app = compile_graph(require_approval=require_approval)
        _require_approval = require_approval
    
    return _app


async def run_workflow(client_brief: dict, thread_id: str = None, require_approval: bool = True):
    """
    Run the workflow with a client brief.
    
    Args:
        client_brief: The client's brand brief
        thread_id: Unique ID for this workflow run
        require_approval: Whether to pause for CD approval
    
    Returns:
        tuple: (thread_id, final_state)
    """
    
    if thread_id is None:
        thread_id = f"thread_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Create initial state
    initial_state = create_initial_state(client_brief, thread_id)
    
    # Get compiled app
    workflow_app = get_app(require_approval=require_approval)
    
    # Run configuration
    config_dict = {"configurable": {"thread_id": thread_id}}
    
    print(f"\n{'='*60}")
    print(f"Starting workflow - Thread: {thread_id}")
    print(f"Human gate: {'ENABLED' if require_approval else 'DISABLED'}")
    print(f"{'='*60}\n")
    
    # Run workflow
    async for event in workflow_app.astream(initial_state, config=config_dict):
        for node_name, node_output in event.items():
            print(f"\n[{node_name}] Completed")
            if node_output.get("current_step"):
                print(f"  Next step: {node_output['current_step']}")
            if node_output.get("validated_names"):
                print(f"  Validated names: {len(node_output['validated_names'])}")
            if node_output.get("brand_package"):
                print(f"  Brand package ready: Yes")
    
    # Get final state
    final_state = workflow_app.get_state(config_dict)
    
    print(f"\n{'='*60}")
    if require_approval and final_state.values.get("status") == "pending_approval":
        print(f"Workflow PAUSED at: {final_state.values.get('current_step', 'unknown')}")
        print(f"Status: {final_state.values.get('status', 'unknown')}")
        print(f"\nAwaiting CD approval. Use resume_workflow('{thread_id}') to continue.")
    else:
        print(f"Workflow complete!")
        print(f"Status: {final_state.values.get('status', 'unknown')}")
    print(f"{'='*60}\n")
    
    return thread_id, final_state


async def resume_workflow(thread_id: str, cd_edits: dict = None):
    """
    Resume workflow after CD approval.
    
    Args:
        thread_id: The workflow thread to resume
        cd_edits: Optional edits made by CD (changes_made, notes_for_client, etc.)
    
    Returns:
        Final state after completion
    """
    
    workflow_app = get_app(require_approval=True)
    config_dict = {"configurable": {"thread_id": thread_id}}
    
    # Update state with CD approval
    update_values = {
        "cd_approved": True,
        "updated_at": datetime.now().isoformat()
    }
    
    if cd_edits:
        update_values["cd_edits"] = {
            "edited_by": cd_edits.get("edited_by", "CD"),
            "edited_at": datetime.now().isoformat(),
            "changes_made": cd_edits.get("changes_made", []),
            "notes_for_client": cd_edits.get("notes_for_client", ""),
            "edited_brand_package": cd_edits.get("edited_brand_package")
        }
        
        # If CD edited the brand package, update it
        if cd_edits.get("edited_brand_package"):
            update_values["brand_package"] = cd_edits["edited_brand_package"]
    
    workflow_app.update_state(config_dict, update_values)
    
    print(f"\n{'='*60}")
    print(f"Resuming workflow - Thread: {thread_id}")
    print(f"CD approved: Yes")
    if cd_edits:
        print(f"Edits made: {len(cd_edits.get('changes_made', []))} changes")
    print(f"{'='*60}\n")
    
    # Resume execution
    async for event in workflow_app.astream(None, config=config_dict):
        for node_name, node_output in event.items():
            print(f"\n[{node_name}] Completed")
    
    # Get final state
    final_state = workflow_app.get_state(config_dict)
    
    print(f"\n{'='*60}")
    print(f"Workflow complete!")
    print(f"Status: {final_state.values.get('status', 'unknown')}")
    print(f"{'='*60}\n")
    
    return final_state


def get_workflow_state(thread_id: str):
    """Get current state of a workflow."""
    workflow_app = get_app()
    config_dict = {"configurable": {"thread_id": thread_id}}
    return workflow_app.get_state(config_dict)


# CLI entry point for testing
if __name__ == "__main__":
    import sys
    
    # Sample brief for testing
    sample_brief = {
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
            "job": "Product Designer at a tech company",
            "city": "Bangalore",
            "typical_day": "Starts day with chai, works from home, values aesthetics",
            "values": "Quality, design, sustainability"
        },
        "problem_solved": "Chai that matches their modern lifestyle aesthetic",
        "current_alternatives": "Coffee or basic supermarket chai",
        "online_presence": ["Instagram", "LinkedIn"],
        "brand_film": {
            "film": "Grand Budapest Hotel",
            "why": "The precision, the color, the whimsy but with substance"
        },
        "brand_personality": "The person who brings interesting tea to the party and tells great stories about where it came from",
        "admired_brands": [
            {"brand": "Aesop", "why": "Ingredient-led, intellectual, beautiful"},
            {"brand": "Blue Bottle Coffee", "why": "Minimal, quality-focused"}
        ],
        "brand_anti_feel": "Traditional, ethnic, grandmother's kitchen, cluttered",
        "unexpected_element": "It's chai but feels Scandinavian",
        "design_direction": ["Minimal", "Premium/Luxurious"],
        "colors_love": "Deep greens, cream, copper accents",
        "colors_hate": "Orange, bright red, gold",
        "typography_feel": "Modern / Sans-serif / Clean",
        "imagery_style": "Photography (real products/people)",
        "reference_images": None,
        "deliverables": [
            "Brand names",
            "Taglines",
            "Brand story",
            "Voice guidelines",
            "Logomark concepts",
            "Color palette",
            "Typography recommendations"
        ],
        "must_include_words": None,
        "must_exclude_words": "authentic, traditional, masala, desi",
        "existing_assets": None,
        "domain_requirements": [".com required", ".in acceptable"],
        "budget_tier": "growth"
    }
    
    # Check for --no-approval flag
    require_approval = "--no-approval" not in sys.argv
    
    print(f"Running with human gate: {'ENABLED' if require_approval else 'DISABLED'}")
    
    # Run the workflow
    asyncio.run(run_workflow(sample_brief, require_approval=require_approval))

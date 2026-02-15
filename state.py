"""
AI Marketing Agency - State Definitions
========================================
LangGraph state schema for the 3-agent branding workflow
"""

from typing import TypedDict, Optional, List, Any
from datetime import datetime


class ClientBrief(TypedDict):
    """Structured client brief input."""
    # Project type
    project_type: str  # "new_brand" | "extension" | "sub_brand" | "new_line"
    
    # Business basics
    product_description: str
    market: str  # e.g., "India", "USA"
    price_point: str  # "budget" | "mid_market" | "premium" | "luxury"
    specific_price: Optional[str]
    sales_channels: List[str]
    competitors: List[str]
    differentiator: str
    
    # Customer
    ideal_customer: dict  # name, age, job, city, typical_day, values
    problem_solved: str
    current_alternatives: str
    online_presence: List[str]
    
    # Creative unlocks
    brand_film: dict  # film, why
    brand_personality: str
    admired_brands: List[dict]  # [{brand, why}]
    brand_anti_feel: str
    unexpected_element: str
    
    # Visual preferences
    design_direction: List[str]
    colors_love: str
    colors_hate: str
    typography_feel: str
    imagery_style: str
    reference_images: Optional[str]
    
    # Deliverables
    deliverables: List[str]
    
    # Constraints
    must_include_words: Optional[str]
    must_exclude_words: Optional[str]
    existing_assets: Optional[str]
    domain_requirements: List[str]
    budget_tier: str  # "starter" | "growth" | "scale"


class ResearchBrief(TypedDict):
    """Output from Research phase of ResearchNamingAgent."""
    category_analysis: dict
    success_patterns: dict
    cliches_to_avoid: dict
    white_space: List[dict]
    reference_extraction: Optional[dict]
    brand_references: List[dict]
    tension_suggestion: dict


class ValidatedName(TypedDict):
    """A name that passed validation."""
    name: str
    rationale: str
    tension_alignment: str
    validation: dict  # status, domain info, flags


class BrandPackage(TypedDict):
    """Output from BrandCreativeAgent."""
    name_options: List[dict]  # ValidatedNames with taglines
    brand_story: str
    voice_guidelines: dict
    messaging_pillars: List[dict]
    visual_direction: dict
    color_palette: dict
    typography: dict
    moodboard_direction: dict
    logomark_concepts: List[dict]
    what_to_avoid: dict
    production_note: str


class CDEdits(TypedDict):
    """Edits made by Creative Director at human gate."""
    edited_by: str
    edited_at: str
    changes_made: List[str]
    notes_for_client: Optional[str]
    edited_brand_package: Optional[dict]


class AgencyState(TypedDict):
    """
    Main state for the 3-agent LangGraph workflow.
    
    Flow:
    1. ResearchNamingAgent → research_brief + validated_names
    2. BrandCreativeAgent → brand_package
    3. [INTERRUPT for CD approval]
    4. AccountManagerAgent → final_output
    """
    # Input
    client_brief: ClientBrief
    
    # Agent 1 outputs (ResearchNamingAgent)
    research_brief: Optional[ResearchBrief]
    validated_names: Optional[List[ValidatedName]]
    killed_names: Optional[List[dict]]  # Names that failed validation (for reference)
    
    # Agent 2 output (BrandCreativeAgent)
    brand_package: Optional[BrandPackage]
    
    # Human gate
    cd_approved: bool
    cd_edits: Optional[CDEdits]
    
    # Agent 3 output (AccountManagerAgent)
    final_output: Optional[dict]
    
    # Metadata
    thread_id: str
    created_at: str
    updated_at: str
    status: str  # "in_progress" | "pending_approval" | "approved" | "rejected" | "error"
    current_step: str  # "research_naming" | "brand_creative" | "pending_approval" | "account_manager" | "complete"
    error: Optional[str]


def create_initial_state(client_brief: dict, thread_id: str) -> AgencyState:
    """Create initial state from client brief."""
    now = datetime.now().isoformat()
    
    return AgencyState(
        client_brief=client_brief,
        research_brief=None,
        validated_names=None,
        killed_names=None,
        brand_package=None,
        cd_approved=False,
        cd_edits=None,
        final_output=None,
        thread_id=thread_id,
        created_at=now,
        updated_at=now,
        status="in_progress",
        current_step="research_naming",
        error=None
    )

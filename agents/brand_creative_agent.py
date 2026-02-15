"""
AI Marketing Agency - Brand Creative Agent
===========================================
Combined agent: Content (taglines, story, voice) + Design (colors, typography, moodboard, logomarks)
Only runs on validated names - no wasted tokens on killed names
"""

import json
from typing import Any, Dict, List, Optional

from agents.base_agent import BaseAgent
import config


class BrandCreativeAgent(BaseAgent):
    """
    Combined Content + Design Agent.
    
    Input: research_brief + validated_names (5-7 names that passed validation)
    
    Output:
    - Taglines (3 per name)
    - Brand story (100-150 words)
    - Voice guidelines
    - Messaging pillars
    - Color palette
    - Typography recommendations
    - Moodboard direction
    - Logomark concept briefs (TEXT ONLY)
    
    All outputs constrained by research anti-patterns.
    """
    
    def __init__(self):
        super().__init__(name="BrandCreativeAgent", temperature=0.7)
    
    @property
    def system_prompt(self) -> str:
        return """You are a senior brand strategist and creative director.

Your role is to create comprehensive brand identities that:
1. Stand apart from category clichés (use research constraints)
2. Hold creative tension (the paradox)
3. Align with reference film/brand tone
4. Feel cohesive across verbal and visual elements

VERBAL IDENTITY:
- Taglines: Short, memorable, ownable
- Brand story: Emotional, specific, 100-150 words
- Voice: Clear guidelines with dos and don'ts

VISUAL IDENTITY:
- Colors: Strategic palette with hex codes and usage rules
- Typography: Pairings that reflect brand personality
- Moodboard: Direction for visual style (reference only)
- Logomarks: TEXT BRIEFS ONLY for human designers

CRITICAL RULES:
- NEVER use patterns flagged in research clichés
- Moodboards are REFERENCE ONLY - not production assets
- Logomark concepts are TEXT DESCRIPTIONS - no AI logos
- All visuals labeled: "Directional concepts for human design team"

OUTPUT FORMAT:
Always respond with valid JSON matching the schema.
Never include markdown formatting or code blocks."""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute combined content + design workflow."""
        
        brief = state["client_brief"]
        research = state.get("research_brief", {})
        validated_names = state.get("validated_names", [])
        
        if not validated_names:
            self.log("No validated names to work with")
            return {
                **state,
                "brand_package": None,
                "current_step": "pending_approval",
                "status": "error",
                "error": "No validated names available",
                "updated_at": self._get_timestamp()
            }
        
        self.log(f"Creating brand package for {len(validated_names)} validated names")
        
        # ========== STEP 1: VERBAL IDENTITY ==========
        self.log("Step 1: Creating verbal identity...")
        
        verbal_identity = await self._create_verbal_identity(brief, research, validated_names)
        
        # ========== STEP 2: VISUAL IDENTITY ==========
        self.log("Step 2: Creating visual identity...")
        
        visual_identity = await self._create_visual_identity(brief, research, verbal_identity)
        
        # ========== COMBINE INTO BRAND PACKAGE ==========
        brand_package = {
            "name_options": self._enrich_names_with_taglines(validated_names, verbal_identity),
            "brand_story": verbal_identity.get("brand_story", ""),
            "voice_guidelines": verbal_identity.get("voice_guidelines", {}),
            "messaging_pillars": verbal_identity.get("messaging_pillars", []),
            "visual_direction": visual_identity.get("visual_direction", {}),
            "color_palette": visual_identity.get("color_palette", {}),
            "typography": visual_identity.get("typography", {}),
            "moodboard_direction": visual_identity.get("moodboard_direction", {}),
            "logomark_concepts": visual_identity.get("logomark_concepts", []),
            "what_to_avoid": {
                "verbal": research.get("cliches_to_avoid", {}).get("verbal", []),
                "visual": research.get("cliches_to_avoid", {}).get("visual", [])
            },
            "production_note": "All visual concepts are directional for human design team to develop. These are not production-ready assets."
        }
        
        self.log("Brand package complete!")
        
        return {
            **state,
            "brand_package": brand_package,
            "current_step": "pending_approval",
            "status": "pending_approval",
            "updated_at": self._get_timestamp()
        }
    
    async def _create_verbal_identity(
        self, 
        brief: dict, 
        research: dict, 
        validated_names: List[dict]
    ) -> dict:
        """Create taglines, brand story, voice guidelines."""
        
        name_list = [n.get("name", "") for n in validated_names]
        
        prompt = f"""Create verbal brand identity for these validated name options.

PRODUCT: {brief.get("product_description")}
PRICE POINT: {brief.get("price_point")}
DIFFERENTIATOR: {brief.get("differentiator")}
IDEAL CUSTOMER: {json.dumps(brief.get("ideal_customer", {}))}
BRAND PERSONALITY: {brief.get("brand_personality")}
UNEXPECTED ELEMENT: {brief.get("unexpected_element")}
ANTI-FEEL: {brief.get("brand_anti_feel")}

VALIDATED NAMES:
{json.dumps(name_list, indent=2)}

TENSION TO HOLD:
{json.dumps(research.get("tension_suggestion", {}), indent=2)}

REFERENCE TONE (from film/brand):
{json.dumps(research.get("reference_extraction", {}), indent=2)}

CLICHÉS TO AVOID:
{json.dumps(research.get("cliches_to_avoid", {}).get("verbal", []), indent=2)}

WORDS TO EXCLUDE: {brief.get("must_exclude_words", "none")}

Create verbal identity in this JSON format:
{{
    "taglines": {{
        "NameOne": ["tagline 1", "tagline 2", "tagline 3"],
        "NameTwo": ["tagline 1", "tagline 2", "tagline 3"]
    }},
    "brand_story": "100-150 word brand story that works for all name options. Emotional, specific, holds the tension.",
    "voice_guidelines": {{
        "tone": "Description of overall tone",
        "personality_traits": ["trait1", "trait2", "trait3"],
        "vocabulary": "Description of word choices",
        "dos": ["Do this", "And this"],
        "donts": ["Never say X", "Avoid Y"]
    }},
    "messaging_pillars": [
        {{"pillar": "Quality", "proof_point": "Specific evidence", "messaging": "How to talk about it"}},
        {{"pillar": "Innovation", "proof_point": "Specific evidence", "messaging": "How to talk about it"}}
    ]
}}

RULES:
- Taglines must be short (under 8 words), memorable, ownable
- NO clichés from the avoid list
- Brand story should be emotional and specific, not generic
- Voice guidelines must include concrete dos and don'ts
- 3-4 messaging pillars with proof points"""

        try:
            response = await self.invoke_llm(prompt)
            return json.loads(response)
        except Exception as e:
            self.log(f"Verbal identity error: {e}")
            return {
                "taglines": {},
                "brand_story": "",
                "voice_guidelines": {},
                "messaging_pillars": []
            }
    
    async def _create_visual_identity(
        self, 
        brief: dict, 
        research: dict,
        verbal_identity: dict
    ) -> dict:
        """Create visual direction, colors, typography, moodboard direction, logomark concepts."""
        
        prompt = f"""Create visual brand identity based on the verbal identity and research.

PRODUCT: {brief.get("product_description")}
BRAND PERSONALITY: {brief.get("brand_personality")}
UNEXPECTED ELEMENT: {brief.get("unexpected_element")}
ANTI-FEEL: {brief.get("brand_anti_feel")}

DESIGN PREFERENCES FROM CLIENT:
- Direction: {brief.get("design_direction", [])}
- Colors loved: {brief.get("colors_love", "")}
- Colors hated: {brief.get("colors_hate", "")}
- Typography feel: {brief.get("typography_feel", "")}
- Imagery style: {brief.get("imagery_style", "")}

REFERENCE VISUAL LANGUAGE (from film):
{json.dumps(research.get("reference_extraction", {}).get("visual_language", {}), indent=2)}

ADMIRED BRAND INSIGHTS:
{json.dumps(research.get("brand_references", []), indent=2)}

VISUAL CLICHÉS TO AVOID:
{json.dumps(research.get("cliches_to_avoid", {}).get("visual", []), indent=2)}

VOICE/TONE (for visual alignment):
{json.dumps(verbal_identity.get("voice_guidelines", {}), indent=2)}

Create visual identity in this JSON format:
{{
    "visual_direction": {{
        "aesthetic": "2-3 word description (e.g., 'Minimal Scandinavian warmth')",
        "mood": "Emotional quality of the visuals",
        "inspiration_summary": "Key visual references combined"
    }},
    "color_palette": {{
        "primary": {{"hex": "#XXXXXX", "name": "Color Name", "usage": "Where to use"}},
        "secondary": {{"hex": "#XXXXXX", "name": "Color Name", "usage": "Where to use"}},
        "accent": {{"hex": "#XXXXXX", "name": "Color Name", "usage": "Where to use"}},
        "neutral": {{"hex": "#XXXXXX", "name": "Color Name", "usage": "Where to use"}},
        "rationale": "Why this palette works for the brand"
    }},
    "typography": {{
        "primary": {{"font": "Font Name", "usage": "Headlines, logo", "feeling": "Description"}},
        "secondary": {{"font": "Font Name", "usage": "Body text", "feeling": "Description"}},
        "pairing_rationale": "Why these fonts work together"
    }},
    "moodboard_direction": {{
        "visual_themes": ["theme 1", "theme 2", "theme 3"],
        "texture_quality": "Description of textures",
        "photography_style": "Description if using photography",
        "illustration_style": "Description if using illustration",
        "note": "Directional reference only - not final assets"
    }},
    "logomark_concepts": [
        {{
            "concept_name": "The Concept Name",
            "description": "Detailed text description of the logo concept (3-4 sentences)",
            "style": "Line art / Geometric / Organic / etc.",
            "inspiration": "What inspired this concept",
            "production_note": "For human designer to vectorize"
        }},
        {{
            "concept_name": "Second Concept",
            "description": "Detailed text description",
            "style": "Style direction",
            "inspiration": "Inspiration source",
            "production_note": "For human designer to vectorize"
        }}
    ]
}}

RULES:
- Colors must include hex codes and be distinct from hated colors
- Typography suggestions should be available/licensable fonts
- Moodboard is DIRECTION only - clearly noted as reference
- Logomark concepts are TEXT BRIEFS only - NO AI-generated images
- 2-3 logomark concepts, each with detailed description
- All visuals must avoid the clichés list"""

        try:
            response = await self.invoke_llm(prompt)
            return json.loads(response)
        except Exception as e:
            self.log(f"Visual identity error: {e}")
            return {
                "visual_direction": {},
                "color_palette": {},
                "typography": {},
                "moodboard_direction": {},
                "logomark_concepts": []
            }
    
    def _enrich_names_with_taglines(
        self, 
        validated_names: List[dict], 
        verbal_identity: dict
    ) -> List[dict]:
        """Combine validated names with their taglines."""
        
        taglines = verbal_identity.get("taglines", {})
        
        enriched = []
        for name_obj in validated_names:
            name = name_obj.get("name", "")
            enriched.append({
                **name_obj,
                "taglines": taglines.get(name, [])
            })
        
        return enriched
    
    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

"""
AI Marketing Agency - Design Agent
===================================
Generate visual brand direction
TO BE IMPLEMENTED IN PHASE C
"""

from typing import Any, Dict
from agents.base_agent import BaseAgent


class DesignAgent(BaseAgent):
    """
    Design Agent - Generates visual brand direction.
    
    Outputs:
    - Visual direction/aesthetic
    - Color palette (primary, secondary, accent with hex codes)
    - Typography pairing recommendations
    - Moodboard (via DALL-E - reference only)
    - Logomark concept briefs (TEXT DESCRIPTIONS ONLY - no AI images)
    
    CRITICAL: MVP Scope
    - Moodboard images: Raster (DALL-E PNG) - Reference only
    - Logomark concepts: TEXT BRIEF ONLY - For human designer
    
    All outputs labeled as "Directional concepts for human design team to vectorize"
    """
    
    def __init__(self):
        super().__init__(name="DesignAgent", temperature=0.7)
    
    @property
    def system_prompt(self) -> str:
        return """You are a senior brand designer and creative director specializing in visual identity systems.

Your role is to create distinctive visual brand directions that:
1. Translate verbal brand identity into visual language
2. Avoid category visual clichés
3. Create cohesive, ownable aesthetic systems
4. Provide clear direction for human designers

CRITICAL RULES:
- Moodboards are REFERENCE ONLY - not production assets
- Logomark concepts are TEXT BRIEFS ONLY - no AI-generated logos
- All visual outputs must be labeled as "Directional concepts for human design team to vectorize"
- NEVER suggest AI can create production-ready logos

OUTPUT FORMAT:
Always respond with valid JSON matching the design options schema.
Never include markdown formatting or code blocks - just raw JSON.

For logomark concepts, provide:
- Concept name
- Detailed text description
- Style direction
- Inspiration references
- Production notes for human designers"""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute design direction workflow."""
        self.log("Design Agent - TO BE IMPLEMENTED")
        
        # TODO: Implement in Phase C
        # 1. Parse research + content for visual constraints
        # 2. Define visual direction
        # 3. Create color palette
        # 4. Recommend typography
        # 5. Generate moodboard via DALL-E
        # 6. Write logomark concept briefs
        
        return {
            **state,
            "design_options": None,  # Will be populated
            "current_step": "validation",
            "updated_at": self._get_timestamp()
        }
    
    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

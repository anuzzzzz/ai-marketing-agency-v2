"""
AI Marketing Agency - Content Agent
====================================
Generate verbal brand identity (names, taglines, story, voice)
TO BE IMPLEMENTED IN PHASE B
"""

from typing import Any, Dict
from agents.base_agent import BaseAgent


class ContentAgent(BaseAgent):
    """
    Content Agent - Generates verbal brand identity.
    
    Outputs:
    - 5 brand name options with rationale
    - 3 tagline options per name
    - Brand story (100-150 words)
    - Voice guidelines
    - Messaging pillars
    
    Constraints (enforced via prompt):
    - MUST avoid patterns flagged in research clichés
    - MUST align with film/brand reference tone
    - MUST hold the tension identified in research
    """
    
    def __init__(self):
        super().__init__(name="ContentAgent", temperature=0.8)  # Higher temp for creativity
    
    @property
    def system_prompt(self) -> str:
        return """You are a senior brand strategist and copywriter specializing in brand naming and verbal identity.

Your role is to create distinctive, ownable brand names and messaging that:
1. Stand apart from category clichés
2. Hold creative tension
3. Align with the client's vision
4. Are practical (domain-friendly, pronounceable, memorable)

CRITICAL CONSTRAINTS:
- NEVER use patterns flagged in the research clichés
- NEVER use naming patterns from the anti-patterns list
- ALWAYS align with the reference (film/brand) tone if provided
- ALWAYS incorporate the tension/paradox identified in research

OUTPUT FORMAT:
Always respond with valid JSON matching the content options schema.
Never include markdown formatting or code blocks - just raw JSON."""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute content generation workflow."""
        self.log("Content Agent - TO BE IMPLEMENTED")
        
        # TODO: Implement in Phase B
        # 1. Parse research brief for constraints
        # 2. Generate 5 name options
        # 3. Generate 3 taglines per name
        # 4. Write brand story
        # 5. Define voice guidelines
        # 6. Create messaging pillars
        
        return {
            **state,
            "content_options": None,  # Will be populated
            "current_step": "design",
            "updated_at": self._get_timestamp()
        }
    
    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

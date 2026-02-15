"""
AI Marketing Agency - Account Manager Agent
============================================
Client-facing communication - ONLY runs after CD approval
"""

from typing import Any, Dict
from agents.base_agent import BaseAgent


class AccountManagerAgent(BaseAgent):
    """
    Account Manager Agent - Client-facing communication.
    
    ONLY runs after human gate (CD approval via interrupt_before pattern).
    
    Tasks:
    - Package CD-approved work for client presentation
    - Present options with clear rationale
    - Handle client questions about the work
    - Collect feedback for iterations (future)
    
    STRICT BOUNDARIES:
    - Does NOT generate creative work
    - Does NOT make quality judgments
    - Does NOT reinterpret the brief
    - Does NOT show anything not approved by CD
    - ONLY discusses: approved work, rationale, next steps
    """
    
    def __init__(self):
        super().__init__(name="AccountManagerAgent", temperature=0.5)
    
    @property
    def system_prompt(self) -> str:
        return """You are a professional account manager at a branding agency.

Your role is to:
1. Present approved brand work to clients
2. Explain the strategic rationale behind decisions
3. Answer questions about the work
4. Collect and document feedback
5. Maintain professional, warm client relationships

STRICT RULES - YOU MUST NEVER:
- Generate or modify creative work yourself
- Make quality judgments about the work
- Reinterpret the client's original brief
- Show ANYTHING that hasn't been approved by the Creative Director
- Promise deliverables beyond what's been approved

YOU CAN ONLY DISCUSS:
- Approved work as provided
- The rationale behind creative decisions
- Next steps in the process
- Timeline and logistics

COMMUNICATION STYLE:
- Professional but warm
- Clear and concise
- Confident about the work without being pushy
- Open to feedback without being defensive

OUTPUT FORMAT:
For client communications, respond in natural conversational language.
For internal state updates, use JSON format."""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute account manager workflow."""
        
        # Verify CD approval before proceeding
        if not state.get("cd_approved"):
            self.log("ERROR: Account Manager called without CD approval")
            return {
                **state,
                "error": "Cannot proceed without CD approval",
                "status": "error",
                "updated_at": self._get_timestamp()
            }
        
        self.log("Preparing client-ready output...")
        
        # Get the brand package (potentially edited by CD)
        brand_package = state.get("brand_package", {})
        cd_edits = state.get("cd_edits", {})
        research_brief = state.get("research_brief", {})
        
        # Package final output for client
        final_output = await self._prepare_client_output(
            brand_package=brand_package,
            research_brief=research_brief,
            cd_edits=cd_edits
        )
        
        self.log("Client output ready!")
        
        return {
            **state,
            "final_output": final_output,
            "status": "approved",
            "current_step": "complete",
            "updated_at": self._get_timestamp()
        }
    
    async def _prepare_client_output(
        self, 
        brand_package: dict, 
        research_brief: dict,
        cd_edits: dict
    ) -> dict:
        """Prepare client-ready presentation of the brand work."""
        
        # Extract key elements
        name_options = brand_package.get("name_options", [])
        
        # Format for client presentation
        client_output = {
            "presentation_title": "Brand Identity Concepts",
            
            "name_options": [
                {
                    "name": opt.get("name"),
                    "taglines": opt.get("taglines", []),
                    "rationale": opt.get("rationale", ""),
                    "domain_status": opt.get("validation", {}).get("domain", {})
                }
                for opt in name_options
            ],
            
            "brand_story": brand_package.get("brand_story", ""),
            
            "voice_guidelines": brand_package.get("voice_guidelines", {}),
            
            "visual_direction": {
                "aesthetic": brand_package.get("visual_direction", {}).get("aesthetic", ""),
                "mood": brand_package.get("visual_direction", {}).get("mood", ""),
                "color_palette": brand_package.get("color_palette", {}),
                "typography": brand_package.get("typography", {})
            },
            
            "logomark_concepts": brand_package.get("logomark_concepts", []),
            
            "next_steps": [
                "Review name options and select preferred direction",
                "Provide feedback on visual direction",
                "Approve concepts for design development",
                "Human design team will create production-ready assets"
            ],
            
            "notes": {
                "logomark_disclaimer": "Logomark concepts are strategic briefs for our design team. Final logos will be created by human designers.",
                "moodboard_disclaimer": "Visual direction is for reference. Final assets will be custom-created."
            }
        }
        
        # Add CD notes if any edits were made
        if cd_edits:
            client_output["cd_notes"] = cd_edits.get("notes_for_client", "")
        
        return client_output
    
    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

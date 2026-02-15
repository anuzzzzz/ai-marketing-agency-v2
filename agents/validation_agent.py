"""
AI Marketing Agency - Validation Agent
=======================================
Filter options before human review - checks name existence and domains
"""

import json
from typing import Any, Dict, List, Optional
from tavily import TavilyClient

from agents.base_agent import BaseAgent
import config


# Category families for trademark-safe name checking
# If a name exists in ANY related category, it's a KILL
CATEGORY_FAMILIES = {
    "chai": ["chai", "tea", "beverage", "drinks", "coffee", "food", "fmcg"],
    "tea": ["chai", "tea", "beverage", "drinks", "coffee", "food", "fmcg"],
    "coffee": ["coffee", "tea", "chai", "beverage", "drinks", "cafe", "food", "fmcg"],
    "beverage": ["beverage", "drinks", "tea", "coffee", "chai", "food", "fmcg"],
    "skincare": ["skincare", "beauty", "cosmetics", "personal care", "wellness", "health"],
    "beauty": ["beauty", "skincare", "cosmetics", "personal care", "makeup", "wellness"],
    "cosmetics": ["cosmetics", "beauty", "skincare", "makeup", "personal care"],
    "furniture": ["furniture", "home decor", "interiors", "homewares", "lifestyle", "home furnishing"],
    "home decor": ["home decor", "furniture", "interiors", "homewares", "lifestyle"],
    "fashion": ["fashion", "clothing", "apparel", "accessories", "lifestyle", "retail"],
    "clothing": ["clothing", "fashion", "apparel", "accessories", "lifestyle"],
    "food": ["food", "fmcg", "beverage", "snacks", "grocery", "gourmet"],
    "restaurant": ["restaurant", "cafe", "food", "hospitality", "dining"],
    "tech": ["tech", "technology", "software", "saas", "app", "digital"],
    "software": ["software", "tech", "technology", "saas", "app", "digital"],
    "fitness": ["fitness", "health", "wellness", "gym", "sports", "athleisure"],
    "wellness": ["wellness", "health", "fitness", "skincare", "lifestyle"],
    "jewelry": ["jewelry", "accessories", "fashion", "luxury", "lifestyle"],
    "watches": ["watches", "accessories", "fashion", "luxury", "lifestyle"],
}


def get_related_categories(product_description: str) -> List[str]:
    """Extract related categories from product description."""
    product_lower = product_description.lower()
    
    related = set()
    for keyword, family in CATEGORY_FAMILIES.items():
        if keyword in product_lower:
            related.update(family)
    
    # If no match found, use the product description itself
    if not related:
        # Extract main noun from description
        words = product_lower.replace("premium", "").replace("brand", "").strip().split()
        if words:
            related.add(words[-1])  # Usually the category is the last word
    
    return list(related)


class ValidationAgent(BaseAgent):
    """
    Validation Agent - Filters options before CD review.
    
    Checks:
    1. Name exists in SAME/RELATED category → KILL (no trademark possible)
    2. Name exists in UNRELATED category → FLAG (likely OK, inform client)
    3. Domain availability → FLAG if unavailable
    
    Note: Flagged options still reach CD Dashboard. CD decides.
    """
    
    def __init__(self):
        super().__init__(name="ValidationAgent", temperature=0.1)  # Low temp for factual work
        self.tavily = TavilyClient(api_key=config.TAVILY_API_KEY)
    
    @property
    def system_prompt(self) -> str:
        return """You are a brand validation specialist.

Your role is to:
1. Analyze search results to determine if a brand name already exists
2. Distinguish between exact matches and partial/unrelated matches
3. Assess trademark risk level

When analyzing search results, look for:
- Official brand websites
- Social media profiles for brands
- News/press about established brands
- E-commerce listings for brand products

OUTPUT FORMAT:
Always respond with valid JSON.
Be conservative - if there's a clear existing brand, flag it."""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute validation workflow."""
        self.log("Starting validation...")
        
        brief = state["client_brief"]
        content_options = state.get("content_options", {})
        
        if not content_options:
            self.log("No content options to validate")
            return {
                **state,
                "validated_options": {"validated_options": [], "flagged_options": []},
                "current_step": "pending_approval",
                "status": "pending_approval",
                "updated_at": self._get_timestamp()
            }
        
        # Get related categories for this product
        product_desc = brief.get("product_description", "")
        related_categories = get_related_categories(product_desc)
        self.log(f"Related categories: {related_categories}")
        
        # Extract name options
        name_options = content_options.get("name_options", [])
        
        validated = []
        flagged = []
        killed = []
        
        for option in name_options:
            name = option.get("name", "")
            if not name:
                continue
            
            self.log(f"Validating: {name}")
            
            # 1. Check if name exists in related categories (KILL territory)
            related_check = await self._check_related_categories(name, related_categories)
            
            if related_check["exists"]:
                self.log(f"  🔴 KILLED - exists in related category: {related_check['found_in']}")
                killed.append({
                    **option,
                    "validation": {
                        "status": "killed",
                        "reason": f"Brand exists in related category: {related_check['found_in']}",
                        "conflict_brand": related_check["conflict_brand"],
                        "conflict_url": related_check.get("conflict_url", "")
                    }
                })
                continue
            
            # 2. Check if name exists in unrelated categories (FLAG territory)
            general_check = await self._check_general_existence(name)
            
            # 3. Check domain availability
            domain_check = await self._check_domain(name, brief.get("domain_requirements", []))
            
            # Compile validation result
            validation_result = {
                **option,
                "validation": {
                    "related_category_clear": True,
                    "general_existence": general_check,
                    "domain": domain_check
                }
            }
            
            # Determine if flagged or validated
            if general_check["exists"] or not domain_check["available"]:
                validation_result["validation"]["status"] = "flagged"
                reasons = []
                if general_check["exists"]:
                    reasons.append(f"Name exists as: {general_check['found_as']}")
                if not domain_check["available"]:
                    reasons.append(f"Domain unavailable: {domain_check['checked']}")
                validation_result["validation"]["flag_reasons"] = reasons
                flagged.append(validation_result)
                self.log(f"  🟡 FLAGGED - {', '.join(reasons)}")
            else:
                validation_result["validation"]["status"] = "clear"
                validated.append(validation_result)
                self.log(f"  🟢 CLEAR")
        
        self.log(f"Validation complete: {len(validated)} clear, {len(flagged)} flagged, {len(killed)} killed")
        
        return {
            **state,
            "validated_options": {
                "validated_options": validated,
                "flagged_options": flagged,
                "killed_options": killed  # These don't go to CD
            },
            "current_step": "pending_approval",
            "status": "pending_approval",
            "updated_at": self._get_timestamp()
        }
    
    async def _check_related_categories(self, name: str, categories: List[str]) -> dict:
        """Check if brand name exists in related categories. If yes → KILL."""
        
        for category in categories[:5]:  # Limit to 5 categories to save API calls
            try:
                # Use quotes for exact match
                query = f'"{name}" {category} brand official'
                response = self.tavily.search(
                    query=query,
                    search_depth="basic",
                    max_results=5
                )
                
                results = response.get("results", [])
                
                # Analyze results with LLM
                if results:
                    analysis = await self._analyze_brand_match(name, category, results)
                    if analysis["is_match"]:
                        return {
                            "exists": True,
                            "found_in": category,
                            "conflict_brand": analysis["brand_name"],
                            "conflict_url": analysis.get("url", "")
                        }
                        
            except Exception as e:
                self.log(f"Search error for {name} in {category}: {e}")
        
        return {"exists": False}
    
    async def _check_general_existence(self, name: str) -> dict:
        """Check if brand name exists in any category. If yes → FLAG."""
        
        try:
            query = f'"{name}" brand company official website'
            response = self.tavily.search(
                query=query,
                search_depth="basic",
                max_results=5
            )
            
            results = response.get("results", [])
            
            if results:
                analysis = await self._analyze_general_match(name, results)
                if analysis["is_match"]:
                    return {
                        "exists": True,
                        "found_as": analysis["description"],
                        "url": analysis.get("url", ""),
                        "risk_level": "low"  # Unrelated category = low risk
                    }
            
            return {"exists": False}
            
        except Exception as e:
            self.log(f"General search error for {name}: {e}")
            return {"exists": False, "error": str(e)}
    
    async def _analyze_brand_match(self, name: str, category: str, results: List[dict]) -> dict:
        """Use LLM to determine if search results indicate an existing brand."""
        
        prompt = f"""Analyze these search results to determine if "{name}" is an existing brand in the {category} category.

Search results:
{json.dumps(results[:3], indent=2)}

Respond with JSON:
{{
    "is_match": true/false,
    "confidence": "high|medium|low",
    "brand_name": "exact brand name if found",
    "url": "official website if found",
    "reasoning": "brief explanation"
}}

Rules:
- is_match = true ONLY if there's a clear existing brand with this exact name
- Ignore partial matches or unrelated mentions
- Look for official websites, social profiles, or established presence"""

        try:
            response = await self.invoke_llm(prompt)
            return json.loads(response)
        except:
            return {"is_match": False}
    
    async def _analyze_general_match(self, name: str, results: List[dict]) -> dict:
        """Analyze if name exists as a brand in any category."""
        
        prompt = f"""Analyze these search results to determine if "{name}" is an existing brand/company in ANY category.

Search results:
{json.dumps(results[:3], indent=2)}

Respond with JSON:
{{
    "is_match": true/false,
    "description": "what type of brand/company (e.g., 'software company', 'restaurant chain')",
    "url": "official website if found",
    "reasoning": "brief explanation"
}}

Rules:
- is_match = true if there's ANY established brand/company with this exact name
- Include the category/type in description
- Ignore individuals, generic mentions, or unrelated content"""

        try:
            response = await self.invoke_llm(prompt)
            return json.loads(response)
        except:
            return {"is_match": False}
    
    async def _check_domain(self, name: str, requirements: List[str]) -> dict:
        """Check domain availability using WHOIS."""
        
        # Clean name for domain
        domain_name = name.lower().replace(" ", "").replace("&", "and").replace("'", "")
        
        # Determine which TLDs to check
        tlds = [".com"]  # Always check .com
        
        if ".in acceptable" in str(requirements) or ".in required" in str(requirements):
            tlds.append(".in")
        if ".co acceptable" in str(requirements):
            tlds.append(".co")
        
        checked = []
        available = []
        
        try:
            import whois
            
            for tld in tlds:
                domain = f"{domain_name}{tld}"
                checked.append(domain)
                
                try:
                    w = whois.whois(domain)
                    # If domain_name is None, domain is likely available
                    if w.domain_name is None:
                        available.append(domain)
                except whois.parser.PywhoisError:
                    # WHOIS lookup failed - domain might be available
                    available.append(domain)
                except Exception:
                    # Other errors - assume taken to be safe
                    pass
                    
        except ImportError:
            self.log("python-whois not installed, skipping domain check")
            return {
                "available": True,
                "checked": [],
                "available_domains": [],
                "note": "Domain check skipped - python-whois not installed"
            }
        
        return {
            "available": len(available) > 0,
            "checked": checked,
            "available_domains": available,
            "best_available": available[0] if available else None
        }
    
    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

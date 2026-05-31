"""Claude Extractor using LLMClient"""
import json
from typing import Any, Dict
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger("mirofish.claude_extractor")

_SYSTEM_PROMPT = """You are a Named Entity Recognition and Relation Extraction system.
Given a text and an ontology, extract all entities and relations.

ONTOLOGY:
{ontology_description}

Return ONLY valid JSON: {{"entities": [{{"name": "...", "type": "...", "summary": "..."}}], "relations": [{{"source": "...", "target": "...", "type": "...", "fact": "..."}}]}}"""

class ClaudeExtractor:
    def __init__(self, api_key=None, base_url=None, model=None, max_retries=2):
        self.llm = LLMClient(api_key=api_key, base_url=base_url, model=model)
        self.max_retries = max_retries
        logger.info("Initialized ClaudeExtractor with LLMClient")
    
    def extract_entities_and_relations(self, text: str, ontology: Dict[str, Any]) -> Dict[str, Any]:
        if not text or not text.strip():
            return {"entities": [], "relations": []}
        system_msg = _SYSTEM_PROMPT.format(ontology_description=self._format_ontology(ontology))
        for attempt in range(self.max_retries + 1):
            try:
                response = self.llm.chat(messages=[{"role": "system", "content": system_msg}, {"role": "user", "content": f"Extract from: {text.strip()}"}], temperature=0.1, max_tokens=4096)
                result = json.loads(response.strip().replace("```json", "").replace("```", "").strip())
                return self._validate(result, ontology)
            except Exception as e:
                logger.error(f"Error: {e}")
                if attempt >= self.max_retries: break
        return {"entities": [], "relations": []}
    
    def _format_ontology(self, ontology: Dict[str, Any]) -> str:
        parts = []
        for et in ontology.get("entity_types", []):
            parts.append(f"- {et.get('name', str(et)) if isinstance(et, dict) else str(et)}")
        for rt in ontology.get("relation_types", ontology.get("edge_types", [])):
            parts.append(f"- {rt.get('name', str(rt)) if isinstance(rt, dict) else str(rt)}")
        return "\n".join(parts)
    
    def _validate(self, result: Dict[str, Any], ontology: Dict[str, Any]) -> Dict[str, Any]:
        valid_et = {et.get("name", "") if isinstance(et, dict) else str(et) for et in ontology.get("entity_types", [])}
        valid_rt = {rt.get("name", "") if isinstance(rt, dict) else str(rt) for rt in ontology.get("relation_types", ontology.get("edge_types", []))}
        entities = [{"name": e["name"], "type": e["type"], "summary": e.get("summary", ""), "attributes": e.get("attributes", {})} for e in result.get("entities", []) if isinstance(e, dict) and e.get("name", "").strip() and e.get("type") in valid_et]
        entity_names = {e["name"] for e in entities}
        relations = [{"source": r["source"], "target": r["target"], "type": r["type"], "fact": r.get("fact", "")} for r in result.get("relations", []) if isinstance(r, dict) and r.get("source") in entity_names and r.get("target") in entity_names and r.get("type") in valid_rt]
        return {"entities": entities, "relations": relations}
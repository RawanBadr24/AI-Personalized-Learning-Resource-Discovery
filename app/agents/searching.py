import logging
from app.core.helpers import parse_json
from app.integrations.search import search_all
log=logging.getLogger("agent.search")
class SearchingAgent:
    def __init__(self,llm): self.llm=llm
    def run(self,profile,feedback=None):
        prompt=f'''Return ONLY a JSON array of 3-6 precise search queries. Goal: {profile["objective"]}. Topics: {profile["topics"]}. Level: {profile["current_level"]}. Retry feedback: {feedback}. Use synonyms and specific technical phrases.'''
        queries=parse_json(self.llm.generate(prompt),[])
        if not isinstance(queries,list) or not queries:
            suffix = "beginner guide tutorial examples documentation" if not feedback else "concepts alternative terminology hands-on examples documentation"
            queries=[f'{t} {profile["current_level"]} {suffix}' for t in profile["topics"][:5]]
            if feedback:
                queries.insert(0, f'{profile["objective"]} {feedback} practical tutorial')
        queries=[str(q).strip() for q in queries if str(q).strip()]
        log.info("[AGENT 2] queries=%d | llm_available=%s",len(queries),getattr(self.llm,"llm",None) is not None)
        results=[]
        for q in queries:
            log.info("[AGENT 2] query=%r",q)
            results.extend(search_all(str(q),profile["preferences"].get("platforms",["huggingface","github","youtube","web"])))
        dedup={r["url"]:r for r in results if r.get("url")}
        log.info("[AGENT 2] unique results=%d",len(dedup)); return list(dedup.values())

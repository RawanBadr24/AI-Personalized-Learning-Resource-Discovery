import logging
from app.core.helpers import parse_json
log=logging.getLogger("agent.information")
class InformationAgent:
    def __init__(self,llm,memory): self.llm,self.memory=llm,memory
    def run(self,user_id,request,level,prefs):
        log.info("[AGENT 1] Retrieve memory and build learner profile")
        saved,summary=self.memory.get(user_id)
        prompt=f'''Return ONLY JSON keys subject,objective,expected_outcomes,known_topics,knowledge_gaps,topics.
Request: {request}\nLevel: {level}\nSaved profile: {saved}\nCompressed memory: {summary}\nPreferences: {prefs}
Create 4-8 specific ordered topics. Never invent personal facts.'''
        d=parse_json(self.llm.generate(prompt),{})
        profile={"user_id":user_id,"subject":d.get("subject",request[:100]),"objective":d.get("objective",request),
          "expected_outcomes":d.get("expected_outcomes",[]),"current_level":level,
          "known_topics":d.get("known_topics",saved.get("known_topics",[])),
          "knowledge_gaps":d.get("knowledge_gaps",[]),"topics":d.get("topics") or [request],
          "preferences":{**prefs,**saved.get("preferences",{})},"memory_summary":summary}
        self.memory.save(user_id,profile); log.info("[AGENT 1] topics=%d level=%s",len(profile["topics"]),level)
        return profile

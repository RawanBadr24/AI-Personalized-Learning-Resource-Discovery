import logging
from app.core.helpers import parse_json
log=logging.getLogger("agent.learning_path")
class LearningPathAgent:
    def __init__(self,llm): self.llm=llm
    def run(self,profile,resources):
        prompt=f'''Return ONLY JSON {{"stages":[{{"title":"...","objective":"...","topics":["..."],"estimated_hours":3,"practice_tasks":["..."],"resource_urls":["..."]}}]}}.
Profile: {profile}. Ranked approved resources: {resources[:15]}. Order prerequisites first; use only supplied resource URLs.'''
        d=parse_json(self.llm.generate(prompt),{})
        stages=d.get("stages") if isinstance(d,dict) else None
        if not stages:
            stages=[{"title":f"Stage {i}: {t}","objective":f"Understand and apply {t}","topics":[t],"estimated_hours":3,
                "practice_tasks":[f"Explain {t} in your own words",f"Build a small exercise using {t}"],
                "resource_urls":[r["url"] for r in resources if any(w in (r["title"]+" "+r["description"]).lower() for w in t.lower().split() if len(w)>3)][:3]}
                for i,t in enumerate(profile["topics"],1)]
        log.info("[AGENT 5] roadmap stages=%d",len(stages)); return {"learner":profile,"stages":stages,"ranked_resources":resources}

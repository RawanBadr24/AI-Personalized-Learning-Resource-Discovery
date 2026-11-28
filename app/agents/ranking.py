import logging
log=logging.getLogger("agent.ranking")
class RankingAgent:
    def run(self,resources,profile):
        log.info("[AGENT 4] Rank approved resources=%d",len(resources))
        for r in resources:
            cost=100 if "free" in r.get("price","").lower() else 60
            r["final_score"]=round(.30*r.get("relevance_score",0)+.20*r.get("level_score",0)+.20*cost+.20*r.get("quality_score",0)+.10*r.get("practical_score",0),2)
        return sorted(resources,key=lambda x:x["final_score"],reverse=True)

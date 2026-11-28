import csv,json,logging,uuid
from pathlib import Path
from datetime import datetime
from app.core.llm import LLMService
from app.core.config import MAX_SEARCH_CYCLES,MIN_APPROVED_RESOURCES,MEMORY_SUMMARY_MAX_CHARS
from app.memory.store import MemoryStore
from app.agents.information import InformationAgent
from app.agents.searching import SearchingAgent
from app.agents.evaluation import EvaluationAgent
from app.agents.ranking import RankingAgent
from app.agents.learning_path import LearningPathAgent
log=logging.getLogger("workflow")
class LearningWorkflow:
    def __init__(self):
        self.llm=LLMService(); self.memory=MemoryStore()
        self.info=InformationAgent(self.llm,self.memory); self.search=SearchingAgent(self.llm)
        self.evaluate=EvaluationAgent(self.llm); self.rank=RankingAgent(); self.path=LearningPathAgent(self.llm)
    def render(self,roadmap):
        lines=["## Your learning journey",""]
        for s in roadmap["stages"]:
            lines += [f'### {s.get("title","Stage")}',s.get("objective",""),f'**Estimated time:** {s.get("estimated_hours","Unknown")} hours',"**Topics**"]
            lines += ["- "+x for x in s.get("topics",[])]+["**Practice**"]
            lines += ["- "+x for x in s.get("practice_tasks",[])]
            if s.get("resource_urls"): lines += ["**Resources**"]+["- "+u for u in s["resource_urls"]]
            lines.append("")
        lines += ["## Ranked resources",""]
        for i,r in enumerate(roadmap["ranked_resources"][:20],1):
            lines += [f'{i}. **{r["title"]}** — {r["platform"]} — {r["final_score"]}/100',f'   {r["url"]}']
        return "\n".join(lines)
    def run(self,user_id,request,level="beginner",preferences=None):
        run_id=datetime.now().strftime("%Y%m%d_%H%M%S")+"_"+uuid.uuid4().hex[:5]
        log.info("========== RUN START id=%s user=%s ==========",run_id,user_id)
        profile=self.info.run(user_id,request,level,preferences or {})
        feedback=None; all_results={}; approved=[]; report={}
        for cycle in range(1,MAX_SEARCH_CYCLES+1):
            log.info("========== CYCLE %d/%d ==========",cycle,MAX_SEARCH_CYCLES)
            cycle_results = self.search.run(profile,feedback)
            log.info("[WORKFLOW] cycle=%d fetched=%d", cycle, len(cycle_results))
            for r in cycle_results: all_results[r["url"]]=r
            approved,report=self.evaluate.run(list(all_results.values()),profile)
            log.info("[WORKFLOW] cycle=%d total=%d approved=%d pass=%s",cycle,len(all_results),len(approved),report["passed"])
            if report["passed"] and len(approved)>=MIN_APPROVED_RESOURCES: break
            if cycle<MAX_SEARCH_CYCLES:
                feedback=self.evaluate.rewrite(report,profile); log.warning("[WORKFLOW] retry query expansion=%s",feedback)
        ranked=self.rank.run(approved,profile); roadmap=self.path.run(profile,ranked)
        roadmap.update(run_id=run_id,search_cycles=cycle,evaluation_report=report,
                       search_result_count=len(all_results), approved_resource_count=len(ranked))
        Path("outputs").mkdir(exist_ok=True)
        csv_path=Path("outputs")/f"{run_id}_resources.csv"
        fields=["title","url","platform","description","price","relevance_score","coverage_score","level_score","quality_score","practical_score","final_score","approved"]
        with csv_path.open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(ranked)
        json_path=Path("outputs")/f"{run_id}_roadmap.json"
        json_path.write_text(json.dumps(roadmap,ensure_ascii=False,indent=2),encoding="utf-8")
        old_summary=profile.get("memory_summary","")
        summary_prompt=f'''Compress learner memory to at most {MEMORY_SUMMARY_MAX_CHARS} characters. Keep stable goals, level, known topics, preferences, and progress only. Previous summary: {old_summary}. New goal: {request}. Topics: {profile["topics"]}. Return plain text only.'''
        summary=self.llm.generate(summary_prompt) or f'Goal: {profile["objective"]}. Level: {level}. Topics: {", ".join(profile["topics"][:8])}.'
        self.memory.update_summary(user_id,summary[:MEMORY_SUMMARY_MAX_CHARS])
        self.memory.turn(user_id,request,f'Roadmap generated for {profile["subject"]}')
        log.info("========== RUN COMPLETE id=%s resources=%d cycles=%d ==========",run_id,len(ranked),cycle)
        return {"roadmap":roadmap,"roadmap_markdown":self.render(roadmap),
                "artifacts":{"csv":str(csv_path),"json":str(json_path),"log":"logs/run.log"}}

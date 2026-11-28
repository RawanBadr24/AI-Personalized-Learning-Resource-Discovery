import logging
import re
from app.core.helpers import parse_json

log = logging.getLogger("agent.evaluation")


def _tokens(value):
    return {w for w in re.findall(r"[a-zA-Z0-9+#.-]+", str(value).lower()) if len(w) > 2}


class EvaluationAgent:
    def __init__(self, llm):
        self.llm = llm

    def run(self, resources, profile):
        approved = []
        topic_tokens = [_tokens(t) for t in profile.get("topics", [])]
        goal_tokens = _tokens(profile.get("objective", ""))
        for resource in resources:
            metadata = resource.get("metadata", {}) or {}
            searchable = " ".join([
                resource.get("title", ""), resource.get("description", ""),
                metadata.get("search_query", ""), resource.get("platform", "")
            ])
            words = _tokens(searchable)
            topic_hits = [len(words & topic) / max(1, len(topic)) for topic in topic_tokens]
            best_topic = max(topic_hits, default=0.0)
            goal_overlap = len(words & goal_tokens) / max(1, len(goal_tokens))
            relevance = min(100, round(100 * (0.75 * best_topic + 0.25 * goal_overlap)))
            # Search results have already come from a goal/topic query. Use a modest
            # threshold so sparse platform metadata does not reject every valid result.
            is_approved = bool(words) and (relevance >= 8 or best_topic > 0 or goal_overlap > 0)
            resource.update(
                relevance_score=relevance,
                coverage_score=min(100, round(best_topic * 100)),
                level_score=65,
                quality_score=55 if resource.get("url", "").startswith("https://") else 35,
                practical_score=70 if resource.get("resource_type") in {"video", "repository", "course", "tutorial", "project"} else 50,
                approved=is_approved,
                rejection_reason="" if is_approved else "Insufficient topic overlap in available metadata"
            )
            if is_approved:
                approved.append(resource)

        coverage = {
            topic: sum(1 for resource in approved if _tokens(topic) & _tokens(
                resource.get("title", "") + " " + resource.get("description", "") + " " +
                (resource.get("metadata", {}) or {}).get("search_query", "")
            )) for topic in profile.get("topics", [])
        }
        missing = [topic for topic, count in coverage.items() if count == 0]
        report = {
            "passed": len(approved) >= 2,
            "coverage": coverage,
            "missing_topics": missing,
            "feedback": "Try alternate terms for: " + ", ".join(missing[:5]) if missing else "Enough relevant metadata matches were found."
        }
        log.info("[AGENT 3] evaluated=%d approved=%d missing_topics=%s", len(resources), len(approved), missing)
        return approved, report

    def rewrite(self, report, profile):
        prompt = f'''Return ONLY JSON array of 3-6 improved search queries. Goal: {profile["objective"]}; missing topics: {report.get("missing_topics")}; evaluation: {report}. Add synonyms and alternate terms.'''
        queries = parse_json(self.llm.generate(prompt), [])
        if isinstance(queries, list) and queries:
            return "; ".join(str(q) for q in queries)
        topics = report.get("missing_topics") or profile.get("topics", [])
        return "; ".join(f'{topic} alternative terms practical example tutorial documentation' for topic in topics[:6])

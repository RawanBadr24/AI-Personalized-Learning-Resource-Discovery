import argparse
from app.core.logging_config import setup_logging
from app.core.workflow import LearningWorkflow

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--user-id", default="demo")
    p.add_argument("--goal")
    p.add_argument("--level")
    a = p.parse_args()
    setup_logging()
    goal = a.goal or input("What do you want to learn? ").strip()
    level = a.level or input("Current level (beginner/intermediate/advanced): ").strip() or "beginner"
    prefs = {"budget": "free_first", "platforms": ["huggingface", "github", "youtube", "web"],
             "language": "English", "resource_types": ["tutorial", "course", "documentation", "project", "video"]}
    result = LearningWorkflow().run(a.user_id, goal, level, prefs)
    print("\n" + result["roadmap_markdown"])
    print("\nSaved artifacts:", result["artifacts"])

if __name__ == "__main__":
    main()

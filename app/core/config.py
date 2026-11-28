import os
from dotenv import load_dotenv

load_dotenv()
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_MODEL = os.getenv("HF_MODEL", "Qwen/Qwen3-4B-Instruct-2507")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
MAX_RESULTS_PER_PLATFORM = int(os.getenv("MAX_RESULTS_PER_PLATFORM", "8"))
MAX_SEARCH_CYCLES = min(3, max(1, int(os.getenv("MAX_SEARCH_CYCLES", "3"))))
MIN_APPROVED_RESOURCES = int(os.getenv("MIN_APPROVED_RESOURCES", "4"))
MEMORY_SUMMARY_MAX_CHARS = int(os.getenv("MEMORY_SUMMARY_MAX_CHARS", "1800"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

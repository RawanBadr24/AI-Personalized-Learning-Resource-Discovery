import logging
from app.core.config import LLM_PROVIDER, GROQ_API_KEY, GROQ_MODEL, HF_TOKEN, HF_MODEL

log = logging.getLogger("llm")

class LLMService:
    def __init__(self):
        self.llm = None
        self.provider = LLM_PROVIDER

        if self.provider == "groq":
            if not GROQ_API_KEY:
                log.warning("GROQ_API_KEY missing; Groq is not initialized")
                return
            try:
                from llama_index.llms.groq import Groq
                self.llm = Groq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0.2)
                log.info("LlamaIndex Groq initialized | model=%s", GROQ_MODEL)
            except Exception:
                log.exception("Could not initialize Groq LLM")

        elif self.provider in ("huggingface", "hf"):
            if not HF_TOKEN:
                log.warning("HF_TOKEN missing; Hugging Face is not initialized")
                return
            try:
                from llama_index.llms.huggingface_api import HuggingFaceInferenceAPI
                self.llm = HuggingFaceInferenceAPI(
                    model_name=HF_MODEL, token=HF_TOKEN, temperature=0.2, context_window=8192
                )
                log.info("LlamaIndex Hugging Face LLM initialized | model=%s", HF_MODEL)
            except Exception:
                log.exception("Could not initialize Hugging Face LLM")
        else:
            log.error("Unsupported LLM_PROVIDER=%s; choose groq or huggingface", self.provider)

    def generate(self, prompt):
        if self.llm is None:
            return ""
        try:
            return str(self.llm.complete(prompt)).strip()
        except Exception:
            log.exception("%s generation failed; downstream agent will use fallback logic", self.provider)
            return ""

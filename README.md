# AI Personalized Learning Resource Discovery

An AI-powered learning resource discovery and roadmap-generation application. The project uses a modular multi-agent workflow built with **LlamaIndex**, **Groq**, and **Streamlit** to turn a learner's goal into a structured learning journey supported by resources discovered across multiple platforms.

## Features

- **Learner accounts:** registration and sign-in through the Streamlit interface.
- **Personalized learner profiles:** learner level, goals, preferences, and profile information.
- **Learning history and progress:** per-learner history, saved roadmaps, and stage-completion tracking using SQLite.
- **Multi-agent workflow:** information gathering, searching, evaluation, ranking, and learning-path generation.
- **Multi-platform discovery:** Hugging Face, GitHub, YouTube, and Tavily web search.
- **Search retries and query refinement:** retries when results are insufficient, with diagnostic logging.
- **Resource evaluation and ranking:** resources are assessed and ranked before being included in a roadmap.
- **Exports:** roadmap JSON and resource CSV outputs.
- **Google Colab support:** run the Streamlit application from Colab, with persistent learner data stored in Google Drive.
- **Backend-only credentials:** API keys are read from environment variables / Streamlit secrets; do not place credentials in source code or commit them.

## Architecture

The workflow is coordinated by `app/core/workflow.py` and calls these agents in sequence:

1. **Information Agent** — loads the learner profile and interprets the learning goal, level, and preferences.
2. **Searching Agent** — gathers candidate resources from Hugging Face, GitHub, YouTube, and Tavily.
3. **Evaluation Agent** — scores resource relevance and suitability, reports evaluation results, and prepares revised queries when more results are needed.
4. **Ranking Agent** — orders approved resources using the project's ranking logic.
5. **Learning Path Agent** — organizes the selected resources into ordered learning stages with objectives and practice activities.

SQLite stores learner accounts, profiles, interaction history, roadmaps, and stage progress. Logs are written under `logs/`; generated CSV and JSON files are written under `outputs/`.

## Technology stack

- Python 3.10+
- Streamlit
- LlamaIndex
- Groq API (default LLM provider)
- Hugging Face Hub / Inference API (platform search and optional model integration, depending on configuration)
- GitHub REST API
- YouTube Data API v3
- Tavily Search API
- SQLite

## Project structure

```text
.
├── app/
│   ├── agents/          # Information, search, evaluation, ranking, learning path
│   ├── core/            # Configuration, LLM service, workflow, logging, helpers
│   ├── integrations/    # External search integrations
│   └── memory/          # SQLite learner memory and progress storage
├── data/                # Local SQLite data (do not commit real learner data)
├── logs/                # Runtime logs (do not commit)
├── outputs/             # Generated CSV / JSON files (do not commit)
├── .streamlit/          # Streamlit configuration and example secrets template
├── streamlit_app.py     # Streamlit user interface
├── Personalized_Learning_Colab.ipynb
├── COLAB_SETUP.md
├── requirements.txt
├── .env.example
└── README.md
```

## API keys and secrets

Configure credentials in Colab Secrets, environment variables, or Streamlit secrets. Never put real API keys in source code or commit them to GitHub.

### Required keys (missing keys stop startup)

| Key | When it is required | What happens if it is missing |
|---|---|---|
| `GROQ_API_KEY` | Required when `LLM_PROVIDER=groq` (the Colab notebook configures Groq) | The notebook raises an error and the Groq LLM cannot be initialized. |
| `NGROK_AUTH_TOKEN` | Required by the supplied Colab notebook to create its public Streamlit URL | The notebook raises an error before starting the public tunnel. It is not required when running locally without ngrok. |

The supplied Colab notebook sets `LLM_PROVIDER` to `groq`. It also sets a default `GROQ_MODEL`. To select a different Groq-hosted model, set `GROQ_MODEL` in the notebook's environment-configuration cell before Streamlit starts. For example:

```python
os.environ["LLM_PROVIDER"] = "groq"
os.environ["GROQ_MODEL"] = "openai/gpt-oss-120b"
```

`openai/gpt-oss-120b` is a model identifier; in this configuration the model is accessed through Groq, so you need a Groq API key, not an OpenAI API key.

### Optional search keys (recommended for broader / better resource discovery)

| Key | Search source | Effect when configured | If missing |
|---|---|---|---|
| `TAVILY_API_KEY` | Tavily web search | Adds web search results to resource discovery. | Tavily search is unavailable; other configured providers can still be used. |
| `YOUTUBE_API_KEY` | YouTube Data API v3 | Enables YouTube video search. | YouTube search is unavailable. |
| `GITHUB_TOKEN` | GitHub REST API | Authenticated requests provide higher API rate limits and more reliable GitHub discovery. | Public GitHub search may still work, but unauthenticated rate limits are lower. |
| `HF_TOKEN` | Hugging Face | Supports authenticated Hugging Face access where required by the integration. | Public Hugging Face discovery may still work; gated/private resources or authenticated access may not. |

For the broadest resource discovery, configure all four optional search keys. These search keys are not required to initialize the default Groq LLM. If an optional provider key is missing, that provider may be skipped or have reduced access; it should not be confused with the required Groq credential.

### Where to configure the keys

**Google Colab:** In the Colab Secrets panel (key icon), create each secret using the exact name shown above and enable notebook access for it. The notebook loads these values into the backend process environment before launching Streamlit.

**Local Windows setup:** Copy `.env.example` to `.env` and add the credentials you need, or set environment variables in your shell. The `.env` file is ignored by Git and must never be committed.

**Streamlit secrets:** Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add credentials if your local setup uses Streamlit secrets. Never commit the real `secrets.toml` file.

## Run the repository on Google Colab

The repository includes `Personalized_Learning_Colab.ipynb`, which installs dependencies, prepares persistent learner-data storage, creates an ngrok tunnel, and starts the Streamlit application.

1. Open the notebook in Google Colab:
   [Open the project notebook in Colab](https://colab.research.google.com/github/RawanBadr24/AI-Personalized-Learning-Resource-Discovery/blob/main/Personalized_Learning_Colab.ipynb)
2. Upload the project ZIP when prompted. The notebook currently looks first for `personalized_learning_llamaindex_accounts_colab.zip`; if that exact file is not present, it accepts a single `.zip` file in Colab's `/content` directory. If multiple ZIP files are present, keep only the intended project ZIP there or update `zip_path` in the notebook.
3. Run the notebook cells from top to bottom. It mounts Google Drive, extracts the project, and installs the packages listed in `requirements.txt`.
4. In the Colab Secrets panel, add `GROQ_API_KEY` and `NGROK_AUTH_TOKEN`, then enable notebook access for both. Add `TAVILY_API_KEY`, `YOUTUBE_API_KEY`, `GITHUB_TOKEN`, and `HF_TOKEN` if you want those additional search integrations.
5. In the notebook's environment-configuration cell, optionally set the Groq model. For example, use `os.environ["GROQ_MODEL"] = "openai/gpt-oss-120b"` to use GPT-OSS 120B through Groq. Run this cell before the Streamlit launch cell.
6. Continue running the notebook. It creates an ngrok tunnel and starts Streamlit on port `8501`. Open the public URL printed by the notebook.
7. Register a learner account and use the application. Keep the Colab runtime active while using the app. Download generated CSV/JSON exports before ending the runtime.

**Data persistence:** The notebook mounts Google Drive and links the project's `data/` directory to `MyDrive/PersonalizedLearningData`. SQLite learner accounts, profiles, history, roadmaps, and progress are therefore stored in Drive and can persist across Colab runtime resets. The running Streamlit process, logs, and generated exports are in temporary Colab storage unless you separately download or save them.

**Important:** The ngrok URL is temporary and changes when a new tunnel is created. The Colab runtime is not permanent hosting. Do not share the public URL beyond the intended audience.

## Learner data and privacy

Learner records are stored in SQLite under the project's `data/` directory. The Colab notebook can mount Google Drive and persist this directory between runtime sessions. Do not commit SQLite database files, learner exports, logs, or generated outputs to a public repository. The included `.gitignore` is intended to exclude local secrets and runtime data; review it before every push.

The current username/password implementation is suitable for a prototype or controlled demonstration, not a production identity system. A public deployment should add robust authentication, password reset, rate limiting, authorization, secure session handling, backups, and a privacy policy.

## Troubleshooting

- **A search provider is marked Missing:** verify the exact secret/environment-variable name, confirm Colab notebook access is enabled, and restart Streamlit after loading secrets.
- **No resources are returned:** inspect `logs/run.log` and the Streamlit diagnostic output to identify which provider failed. Check that the relevant API is enabled and its key is valid.
- **The app does not open in Colab:** check the Streamlit log and confirm the ngrok tunnel is active and points to port `8501`.
- **Learner data disappears after a Colab restart:** confirm that the notebook mounted Drive and linked the project's `data/` directory to the persistent Drive folder.

## Limitations

- Search metadata does not guarantee that a resource is accessible, accurate, or high quality. Verify resources before using them.
- API quotas, provider availability, and model access depend on the accounts and plans associated with your keys.
- Colab runtimes and ngrok URLs are temporary; this is not a permanent hosting solution.
- The project has not been security-audited for production use.

## License

No license has been specified yet. Unless a license is added, standard copyright restrictions apply. Add a license file before inviting others to reuse or redistribute the project.

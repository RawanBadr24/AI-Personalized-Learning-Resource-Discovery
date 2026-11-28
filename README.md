# AI Personalized Learning Resource Discovery

An AI-powered learning resource discovery and roadmap-generation application. The project uses a modular multi-agent workflow built with **LlamaIndex**, **Groq**, and **Streamlit** to turn a learner's goal into a structured learning journey supported by resources discovered across multiple platforms.

> This repository is a prototype. Review generated resources before relying on them, and add production-grade authentication, authorization, monitoring, and data protection before public deployment.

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

## Setup: run locally on Windows

1. Install Python 3.10 or later and Git.
2. Clone this repository:

   ```bash
   git clone https://github.com/RawanBadr24/AI-Personalized-Learning-Resource-Discovery.git
   cd AI-Personalized-Learning-Resource-Discovery
   ```

3. Create and activate a virtual environment:

   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```bat
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Configure credentials using environment variables or Streamlit secrets (see below).
6. Start the application:

   ```bat
   streamlit run streamlit_app.py
   ```

## API keys and secrets

The application needs credentials for the services you want to use. Configure them in the execution environment, not in Python source files.

| Environment variable / secret | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq LLM provider (default) |
| `TAVILY_API_KEY` | Tavily web search |
| `YOUTUBE_API_KEY` | YouTube Data API v3 search |
| `GITHUB_TOKEN` | Optional GitHub API token; helps with API rate limits |
| `HF_TOKEN` | Hugging Face access where required by the selected integration |
| `NGROK_AUTH_TOKEN` | Only needed to expose the Colab-hosted app through ngrok |

### Google Colab Secrets

1. Open the notebook `Personalized_Learning_Colab.ipynb` in Google Colab.
2. In the Colab **Secrets** panel (key icon), create the required secrets using the exact names in the table above.
3. Enable notebook access for each secret.
4. Run the notebook cells in order. The notebook should load secrets into the backend process environment before starting Streamlit.
5. Use `NGROK_AUTH_TOKEN` only for the ngrok tunnel.

See [COLAB_SETUP.md](COLAB_SETUP.md) for the Colab workflow.

### Local environment variables

Copy `.env.example` to `.env` and fill in your own values, or configure environment variables in your shell. The `.env` file is ignored by Git and must never be committed.

For Streamlit secrets, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your credentials. The real `secrets.toml` file must never be committed.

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

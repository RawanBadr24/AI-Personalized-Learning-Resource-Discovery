# Run on Google Colab

1. Open `Personalized_Learning_Colab.ipynb` in Google Colab.
2. Run the cells in order.
3. Upload `personalized_learning_llamaindex_streamlit_groq.zip` when prompted.
4. Mount Google Drive when asked.
5. Enter your ngrok auth token when prompted.
6. Open the generated Streamlit URL.
7. In the app, create an account and enter your Groq / search API keys in Colab Secrets (backend only).

The notebook symlinks the app's `data/` folder to `MyDrive/PersonalizedLearningData`, preserving the SQLite learner database across Colab runtime resets. The app itself and output files are in the temporary Colab runtime. Download CSV/JSON exports before ending the runtime.

The public URL is temporary and should only be shared with intended users. This is a prototype account system, not production-grade identity management.

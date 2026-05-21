# Educational AI Platform

A powerful and fully-featured educational AI platform designed to help students learn interactively using RAG (Retrieval-Augmented Generation), intelligent conversational agents, and dynamic quizzes.

## Features
- **AI Tutor:** A smart conversational agent that adapts to the student's level and tracks struggling topics.
- **RAG Engine:** Upload your own PDFs, CSVs, PPTX, DOCX, TXT, or YouTube videos to create a personalized knowledge base using Vector Databases (Chroma).
- **Gamification:** Points, streaks, and dynamic quizzes embedded directly into the learning conversation.
- **Session History:** Keeps track of multiple learning sessions with PDF export capabilities.

## Setup Instructions

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up your environment variables by creating a `.env` file based on the config. Include your AI models' API keys (like Google Gemini API Key).
4. Run the local backend server:
   ```bash
   python main.py
   ```
5. The application will be available at `http://localhost:8000`.

## Architecture
- **Backend:** Python (FastAPI)
- **Frontend:** HTML, CSS (Glassmorphism UI), Vanilla JavaScript
- **AI/LLM:** LangChain, Google Gemini Pro
- **Database:** SQLite (Relational), ChromaDB (Vector)

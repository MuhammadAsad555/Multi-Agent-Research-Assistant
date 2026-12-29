# Multi-Agent Research Assistant

A Streamlit web application powered by a 9-node **LangGraph** pipeline that searches **arXiv**, downloads and extracts text from a selected paper's PDF, generates structured summaries and a single-paper research report using **Groq** LLMs, performs in-memory **TF-IDF** lexical retrieval, formats basic citations, and exports a 6-slide **PowerPoint (`.pptx`)** deck—with a follow-up Q&A chat panel.

---

## Features

- **Live arXiv Search & Re-ranking** (`tools/arxiv_tool.py`): Queries the arXiv API with title/abstract exact-match re-ranking and exponential backoff with uniform jitter (`0.5–1.0 s`) on HTTP 429 rate limits.
- **PDF Text Extraction** (`tools/pdf_reader.py`): Streams PDFs directly from arXiv URLs and extracts text from up to 15 pages using `pypdf`.
- **9-Node LangGraph Pipeline** (`graph.py`): Runs a typed `ResearchState` workflow across specialized LLM-powered and rule-based nodes.
- **Groq LLM Client with Fallback** (`tools/llm.py`): Calls Groq Cloud (`temperature=0.1`, `max_tokens=1500`) and falls back sequentially across `openai/gpt-oss-120b` → `qwen/qwen3.8-27b` → `openai/gpt-oss-20b` if an API call fails.
- **In-Memory Sparse Lexical Retrieval** (`tools/vector_store.py`): Uses `scikit-learn` `TfidfVectorizer` and NumPy dot-product ranking over generated summaries.
- **Structured Report & Citations** (`agents/report_agent.py`, `agents/citation_agent.py`): Generates a 6-section report for the selected paper along with a title/author citation string.
- **PowerPoint Export** (`agents/slides_agent.py`): Requests a 6-slide JSON schema from the LLM and builds `outputs/slides.pptx` with `python-pptx` (with a basic fallback slide if JSON parsing fails).
- **Streamlit Web UI & Follow-up Chat** (`app.py`, `chat_ui.py`): Candidate paper review, single-paper selection, report/citation display, `.pptx` download, and a report-grounded Q&A panel.

---

## Project Structure

```text
Multi-Agent-Research-Assistant/
├── agents/
│   ├── memory_agent.py       # Appends topic to an in-memory Python list
│   ├── research_agent.py     # Searches arXiv and filters selected papers
│   ├── pdf_agent.py          # Downloads and extracts PDF text (up to first 2 papers)
│   ├── summarize_agent.py    # LLM summary using metadata + first 2,000 PDF chars
│   ├── rag_agent.py          # TF-IDF indexing and retrieval over generated summaries
│   ├── fact_agent.py         # LLM note-cleaning and organization step
│   ├── report_agent.py       # Single-paper 6-section research report (papers[0])
│   ├── citation_agent.py     # Formats "Title - Authors" citations
│   └── slides_agent.py       # Generates 6-slide .pptx deck via JSON + python-pptx
├── tools/
│   ├── arxiv_tool.py         # arXiv API search, backoff/jitter, heuristic re-ranking
│   ├── llm.py                # Groq client and model fallback cascade
│   ├── pdf_reader.py         # HTTP PDF streaming and pypdf text extraction
│   └── vector_store.py       # In-memory TfidfVectorizer + cosine dot-product lookup
├── ui/                       # Legacy UI helper modules (not imported by app.py)
│   ├── chat.py
│   ├── progress.py
│   ├── sidebar.py
│   └── styles.css
├── app.py                    # Main Streamlit application
├── chat_ui.py                # Follow-up Q&A chat component used by app.py
├── config.py                 # Legacy configuration file (not imported by active code)
├── graph.py                  # 9-node LangGraph StateGraph definition
├── state.py                  # TypedDict schema (ResearchState)
├── requirements.txt          # Active Python dependencies
└── README.md
```

---

## Tech Stack

- **Runtime:** Python 3.10+
- **Orchestration:** LangGraph
- **LLM Inference:** Groq SDK (`openai/gpt-oss-120b`, fallback to `qwen/qwen3.8-27b`, `openai/gpt-oss-20b`)
- **Literature Retrieval:** `arxiv` Python client
- **PDF Parsing:** `requests` + `pypdf`
- **Lexical Retrieval:** `scikit-learn` (`TfidfVectorizer`) + `numpy`
- **Slide Generation:** `python-pptx`
- **Web Interface:** Streamlit
- **Config Loading:** `python-dotenv`

---

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/MuhammadAsad555/Multi-Agent-Research-Assistant.git
   cd Multi-Agent-Research-Assistant
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   ```
   - Windows:
     ```bash
     .venv\Scripts\activate
     ```
   - Linux / macOS:
     ```bash
     source .venv/bin/activate
     ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

---

## Environment Variables

Create a `.env` file in the repository root:

```env
GROQ_API_KEY=your_groq_api_key
# Optional: override the primary Groq model (default: openai/gpt-oss-120b)
GROQ_MODEL=openai/gpt-oss-120b
```

---

## Run the Application

```bash
streamlit run app.py
```

By default, Streamlit serves the app at `http://localhost:8501`.

---

## Pipeline Workflow

In `app.py`, the user searches arXiv (`search_arxiv`), reviews candidate papers, selects **one** paper, and triggers `build_graph().invoke(...)`. The LangGraph workflow executes sequentially:

```text
memory → research → pdf → summarize → rag → fact → report → citation → slides → END
```

1. **Memory Agent** (`memory_agent.py`): Appends the research topic to the in-memory `memory` list.
2. **Research Agent** (`research_agent.py`): Queries arXiv (or filters the provided `papers` list by `selected_papers`) and formats preliminary citations.
3. **PDF Agent** (`pdf_agent.py`): Fetches PDF text (up to 15 pages each) for at most the first 2 papers.
4. **Summarize Agent** (`summarize_agent.py`): Prompts Groq to summarize the paper using its metadata, abstract, and the first 2,000 characters of extracted PDF text.
5. **RAG Agent** (`rag_agent.py`): Builds an in-memory TF-IDF index over the generated `summaries` list and retrieves up to the top 3 matching entries for the topic query.
6. **Fact Agent** (`fact_agent.py`): Prompts Groq to clean and organize the retrieved research notes.
7. **Report Agent** (`report_agent.py`): Synthesizes a 6-section research report for `papers[0]` using its metadata, abstract, and up to 2,000 characters of notes.
8. **Citation Agent** (`citation_agent.py`): Formats `"Title - Authors"` citations for the papers in state.
9. **Slides Agent** (`slides_agent.py`): Prompts Groq for a 6-slide JSON payload and saves `outputs/slides.pptx`.

After the graph completes, `app.py` displays the citations, report, and a download button for the PowerPoint file, and passes up to the first 3,000 characters of the report to the follow-up Q&A chat (`chat_ui.py`).

---

## Current Limitations & Planned Improvements

- **Single-paper analysis scope:** The UI selects one paper, and `report_agent.py` only reads `papers[0]`.
- **PDF & text truncation:** `pdf_agent.py` reads at most `papers[:2]`, `pdf_reader.py` stops after 15 pages, `summarize_agent.py` keeps only the first 2,000 characters of PDF text, `report_agent.py` keeps only the first 2,000 characters of notes, and `chat_ui.py` passes only the first 3,000 characters of the report.
- **RAG over summaries:** `rag_agent.py` indexes LLM-generated `summaries` rather than chunks of the extracted PDF text.
- **Note-cleaning Fact Agent:** `fact_agent.py` currently cleans and organizes notes rather than checking claims against source PDF passages; there is no NLI/entailment verification or conditional retry loop yet.
- **Citation formatting:** `citation_agent.py` overwrites the numbered citations produced by `research_agent.py` and does not include DOI or arXiv ID metadata.
- **Slides:** `slides_agent.py` populates slide titles and bullet content only (no speaker notes).
- **Session persistence:** `memory_agent.py` stores topics only in memory for the current run.

Planned work includes chunk-based TF-IDF retrieval over full PDF text, claim-to-source verification with a conditional LangGraph retry edge, improved citation formatting with provenance metadata, slide speaker notes, and systematic evaluation against a no-RAG baseline.

---

## License

This project is intended for educational and academic purposes.

<div align="center">

# Multi-Agent Research Assistant

**An end-to-end, multi-agent academic research workflow powered by LangGraph, Groq, arXiv, and Streamlit.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C)](https://langchain-ai.github.io/langgraph/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Groq](https://img.shields.io/badge/LLM-Groq%20Cloud-F55036)](https://groq.com/)
[![arXiv](https://img.shields.io/badge/Source-arXiv%20API-B31B1B)](https://arxiv.org/)

[Overview](#overview) •
[Architecture](#architecture) •
[Pipeline Agents](#pipeline-agents) •
[Getting Started](#getting-started) •
[Usage](#usage) •
[Project Structure](#project-structure) •
[Scope & Roadmap](#scope--roadmap)

</div>

---


## Overview

  **Multi-Agent Research Assistant** is a Final Year Project (FYP) web application that streamlines academic literature analysis from paper discovery to presentation delivery. Given a research topic, the system searches **arXiv** with exact-match heuristic re-ranking, streams and parses the selected paper's PDF, orchestrates a **9-node LangGraph pipeline** backed by **Groq** LLMs and in-memory **TF-IDF** retrieval, and outputs a structured 6-section research report, formatted citations, an exportable **PowerPoint (`.pptx`)** deck, and an interactive follow-up Q&A assistant.

### Key Capabilities

- **Precision arXiv Discovery (`tools/arxiv_tool.py`)**: Executes a multi-stage search cascade (`ti:"..."`, `ti:"..." OR abs:"..."`, quoted phrase, and broad fallback) with exponential backoff + jitter (`0.5–1.0 s`) on HTTP 429 rate limits, then re-ranks candidates to prioritize exact title and abstract matches.
- **9-Node LangGraph Orchestration (`graph.py`)**: Coordinates modular agents over a typed `ResearchState` (`state.py`) from session tracking and PDF ingestion through summarization, retrieval, report synthesis, citation formatting, and slide export.
- **Resilient LLM Inference (`tools/llm.py`)**: Uses the Groq SDK (`temperature=0.1`, `max_tokens=1500`) with an automatic model fallback cascade across `openai/gpt-oss-120b` → `qwen/qwen3.8-27b` → `openai/gpt-oss-20b`.
- **In-Memory Lexical Retrieval (`tools/vector_store.py`)**: Indexes generated paper summaries using `scikit-learn` `TfidfVectorizer` and ranks relevance via NumPy dot-product scoring.
- **Multi-Format Research Deliverables (`app.py`, `chat_ui.py`)**: Produces a 6-section structured report, citation list, downloadable 6-slide presentation (`research_slides.pptx`), and a persistent follow-up Q&A panel.

---


## Architecture

```mermaid
flowchart TD
    A["User Enters Topic (app.py)"] --> B["arXiv Search & Re-ranking (tools/arxiv_tool.py)"]
    B --> C["Candidate Review & Paper Selection"]
    C --> D["memory: Append Topic to Session History"]
    D --> E["research: Filter Selected Paper & Seed Citations"]
    E --> F["pdf: Stream & Extract PDF Text (pypdf)"]
    F --> G["summarize: Structured LLM Paper Summary"]
    G --> H["rag: Build TF-IDF Index & Retrieve Context"]
    H --> I["fact: Clean & Organize Retrieved Notes"]
    I --> J["report: Generate 6-Section Research Report"]
    J --> K["citation: Format Paper Citations"]
    K --> L["slides: Build 6-Slide Deck (outputs/slides.pptx)"]
    L --> M["Findings View & Follow-up Q&A (chat_ui.py)"]
````

---

## Pipeline Agents

The `build_graph()` function in `graph.py` compiles a sequential `StateGraph(ResearchState)` across the nine nodes below:

| Order | Node        | Module                      | Responsibility                                                                                                                                                         |
| :---: | :---------- | :-------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|   1   | `memory`    | `agents/memory_agent.py`    | Appends the current `topic` to the in-memory `memory` list in state.                                                                                                   |
|   2   | `research`  | `agents/research_agent.py`  | Filters supplied `papers` by `selected_papers` (or queries `search_arxiv(topic)[:5]`) and initializes numbered citations.                                              |
|   3   | `pdf`       | `agents/pdf_agent.py`       | Streams PDFs via `read_pdf_from_url` for up to `papers[:2]` (max `15` pages per PDF, `12 s` timeout).                                                                  |
|   4   | `summarize` | `agents/summarize_agent.py` | Prompts the LLM to produce a structured summary (Problem, Methodology, Findings, Limitations, Future Work) using metadata, abstract, and up to `2,000` PDF characters. |
|   5   | `rag`       | `agents/rag_agent.py`       | Indexes `summaries` with `TfidfVectorizer(stop_words="english")` and retrieves up to the top `3` entries matching `topic`.                                             |
|   6   | `fact`      | `agents/fact_agent.py`      | Prompts the LLM to clean and organize the retrieved `rag_context` into `verified_report`.                                                                              |
|   7   | `report`    | `agents/report_agent.py`    | Synthesizes a 6-section research report for `papers[0]` using metadata, abstract, and up to `2,000` characters of analyzed notes.                                      |
|   8   | `citation`  | `agents/citation_agent.py`  | Formats `"Title - Authors"` citation strings for the papers in state.                                                                                                  |
|   9   | `slides`    | `agents/slides_agent.py`    | Requests a 6-slide JSON payload from the LLM and writes `outputs/slides.pptx` using `python-pptx` (with a 1-slide fallback if JSON parsing fails).                     |

<details>
<summary><strong>ResearchState Schema (<code>state.py</code>)</strong></summary>

| Field             | Type         | Description                                                              |
| :---------------- | :----------- | :----------------------------------------------------------------------- |
| `topic`           | `str`        | User research query                                                      |
| `selected_papers` | `List[Dict]` | Paper(s) chosen by the user for analysis                                 |
| `papers`          | `List[Dict]` | Candidate/filtered paper payloads (`title`, `summary`, `pdf`, `authors`) |
| `pdf_texts`       | `List[str]`  | Extracted PDF plain text                                                 |
| `summaries`       | `List[str]`  | Per-paper structured LLM summaries                                       |
| `rag_context`     | `str`        | Top-ranked TF-IDF retrieved context                                      |
| `verified_report` | `str`        | Cleaned and organized notes from `fact_agent`                            |
| `report`          | `str`        | Final 6-section Markdown research report                                 |
| `citations`       | `List[str]`  | Formatted citation entries                                               |
| `slides`          | `str`        | Filesystem path to generated `.pptx` presentation                        |
| `memory`          | `List[str]`  | In-memory list of explored topics                                        |

</details>

---

## Tech Stack

  | Layer | Technology | Role |
  | :--- | :--- | :--- |
  | **Runtime** | Python 3.10+ | Core execution environment |
  | **Orchestration** | `langgraph` | Typed `StateGraph` multi-agent workflow |
  | **LLM Inference** | `groq` | Cloud LLM chat completions with multi-model fallback |
  | **Literature Search** | `arxiv` | Academic paper search and metadata retrieval |
  | **PDF Processing** | `requests`, `pypdf` | HTTP PDF streaming and page-level text extraction |
  | **Lexical Retrieval** | `scikit-learn`, `numpy` | TF-IDF vectorization and dot-product similarity ranking |
  | **Presentation Export** | `python-pptx` | Programmatic `.pptx` slide deck generation |
  | **Web Interface** | `streamlit` | Interactive research dossier UI and Q&A panel |
  | **Configuration** | `python-dotenv` | Environment variable loading from `.env` |

---

## Getting Started

### Prerequisites

- **Python 3.10** or higher
- A **Groq API key** ([console.groq.com](https://console.groq.com/))
- Active internet connectivity for arXiv API queries, PDF streaming, and Groq inference

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/MuhammadAsad555/Multi-Agent-Research-Assistant.git
   cd Multi-Agent-Research-Assistant
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv
   ```

     ```
   - **Windows (PowerShell):**
     ```powershell
     .venv\Scripts\Activate.ps1
     ```
   - **Windows (CMD):**
     ```cmd
     .venv\Scripts\activate.bat
     ```
   - **Linux / macOS:**
     ```bash
     source .venv/bin/activate
     ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```


### Configuration

Create a `.env` file in the repository root:

```env
GROQ_API_KEY=your_groq_api_key
# Optional: override the primary Groq model (defaults to openai/gpt-oss-120b)
GROQ_MODEL=openai/gpt-oss-120b
```


| Variable       | Required | Default               | Description                                                                                                          |
| :------------- | :------: | :-------------------- | :------------------------------------------------------------------------------------------------------------------- |
| `GROQ_API_KEY` |   Yes    | —                     | API key used by `tools/llm.py` to authenticate with Groq Cloud.                                                      |
| `GROQ_MODEL`   |    No    | `openai/gpt-oss-120b` | Primary model tried before falling back through `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, and `openai/gpt-oss-20b`. |

### Run the Application

```bash
streamlit run app.py
```

Streamlit serves the web interface locally at `http://localhost:8501`.

---

## Usage

The Streamlit interface guides you through a four-step research workflow plus an interactive assistant:

1. **Step 01 — Define scope**: Enter a research topic (e.g., `retrieval-augmented generation for scientific QA`) and click **Run Research**.
2. **Step 02 — Review candidates**: Inspect the top ranked arXiv papers, including titles, author lists, direct PDF links, and abstracts.
3. **Step 03 — Select for deep analysis**: Choose a paper from the dropdown and click **Generate Report** to run the 9-node LangGraph pipeline.
4. **Step 04 — Findings**: Review the generated **Citations**, read the 6-section **Final Research Report**, and click **Download Slides** to save `research_slides.pptx` (generated on disk at `outputs/slides.pptx`).
5. **Consult the assistant**: Use the always-available Q&A panel at the bottom of the page (`chat_ui.py`) to ask follow-up questions grounded in the generated report (up to the first `3,000` characters) or general ML concept questions before a report is generated.

---

## Project Structure

```text
Multi-Agent-Research-Assistant/
├── agents/                    # LangGraph node implementations
│   ├── memory_agent.py        # Topic history tracking
│   ├── research_agent.py      # Paper filtering & initial citation formatting
│   ├── pdf_agent.py           # PDF download orchestration (up to 2 papers)
│   ├── summarize_agent.py     # LLM structured summary generation
│   ├── rag_agent.py           # TF-IDF indexing & retrieval over summaries
│   ├── fact_agent.py          # LLM note cleaning & organization
│   ├── report_agent.py        # 6-section research report synthesis
│   ├── citation_agent.py      # Final citation formatting
│   └── slides_agent.py        # 6-slide JSON-to-PPTX generator
├── tools/                     # Shared utilities & external integrations
│   ├── arxiv_tool.py          # Multi-query arXiv search, backoff/jitter, re-ranking
│   ├── llm.py                 # Groq client & multi-model fallback cascade
│   ├── pdf_reader.py          # Streaming PDF fetcher & pypdf text extraction
│   └── vector_store.py        # In-memory TfidfVectorizer & dot-product search
├── ui/                        # Legacy UI helper modules (unused by app.py)
│   ├── chat.py
│   ├── progress.py
│   ├── sidebar.py
│   └── styles.css
├── app.py                     # Main Streamlit application & styling
├── chat_ui.py                 # Report-grounded follow-up Q&A component
├── config.py                  # Legacy configuration constants (unused by active code)
├── graph.py                   # 9-node LangGraph StateGraph definition
├── state.py                   # ResearchState TypedDict schema
├── requirements.txt           # Python dependencies
├── .gitignore                 # Ignore rules (.venv, .env, outputs/, etc.)
└── README.md
```

---

## Scope & Roadmap

### Current Scope Boundaries

- **Single-paper synthesis**: The UI selects one paper per run, and `report_agent.py` builds the report around `papers[0]`.
- **Context window limits**: `pdf_reader.py` extracts up to `15` pages per PDF; `summarize_agent.py` and `report_agent.py` cap PDF/note excerpts at `2,000` characters; `chat_ui.py` supplies up to `3,000` characters of the report to follow-up Q&A.
- **Summary-level RAG**: `rag_agent.py` currently indexes generated `summaries` rather than full chunked PDF text.
- **Note organization vs. verification**: `fact_agent.py` cleans and organizes retrieved notes without cross-checking claims against source PDF spans.
- **Ephemeral session state**: `memory_agent.py` maintains topic history in memory for the current run rather than persisting across restarts.

### Planned Improvements

- [ ] **Chunked Full-PDF Retrieval**: Split full extracted PDF text into overlapping chunks for finer-grained TF-IDF or dense semantic retrieval.
- [ ] **Claim-to-Source Verification**: Upgrade `fact_agent.py` with source-grounded verification and conditional LangGraph retry edges.
- [ ] **Multi-Paper Synthesis**: Allow selecting multiple candidate papers for comparative literature reviews and cross-paper tables.
- [ ] **Richer Citations & Slides**: Include arXiv IDs / DOIs in `citation_agent.py` and generate speaker notes in `slides_agent.py`.
- [ ] **Automated Evaluation**: Benchmark the RAG-enabled pipeline against a no-RAG baseline on faithfulness and coverage metrics.

---

## Contributing

1. Fork or branch from `main` (`git checkout -b feat/your-feature`).
2. Keep changes modular and aligned with the `ResearchState` contract in `state.py`.
3. Verify the Streamlit workflow locally before committing (do not commit `.env` or generated `outputs/` artifacts).
4. Open a pull request describing your changes and test results.

---

## License

Developed for academic and educational purposes as a Final Year Project (FYP).

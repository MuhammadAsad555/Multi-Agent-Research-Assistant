from tools.llm import llm

def summarize_agent(state):
    state_papers = state.get("papers", [])
    selected = state.get("selected_papers", [])

    papers_to_summarize = []
    if selected:
        for s in selected:
            if isinstance(s, dict):
                papers_to_summarize.append(s)
            elif isinstance(s, str):
                match = next((p for p in state_papers if p.get("title", "").strip().lower() == s.strip().lower()), None)
                if match:
                    papers_to_summarize.append(match)
                else:
                    papers_to_summarize.append({"title": s, "authors": [], "summary": ""})
    elif state_papers:
        papers_to_summarize = state_papers[:1]

    summaries = []
    for i, paper in enumerate(papers_to_summarize):
        paper_title = paper.get('title', '')
        paper_authors = paper.get('authors', [])
        paper_summary = paper.get('summary', '')

        pdf_texts = state.get("pdf_texts", [])
        pdf_context = ""
        if pdf_texts and i < len(pdf_texts) and pdf_texts[i]:
            pdf_context = f"\nPaper Excerpt:\n{pdf_texts[i][:2000]}"

        text = f"""
Title:
{paper_title}

Authors:
{', '.join(paper_authors)}

Summary:
{paper_summary}
{pdf_context}
"""

        prompt = f"""
You are a research assistant.

Create a detailed summary ONLY for this paper.

{text}

Include:
- Research Problem
- Methodology
- Findings
- Limitations
- Future Work

Do NOT invent information.
"""

        summary = llm(prompt)
        summaries.append(summary)

    return {
        "summaries": summaries
    }
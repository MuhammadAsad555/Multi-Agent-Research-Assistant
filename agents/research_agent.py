from tools.arxiv_tool import search_arxiv

def research_agent(state):
    topic = state.get("topic", "")
    existing_papers = state.get("papers", [])
    if existing_papers:
        papers = list(existing_papers)
    else:
        papers = search_arxiv(topic)[:5]
    
    selected_inputs = state.get("selected_papers", [])

    if selected_inputs:
        selected_titles = []
        for item in selected_inputs:
            if isinstance(item, dict):
                selected_titles.append(item.get("title", "").strip().lower())
            else:
                selected_titles.append(str(item).strip().lower())

        filtered_papers = [
            p for p in papers 
            if p.get("title", "").strip().lower() in selected_titles
        ]
        if filtered_papers:
            papers = filtered_papers

    citations = []
    for i, paper in enumerate(papers, start=1):
        authors = paper.get("authors", [])
        author_str = ", ".join(authors) if authors else "Unknown"
        citations.append(
            f'{i}. "{paper.get("title", "")}" - {author_str}'
        )

    return {
        "papers": papers,
        "citations": citations
    }
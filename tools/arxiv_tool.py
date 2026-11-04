import arxiv
import time
import random
import re

def search_arxiv(query, max_results=5, max_retries=3):
    clean_query = query.strip().replace('"', '').strip()
    if not clean_query:
        return []

    client = arxiv.Client(
        page_size=15,
        delay_seconds=2,
        num_retries=3
    )

    # Search Strategies for Exact Topic Matching:
    # 1. Exact title match or title phrase: ti:"{query}"
    # 2. Exact phrase in title or abstract: ti:"{query}" OR abs:"{query}"
    # 3. Quoted phrase search: "{query}"
    # 4. Fallback broad search: {query}
    search_queries = [
        f'ti:"{clean_query}"',
        f'ti:"{clean_query}" OR abs:"{clean_query}"',
        f'"{clean_query}"',
        clean_query
    ]

    candidates = {}
    delay = 1

    for sq in search_queries:
        for attempt in range(max_retries):
            try:
                search = arxiv.Search(
                    query=sq,
                    max_results=12,
                    sort_by=arxiv.SortCriterion.Relevance
                )
                results_generator = client.results(search)
                for result in results_generator:
                    title = result.title.replace("\n", " ").strip()
                    # Normalize whitespace
                    title = re.sub(r'\s+', ' ', title)
                    if title and title not in candidates:
                        candidates[title] = {
                            "title": title,
                            "summary": re.sub(r'\s+', ' ', result.summary.replace("\n", " ").strip()),
                            "pdf": result.pdf_url,
                            "authors": [a.name for a in result.authors]
                        }
                break  # Successful fetch for this query variation
            except Exception as e:
                error_message = str(e).lower()
                print(f"Arxiv search for '{sq}' attempt {attempt + 1} failed: {e}")
                if "429" in error_message or "too many requests" in error_message:
                    delay *= 2
                    time.sleep(delay + random.uniform(0.5, 1.0))
                    continue
                else:
                    break

        # If we have gathered enough high-quality candidates, break early
        if len(candidates) >= 10:
            break

    # If all searches returned nothing, provide a graceful fallback
    if not candidates:
        return [{
            "title": f"No exact papers found for: {query}",
            "summary": "Try a different or slightly broader research topic keyword.",
            "pdf": "",
            "authors": []
        }]

    # Intelligent Re-ranking to prioritize EXACT searched topic matches
    q_lower = clean_query.lower()
    q_words = [w for w in re.split(r'\W+', q_lower) if len(w) > 1]
    
    scored_papers = []
    for paper in candidates.values():
        t_lower = paper["title"].lower()
        s_lower = paper["summary"].lower()
        score = 0

        # 1. Exact title equality (highest possible priority, e.g. "Machine Learning")
        clean_t = re.sub(r'[^a-z0-9 ]', '', t_lower).strip()
        clean_q = re.sub(r'[^a-z0-9 ]', '', q_lower).strip()
        if clean_t == clean_q:
            score += 2000

        # 2. Title starts with the exact searched topic
        elif t_lower.startswith(q_lower):
            score += 1000

        # 3. Exact query phrase appears anywhere in title
        elif q_lower in t_lower:
            score += 500

        # 4. Title contains all query words
        elif q_words and all(w in t_lower for w in q_words):
            score += 250

        # 5. Proportion of query words in title
        if q_words:
            matched_words = sum(1 for w in q_words if w in t_lower)
            score += (matched_words / len(q_words)) * 100

        # 6. Abstract starts with or prominently features exact phrase
        if s_lower.startswith(q_lower):
            score += 80
        elif q_lower in s_lower:
            score += 40

        scored_papers.append((score, paper))

    # Sort descending by relevance score
    scored_papers.sort(key=lambda x: x[0], reverse=True)

    # Return top max_results papers
    top_papers = [paper for _, paper in scored_papers[:max_results]]
    return top_papers
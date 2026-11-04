from tools.llm import llm

def report_agent(state):
    papers = state.get("papers", [])

    if not papers:
        return {
            "report": "No paper selected."
        }

    paper = papers[0]
    extra_notes = state.get("verified_report", "").strip()
    summaries = state.get("summaries", [])
    if not extra_notes and summaries:
        extra_notes = summaries[0]

    notes_section = f"\nAdditional Analyzed Notes:\n{extra_notes[:2000]}\n" if extra_notes else ""

    prompt = f"""
Create a comprehensive research report ONLY from this paper.

Title:
{paper.get('title', 'Unknown')}

Authors:
{', '.join(paper.get('authors', []))}

Summary:
{paper.get('summary', 'No summary payload provided.')}
{notes_section}
STRICT RULE:
Do not invent information.
Do not use any other topic.
Use only this paper.

Include clearly formatted sections:
1. Title & Executive Overview
2. Abstract
3. Key Findings & Contributions
4. Methodology & Architecture
5. Critical Analysis & Limitations
6. Future Research Directions
"""

    report = llm(prompt)

    return {
        "report": report
    }
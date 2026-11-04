from tools.pdf_reader import read_pdf_from_url


def pdf_agent(state):
    texts = []
    papers = state.get("papers", [])

    for paper in papers[:2]:
        pdf_url = paper.get("pdf", "")
        if pdf_url:
            text = read_pdf_from_url(pdf_url)
            if text:
                texts.append(text)

    return {
        "pdf_texts": texts
    }
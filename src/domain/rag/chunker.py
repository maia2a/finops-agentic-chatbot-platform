import re


def chunk_document_by_sections(content: str, max_chunk_size: int = 800) -> list[str]:
    """Split markdown by semantic sections (headers) with size cap."""
    sections = re.split(r"(?m)^#{1,3}\s+", content)
    chunks: list[str] = []
    for section in sections:
        section = section.strip()
        if not section:
            continue
        if len(section) <= max_chunk_size:
            chunks.append(section)
            continue
        paragraphs = [p.strip() for p in section.split("\n\n") if p.strip()]
        current = ""
        for para in paragraphs:
            if len(current) + len(para) + 2 <= max_chunk_size:
                current = f"{current}\n\n{para}".strip()
            else:
                if current:
                    chunks.append(current)
                current = para
        if current:
            chunks.append(current)
    return chunks

"""Text splitter utility using LangChain RecursiveCharacterTextSplitter."""
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import settings


def create_splitter() -> RecursiveCharacterTextSplitter:
    """Create a text splitter configured for the project."""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", "。", "！", "？", "；", ".", "!", "?", ";", " ", ""],
        keep_separator=False,
    )


def split_text(text: str, metadata: dict | None = None) -> list[dict]:
    """Split text into chunks with metadata.

    Returns list of dicts: {"content": str, "metadata": dict}
    """
    splitter = create_splitter()
    docs = splitter.create_documents([text], metadatas=[metadata] if metadata else None)
    return [
        {"content": doc.page_content, "metadata": doc.metadata}
        for doc in docs
    ]

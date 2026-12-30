from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 800  # characters
CHUNK_OVERLAP = 120

splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)


def splitPages(pages, document_id, source):
    """Split (page number, text) pairs into chunks that know where they came from."""
    return splitter.create_documents(
        [text for _, text in pages],
        metadatas=[
            {"document_id": document_id, "source": source, "page": number} for number, _ in pages
        ],
    )

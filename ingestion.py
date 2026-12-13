from pathlib import Path
import chromadb
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex, StorageContext, Settings
from llama_index.core.node_parser import MarkdownNodeParser, SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

CHUNK_SIZE = 280
CHUNK_OVERLAP = 20
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
CHROMA_PATH = "./chroma_db"
COLLECTION = "inventory_supply"

DOC_TYPES = {
    "inventory_supply.md": "item",
    "item_details.md": "item",
    "purchasing_policy.md": "policy",
    "supplier_performance.md": "supplier",
    "emergency_procedures.md": "emergency",
    "purchase_history.md": "history",
}


def add_metadata(file_path: str) -> dict:
    name = Path(file_path).name
    return {"file_name": name, "doc_type": DOC_TYPES.get(name, "other")}


def build_index():
    Settings.embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)
    documents = SimpleDirectoryReader(
        input_dir="data", required_exts=[".md"], file_metadata=add_metadata
    ).load_data()
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    collection = client.get_or_create_collection(COLLECTION)
    storage_context = StorageContext.from_defaults(vector_store=ChromaVectorStore(chroma_collection=collection))
    VectorStoreIndex.from_documents(
        documents, storage_context=storage_context,
        transformations=[MarkdownNodeParser(), SentenceSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)],
        show_progress=True,
    )
    print("Documents:", len(documents), "| Chunks:", collection.count())


if __name__ == "__main__":
    build_index()

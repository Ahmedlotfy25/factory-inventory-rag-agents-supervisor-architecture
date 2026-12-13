import chromadb
from llama_index.core import VectorStoreIndex, Settings
from llama_index.core.vector_stores import MetadataFilters, MetadataFilter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.ollama import Ollama
from llama_index.vector_stores.chroma import ChromaVectorStore
from config import MODEL, NUM_CTX, REQUEST_TIMEOUT
from ollama_server import ensure_ollama

ensure_ollama()

TOP_K = 5
Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
Settings.llm = Ollama(model=MODEL, temperature=0, context_window=NUM_CTX,
                      request_timeout=float(REQUEST_TIMEOUT), keep_alive="60m")

_collection = chromadb.PersistentClient(path="./chroma_db").get_collection("inventory_supply")
_index = VectorStoreIndex.from_vector_store(ChromaVectorStore(chroma_collection=_collection))


def _engine(doc_type: str):
    f = MetadataFilters(filters=[MetadataFilter(key="doc_type", value=doc_type)])
    return _index.as_query_engine(similarity_top_k=TOP_K, filters=f, response_mode="compact")


ENGINES = {t: _engine(t) for t in ["policy", "supplier", "emergency", "history", "item"]}

from langchain_ollama import ChatOllama
from config import MODEL, NUM_CTX, REQUEST_TIMEOUT
from ollama_server import ensure_ollama

ensure_ollama()

llm = ChatOllama(
    model=MODEL,
    temperature=0,
    num_ctx=NUM_CTX,
    keep_alive="60m",
    client_kwargs={"timeout": REQUEST_TIMEOUT},
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pathlib import Path

from api import chat_router, chroma_router, mcp_router, memory_router
from config import settings

app = FastAPI(title="Brain Memory API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_origin_regex=settings.cors_allow_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(chat_router)
app.include_router(chroma_router)
app.include_router(mcp_router)
app.include_router(memory_router)


@app.get("/")
def home():
    return FileResponse(Path(__file__).resolve().parent / "static" / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "env": settings.env}


@app.get("/app-info")
def app_info() -> dict:
    return {"model": settings.ollama_model, "provider": "Ollama"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=settings.env == "local")

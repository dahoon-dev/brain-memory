"""
API 라우터 전용 파일.
엔드포인트 정의만 두고 상세 로직은 service 폴더로 분리한다.
"""

from fastapi import APIRouter, HTTPException, Query, Request

from service import chat_service, chroma_service, mcp_service
from config import settings
from service.memory_store import MemoryStore
from service.schemas import ChatRequest, ChromaAddRequest, ChromaSearchRequest, MemoryChatRequest, MemoryRequest
from service import memory_chat

chat_router = APIRouter(tags=["chat"])
chroma_router = APIRouter(prefix="/chroma", tags=["chroma"])
mcp_router = APIRouter(prefix="/mcp", tags=["mcp"])
memory_router = APIRouter(prefix="/memories", tags=["memories"])
memory_store = MemoryStore(settings.memory_db_path)


@memory_router.post('/chat')
async def chat_with_memories(payload: MemoryChatRequest):
    if not payload.message.strip():
        raise HTTPException(status_code=422, detail='메시지를 입력해 주세요.')
    history = [item.model_dump() for item in payload.history]
    try:
        return await memory_chat.reply(payload.message.strip(), history, payload.allow_save, str(memory_store.path))
    except ExceptionGroup as group:
        errors = list(group.exceptions)
        while len(errors) == 1 and isinstance(errors[0], ExceptionGroup):
            errors = list(errors[0].exceptions)
        if len(errors) == 1 and isinstance(errors[0], HTTPException):
            raise errors[0] from group
        raise HTTPException(status_code=502, detail='MCP 연결을 처리하지 못했습니다.') from group


def _clean_memory(payload: MemoryRequest):
    title, content = payload.title.strip(), payload.content.strip()
    if not title or not content:
        raise HTTPException(status_code=422, detail="title and content must not be blank")
    if any(len(tag.strip()) > 50 for tag in payload.tags):
        raise HTTPException(status_code=422, detail="each tag must be at most 50 characters")
    return title, content, payload.tags


@memory_router.post("", status_code=201)
def create_memory(payload: MemoryRequest):
    return memory_store.create(*_clean_memory(payload))


@memory_router.get("")
def search_memories(q: str = "", tag: str | None = None,
                    limit: int = Query(default=20, ge=1, le=100),
                    offset: int = Query(default=0, ge=0)):
    return memory_store.search(q, tag, limit, offset)


@memory_router.get("/{memory_id}")
def get_memory(memory_id: str):
    memory = memory_store.get(memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return memory


@memory_router.put("/{memory_id}")
def update_memory(memory_id: str, payload: MemoryRequest):
    memory = memory_store.update(memory_id, *_clean_memory(payload))
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return memory


@memory_router.delete("/{memory_id}", status_code=204)
def delete_memory(memory_id: str):
    if not memory_store.delete(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found")


# 채팅 요청을 처리하고 일반/스트리밍 응답을 반환한다.
@chat_router.post("/chat")
def chat(chat_request: ChatRequest, request_info: Request):
    return chat_service.process_chat_request(chat_request=chat_request, request_info=request_info)


# Chroma 저장소에 문서를 추가한다.
@chroma_router.post("/add")
def chroma_add(chroma_add_request: ChromaAddRequest):
    return chroma_service.add_document(
        text=chroma_add_request.text,
        metadata=chroma_add_request.metadata,
        document_id=chroma_add_request.id,
    )


# Chroma 저장소에서 문서를 검색한다.
@chroma_router.post("/search")
def chroma_search(chroma_search_request: ChromaSearchRequest):
    return chroma_service.search_documents(
        query=chroma_search_request.query,
        number_of_results=chroma_search_request.n_results,
    )


# MCP 작업 요약 정보를 조회한다.
@mcp_router.get("/job")
def mcp_job():
    return mcp_service.get_job_summary_data()


# MCP 예산 요약 정보를 조회한다.
@mcp_router.get("/budget")
def mcp_budget():
    return mcp_service.get_budget_summary_data()

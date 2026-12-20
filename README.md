# Brain Memory

나중에 다시 찾고 싶은 지식과 업무 기록을 로컬에 저장하는 도구입니다. 브라우저에서 기록을 작성하고 제목·본문 검색과 태그로 다시 찾을 수 있습니다. 기존 Ollama 채팅과 Chroma 검색 기능도 별도로 사용할 수 있습니다.

## 전체 화면과 사용 흐름

기록을 검색하고 AI에게 같은 경험을 질문하는 실제 사용 화면입니다. 개발 경험 예시만 담은 별도 데이터베이스에서 촬영했으며, 대기 시간을 줄이기 위해 영상은 **2배속**으로 재생합니다.

![Brain Memory 전체 화면 시연: 기록 검색과 AI 답변](docs/media/brain-memory-demo.gif)

[시연 영상 보기 (MP4)](docs/media/brain-memory-demo.mp4) · [전체 화면 이미지 보기](docs/media/brain-memory-screen.png)

## AI가 기록을 찾는 예시

개발 경험을 정리한 예시 기록을 대상으로, 로컬 모델이 MCP 검색 도구를 호출해 답변한 화면입니다. 두 이미지는 실제 대화 결과이며 개인 기록이 없는 별도 데이터베이스에서 촬영했습니다.

**카드 결제 연동 경험** — 승인 후 내부 저장이 실패했을 때의 대응을 검색합니다.

![카드 결제 연동 경험을 MCP로 검색한 AI 대화 화면](포트폴리오/01-결제-경험-검색.png)

**Elasticsearch 검색 구조 개선 경험** — 브라우저 캐시 기반 검색을 변경한 배경과 구현을 확인합니다.

![Elasticsearch 검색 구조 경험을 MCP로 검색한 AI 대화 화면](포트폴리오/02-검색-구조-경험.png)

위 이미지는 성공적으로 검색된 사례입니다. 질문에 따라 관련 기록을 놓치거나 답변에 기록에 없는 내용을 더할 수 있어, 검색 정확도와 답변의 근거 표시는 개선이 필요합니다.

## 기록 관리

- 제목, 본문, 태그를 가진 기록 작성·수정·삭제
- 제목과 본문에서 여러 단어 검색, 태그 필터와 페이지별 조회
- SQLite 파일에 영구 저장: 외부 AI 서버 없이 사용 가능
- 브라우저 화면과 REST API 제공

```text
브라우저 → 기록 API → SQLite (data/memories.sqlite3)
기존 채팅·벡터 검색 → Ollama / Chroma (선택)
```

## 시작하기

Python 3.11 이상이 필요합니다. 전체 기존 기능을 포함하는 의존성을 설치합니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

브라우저에서 `http://127.0.0.1:8000`을 열어 기록을 관리하고, `http://127.0.0.1:8000/docs`에서 API를 확인합니다. `GET /health`는 실행 상태를 반환합니다. 이전 버전의 `GET /` 상태 확인은 `/health`로 이동했습니다.

## MCP와 AI 채팅

`memory_mcp.py`는 표준 입출력 방식의 MCP 서버입니다. `search_memories`, `get_memory`, `save_memory` 도구를 제공하며 외부 MCP 클라이언트에서 연결할 수 있습니다. 실행 경로와 데이터 파일은 본인의 환경에 맞게 절대 경로로 지정하세요.

```json
{
  "mcpServers": {
    "brain-memory": {
      "command": "/절대경로/brain-memory-work/.venv/bin/python",
      "args": ["/절대경로/brain-memory-work/memory_mcp.py"],
      "env": {"MEMORY_DB_PATH": "/절대경로/brain-memory-work/data/memories.sqlite3"}
    }
  }
}
```

웹 화면 아래의 AI 채팅은 Ollama의 도구 호출 기능으로 이 MCP 서버를 사용합니다. Ollama가 실행 중이어야 하며, 도구 호출을 지원하는 모델을 설치하고 `OLLAMA_MODEL`을 설정해야 합니다. `OLLAMA_BASE_URL`의 기본값은 `http://127.0.0.1:11434`입니다. 웹 채팅에서 저장은 체크박스를 켠 경우에만 허용됩니다. 외부 MCP 클라이언트에서는 해당 클라이언트의 도구 승인 설정을 따릅니다.

예를 들어 Ollama 설치 후 다음과 같이 로컬 모델을 준비할 수 있습니다.

```bash
ollama serve                  # Ollama가 아직 실행 중이 아닌 경우
ollama pull qwen3:4b          # 다른 터미널에서 실행
export OLLAMA_MODEL=qwen3:4b  # 앱 실행 전 설정
```

`OLLAMA_MODEL=qwen3:4b`를 프로젝트의 `.env`에 넣어도 됩니다. 첫 모델 로딩은 시간이 걸릴 수 있습니다.

기록은 기본적으로 실행 디렉터리의 `data/memories.sqlite3`에 저장됩니다. `MEMORY_DB_PATH` 환경 변수로 위치를 바꿀 수 있습니다. 백업할 때는 서버를 멈추고 이 파일을 복사하세요. 기존 Chroma 데이터와 새 기록 DB는 별개이며 자동으로 이관되지 않습니다.

## API 예시

```bash
curl -X POST http://127.0.0.1:8000/memories \
  -H 'Content-Type: application/json' \
  -d '{"title":"배포 확인","content":"배포 후 로그를 확인한다","tags":["운영","배포"]}'

curl -G http://127.0.0.1:8000/memories \
  --data-urlencode 'q=배포 로그' --data-urlencode 'tag=운영'
```

검색어는 공백으로 나눈 모든 단어가 제목 또는 본문에 포함된 기록을 찾습니다. `GET /memories/{id}`, `PUT /memories/{id}`, `DELETE /memories/{id}`로 개별 기록을 관리합니다. 태그는 저장 시 공백을 제거하고 소문자로 통일합니다.

## 기존 AI·MCP 기능

- `/chat`은 Ollama 채팅, `/chroma/add`와 `/chroma/search`는 기존 벡터 저장소를 사용합니다. 모델과 주소는 환경 변수로 설정합니다.
- `/mcp/job`, `/mcp/budget`은 별도의 연동 서버가 있을 때만 사용합니다. `MCP_BASE_URL`을 설정하지 않으면 503 응답을 반환합니다.
- 새 기록 관리 API와 MCP 도구는 키워드 검색을 사용하며 벡터 검색을 수행하지 않습니다.

## 사용 범위

현재 인증 기능이 없으므로 로컬 환경에서만 사용하세요. 외부 네트워크에 공개하면 다른 사용자가 기록을 읽거나 수정할 수 있습니다. 기록에는 민감한 정보를 넣지 말고, 서버와 데이터 파일 접근 권한을 관리하세요.

## 테스트

```bash
python -m unittest discover -s tests -v
```

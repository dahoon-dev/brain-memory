# Brain Memory

대화와 업무 기록을 저장하고 필요할 때 다시 찾기 위한 개인 메모리 서버입니다. Markdown 파일과 Chroma 벡터 저장소를 활용하고, Ollama 임베딩을 이용한 메모리 검색을 구성했습니다.

## 주요 기능

- FastAPI를 통한 대화 요청과 문서 저장·검색
- Markdown 파일을 활용한 메모리 기록 관리
- Ollama 임베딩과 Chroma를 이용한 관련 기록 검색
- Chroma 연결이 불가능할 때 메모리 목록을 이용한 문서 검색
- 연결된 MCP의 채용·예산 요약 정보 조회

## 처리 흐름

```text
기록 → Markdown·Chroma 저장 → 질의 → 관련 기록 검색
                         ↘ Ollama 임베딩 활용
```

벡터 저장소를 사용할 수 없는 경우 문서 검색은 메모리 목록의 문자열 포함 검색으로 대체됩니다. 이때는 검색 방식이 달라지고 프로세스가 종료되면 메모리 목록은 유지되지 않습니다.

## API 사용 예시

서버 실행 후 `/docs`에서 API 명세를 확인할 수 있습니다.

```bash
python -m pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

예를 들어 문서 검색은 `POST /chroma/search`로 요청합니다.

```json
{
  "query": "업무 기록",
  "n_results": 3
}
```

주요 설정과 경로는 [config.py](config.py), API 정의는 [api.py](api.py)를 참고하세요. Ollama를 사용하는 기능은 별도의 Ollama 환경 및 모델 설정이 필요합니다.

## 주요 기술

Python · FastAPI · Chroma · Ollama · Markdown

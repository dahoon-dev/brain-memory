import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from service.memory_store import MemoryStore

os.environ.setdefault('MCP_BASE_URL', '')
import api
from main import app


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old_store = api.memory_store
        api.memory_store = MemoryStore(Path(self.tmp.name) / 'test.db')
        self.addCleanup(setattr, api, 'memory_store', self.old_store)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_record_lifecycle_and_search(self):
        created = self.client.post('/memories', json={
            'title': '배포 기록', 'content': '서버 로그 확인', 'tags': ['업무']
        })
        self.assertEqual(201, created.status_code)
        record = created.json()
        self.assertEqual(1, self.client.get('/memories', params={'q': '서버 로그', 'tag': '업무'}).json()['total'])
        updated = self.client.put('/memories/' + record['id'], json={
            'title': '수정', 'content': '변경', 'tags': ['개발']
        })
        self.assertEqual(['개발'], updated.json()['tags'])
        self.assertEqual(204, self.client.delete('/memories/' + record['id']).status_code)
        self.assertEqual(404, self.client.get('/memories/' + record['id']).status_code)

    def test_validation_and_optional_mcp(self):
        self.assertEqual(422, self.client.post('/memories', json={'title': ' ', 'content': 'a'}).status_code)
        self.assertEqual(422, self.client.get('/memories', params={'limit': 101}).status_code)
        self.assertEqual(503, self.client.get('/mcp/job').status_code)
        self.assertEqual(200, self.client.get('/').status_code)
        self.assertEqual('ok', self.client.get('/health').json()['status'])

    def test_chat_reports_unavailable_ollama(self):
        from fastapi import HTTPException
        with patch('service.memory_chat._ollama_chat', side_effect=HTTPException(status_code=502, detail='Ollama에 연결할 수 없습니다.')):
            response = self.client.post('/memories/chat', json={'message': '안녕'})
        self.assertEqual(502, response.status_code)
        self.assertIn('Ollama', response.json()['detail'])

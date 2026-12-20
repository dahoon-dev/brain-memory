import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from service.memory_chat import reply
from service.memory_store import MemoryStore


class McpChatTest(unittest.IsolatedAsyncioTestCase):
    async def test_search_calls_actual_mcp_server(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'memory.db')
            MemoryStore(path).create('배포 점검', '로그 확인', ['업무'])
            calls = []

            def fake_ollama(messages, tools):
                calls.append(messages.copy())
                if len(calls) == 1:
                    self.assertIn('search_memories', [t['function']['name'] for t in tools])
                    return {'prompt_eval_count': 12, 'eval_count': 3, 'message': {'role': 'assistant', 'content': '', 'tool_calls': [
                        {'function': {'name': 'search_memories', 'arguments': {'query': '배포'}}}
                    ]}}
                self.assertIn('배포 점검', messages[-1]['content'])
                return {'prompt_eval_count': 25, 'eval_count': 8, 'message': {'role': 'assistant', 'content': '로그를 확인하세요.'}}

            with patch.dict(os.environ, {'MEMORY_DB_PATH': path}), patch('service.memory_chat._ollama_chat', fake_ollama):
                result = await reply('배포 기록 찾아줘', [], db_path=path)
            self.assertEqual('로그를 확인하세요.', result['answer'])
            self.assertEqual([{'name': 'search_memories', 'success': True}], result['tools_used'])
            self.assertEqual(37, result['usage']['input_tokens'])
            self.assertEqual(11, result['usage']['output_tokens'])
            self.assertGreaterEqual(result['usage']['elapsed_seconds'], 0)

    async def test_save_requires_permission(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'memory.db')
            count = 0

            def fake_ollama(messages, tools):
                nonlocal count
                count += 1
                if count == 1:
                    return {'message': {'role': 'assistant', 'content': '', 'tool_calls': [
                        {'function': {'name': 'save_memory', 'arguments': {'title': '제목', 'content': '내용'}}}
                    ]}}
                self.assertIn('Saving is disabled', messages[-1]['content'])
                return {'message': {'role': 'assistant', 'content': '저장 권한이 필요합니다.'}}

            with patch.dict(os.environ, {'MEMORY_DB_PATH': path}), patch('service.memory_chat._ollama_chat', fake_ollama):
                result = await reply('기억해줘', [], allow_save=False, db_path=path)
            self.assertEqual('저장 권한이 필요합니다.', result['answer'])
            self.assertEqual(0, MemoryStore(path).search()['total'])

    async def test_save_through_mcp(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'memory.db')
            count = 0

            def fake_ollama(messages, tools):
                nonlocal count
                count += 1
                if count == 1:
                    return {'message': {'role': 'assistant', 'content': '', 'tool_calls': [
                        {'function': {'name': 'save_memory', 'arguments': {'title': '제목', 'content': '내용'}}}
                    ]}}
                return {'message': {'role': 'assistant', 'content': '저장했습니다.'}}

            with patch.dict(os.environ, {'MEMORY_DB_PATH': path}), patch('service.memory_chat._ollama_chat', fake_ollama):
                result = await reply('기억해줘', [], allow_save=True, db_path=path)
            self.assertEqual([{'name': 'save_memory', 'success': True}], result['tools_used'])
            self.assertEqual(1, MemoryStore(path).search()['total'])

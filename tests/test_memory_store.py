import tempfile
import unittest
from pathlib import Path

from service.memory_store import MemoryStore


class MemoryStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'data' / 'memory.db'
        self.store = MemoryStore(self.path)

    def test_persistence_search_tags_and_pagination(self):
        first = self.store.create('배포 기록', '서버 배포 후 로그 확인', ['운영', ' 운영 ', 'API'])
        self.store.create('장애 기록', '서버 응답 오류', ['운영'])
        self.assertEqual(['api', '운영'], first['tags'])
        reopened = MemoryStore(self.path)
        self.assertEqual(first, reopened.get(first['id']))
        result = reopened.search('서버 배포', tag='운영')
        self.assertEqual([first['id']], [item['id'] for item in result['items']])
        self.assertEqual(2, reopened.search(tag='운영', limit=1)['total'])
        self.assertEqual(1, len(reopened.search(tag='운영', limit=1, offset=1)['items']))

    def test_sql_wildcards_are_searched_as_text(self):
        self.store.create('100% 완료', 'task_one', [])
        self.store.create('다른 기록', 'task-two', [])
        self.assertEqual(1, self.store.search('%')['total'])
        self.assertEqual(1, self.store.search('_')['total'])

    def test_update_delete_and_missing_record(self):
        item = self.store.create('이전 제목', '내용', ['old'])
        updated = self.store.update(item['id'], '새 제목', '새 내용', ['new'])
        self.assertEqual(['new'], updated['tags'])
        self.assertEqual(0, self.store.search(tag='old')['total'])
        self.assertTrue(self.store.delete(item['id']))
        self.assertIsNone(self.store.get(item['id']))
        self.assertFalse(self.store.delete(item['id']))
        self.assertIsNone(self.store.update('missing', '제목', '본문', []))


if __name__ == '__main__':
    unittest.main()

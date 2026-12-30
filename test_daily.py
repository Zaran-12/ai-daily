import unittest
from unittest.mock import patch
import daily
class Daily(unittest.TestCase):
    def test_window(self):
        items=[('AI '+str(i),'https://example.com/'+str(i),90000-i) for i in [-1,0,86399,86400]]
        self.assertEqual(len(daily.pick({'36氪':items},90000)),2)
    def test_filter(self):
        for title in ['A股机器人板块下挫','世界新闻','Daily mail']:
            self.assertFalse(daily.relevant('36氪',title))
        self.assertTrue(daily.relevant('36氪','国产大模型发布'))
    def test_urls(self):
        items=[('AI','javascript:void(0)',1),('AI','https://a.com',1),('LLM','https://a.com',1),('AI','https://b.com',1)]
        self.assertEqual(len(daily.pick({'36氪':items},1)),1)
    def test_empty(self):
        with patch('daily.fetch',return_value=[]),self.assertRaises(RuntimeError):
            daily.build()

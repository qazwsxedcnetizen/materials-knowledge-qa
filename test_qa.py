import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from qa import Index, answer


class Integration(unittest.TestCase):
    def setUp(self):
        self.index = Index(Path(__file__).parent/'docs')

    @patch('qa.urllib.request.urlopen')
    def test_model(self, request):
        response = {'choices':[{'message':{'content':'每箱 4 片。'}}]}
        request.return_value = io.BytesIO(json.dumps(response).encode())
        text = answer(self.index,'T600 每箱几片？','mock')
        self.assertIn('每箱 4 片。', text)
        self.assertNotIn('返回原文', text)
        self.assertIn('来源：业务手册.md / T600', text)
        data = json.loads(request.call_args.args[0].data)
        self.assertIn('防滑砖',data['messages'][1]['content'])

    @patch('qa.urllib.request.urlopen')
    def test_reject_changed_quantity(self, request):
        response = {'choices':[{'message':{'content':'每箱 44 片。'}}]}
        request.return_value = io.BytesIO(json.dumps(response).encode())
        text = answer(self.index,'T600 每箱几片？','mock')
        self.assertIn('原文核对', text)
        self.assertIn('每箱 4 片', text)
        self.assertNotIn('44 片', text)

    @patch('qa.urllib.request.urlopen', side_effect=TimeoutError)
    def test_unavailable(self, request):
        text = answer(self.index,'M800 每箱几片？','mock')
        self.assertIn('每箱 6 片',text)
        self.assertIn('返回原文',text)

    @patch('qa.urllib.request.urlopen')
    def test_reject_before_generation(self, request):
        for question in ['T600 单价多少？', 'X020 每箱几片？','', '退货运费怎么算？']:
            self.assertIn('资料不足', answer(self.index,question,'mock'))
        request.assert_not_called()


if __name__ == '__main__':
    unittest.main()

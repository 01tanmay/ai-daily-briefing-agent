import unittest
from unittest.mock import patch, MagicMock
import json
from briefing.core import Source, render_html
from briefing.ollama_provider import classify, ollama_brief

class OllamaTests(unittest.TestCase):
    def setUp(self):
        self.source = Source('e1','email','Payment successful','Paid','2026-11-28T08:00:00+05:30','https://example.com')
        self.item = dict(status='completed',priority='low',summary='Payment completed',suggested_action='',evidence='')

    @patch('briefing.ollama_provider.urlopen')
    def test_schema_and_response(self, mock):
        mock.return_value.__enter__.return_value.read.return_value = json.dumps(dict(done=True,response=json.dumps(self.item)))
        self.assertEqual(classify(self.source,'llama3.2:3b'),self.item)
        payload=json.loads(mock.call_args.args[0].data)
        self.assertEqual(payload['format']['type'],'object')

    @patch('briefing.ollama_provider.urlopen')
    def test_wrong_fields_rejected(self, mock):
        mock.return_value.__enter__.return_value.read.return_value = json.dumps(dict(done=True,response='{"classification":"technical"}'))
        with self.assertRaises(ValueError): classify(self.source,'llama3.2:3b')

    @patch('briefing.ollama_provider.classify')
    def test_completed_not_action(self, mock):
        mock.return_value=self.item
        result=ollama_brief([self.source],'2026-11-28')
        self.assertEqual(result['actions'],[])
        self.assertIn('Payment completed',render_html(result))

    @patch('briefing.ollama_provider.classify')
    def test_action_grounded(self,mock):
        source = Source('e1','email','Invoice approval required','Please approve invoice','2026-11-28T08:00:00+05:30','https://example.com')
        mock.return_value=dict(status='action_required',priority='medium',summary='Invoice',suggested_action='Check invoice',evidence='Please approve invoice')
        result=ollama_brief([source],'2026-11-28')
        self.assertEqual(result['actions'][0]['source_ids'],['e1'])

    def test_cloud_model_rejected(self):
        with self.assertRaises(ValueError): ollama_brief([], '2026-11-28',model='anything:cloud')

    @patch('briefing.ollama_provider.urlopen')
    def test_retry_recovers(self, mock):
        read = mock.return_value.__enter__.return_value.read
        read.side_effect = [json.dumps(dict(done=True,response='{}')),
                            json.dumps(dict(done=True,response=json.dumps(self.item)))]
        self.assertEqual(classify(self.source,'llama3.2:3b'),self.item)
        self.assertEqual(mock.call_count,2)

    @patch('briefing.ollama_provider.classify')
    def test_partial_fallback(self,mock):
        other = Source('e2','email','Invoice approval required','','2026-11-28T07:00:00+05:30','https://example.com')
        mock.side_effect = [self.item, ValueError('invalid')]
        result=ollama_brief([self.source,other],'2026-11-28')
        self.assertEqual(result['mode'],'ollama_partial')
        self.assertEqual(result['classified_count'],1)
        self.assertEqual(result['failed_count'],1)
        self.assertEqual(result['review'][0]['source_id'],'e2')
        self.assertEqual(result['actions'],[])

    @patch('briefing.ollama_provider.urlopen')
    def test_missing_action_is_conservative(self,mock):
        item=dict(status='uncertain',priority='medium',summary='Invoice',suggested_action='',evidence='')
        mock.return_value.__enter__.return_value.read.return_value=json.dumps(dict(done=True,response=json.dumps(item)))
        self.assertEqual(classify(self.source,'llama3.2:3b')['suggested_action'],
                         'Review original email to confirm next steps.')

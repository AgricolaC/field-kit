import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import mcp_server
import understory_cli


class UnderstoryInterfaceTests(unittest.TestCase):
    def test_evidence_cli_and_mcp_without_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.understory').mkdir()
            (root / 'source.md').write_text('# Source\nA precisely sourced phrase.\n')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = understory_cli.main(['retrieve', '--vault', directory, '--query', 'precisely sourced', '--method', 'exact', '--json'])
            self.assertEqual(code, 0)
            report = json.loads(output.getvalue())
            self.assertEqual(report['items'][0]['excerpt'], 'A precisely sourced phrase.')
            service = mcp_server.VaultMcpService(root)
            data = service.retrieve_evidence('precisely sourced', method='exact')
            self.assertEqual(data['items'], report['items'])
            self.assertEqual(list((root / '.understory').iterdir()), [])

    def test_feedback_missing_store_is_unknown_and_does_not_create_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.understory').mkdir()
            service = mcp_server.VaultMcpService(root)
            report = service.study_feedback()
            self.assertEqual(report['status'], 'unknown')
            self.assertEqual(list((root / '.understory').iterdir()), [])

    def test_decisions_cli_and_mcp_project_current_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.understory').mkdir()
            adr = root / 'docs' / 'adr'
            adr.mkdir(parents=True)
            source = adr / '0001-synthetic.md'
            source.write_text('Status: Accepted\n## Decision\nKeep synthetic evidence local.\n')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = understory_cli.main(['decisions', '--vault', directory, '--query', 'synthetic', '--json'])
            self.assertEqual(result, 0)
            report = json.loads(output.getvalue())
            self.assertEqual(report['decisions'][0]['status'], 'accepted')
            self.assertEqual(report['decisions'][0]['doc_path'], 'docs/adr/0001-synthetic.md')
            service = mcp_server.VaultMcpService(root)
            request = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                       'params': {'name': 'vault_query_decisions', 'arguments': {'query': 'synthetic'}}}
            response = mcp_server.handle_jsonrpc(service, request)
            data = json.loads(response['result']['content'][0]['text'])
            self.assertEqual(data['decisions'], report['decisions'])
            self.assertEqual(list((root / '.understory').iterdir()), [])


if __name__ == '__main__':
    unittest.main()

"""Runs alertFailure.yml's script against a local webhook and checks what it posts."""
import http.server
import json
import os
import pathlib
import subprocess
import threading

import yaml

WORKFLOW = pathlib.Path(__file__).parent.parent / '.github/workflows/alertFailure.yml'
SCRIPT = yaml.safe_load(WORKFLOW.read_text())['jobs']['alert']['steps'][0]['run']

posts, status = [], 200


class Webhook(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        posts.append(json.loads(self.rfile.read(int(self.headers['content-length']))))
        self.send_response(status)
        self.end_headers()

    def log_message(self, *args):
        pass


server = http.server.HTTPServer(('127.0.0.1', 0), Webhook)
threading.Thread(target=server.serve_forever, daemon=True).start()


def alert(results, version='', webhook=f'http://127.0.0.1:{server.server_port}/?key=k&token=t'):
    posts.clear()
    env = {
        'PATH': os.environ['PATH'],
        'ACTOR': 'github-actions[bot]',
        'NEEDS': json.dumps({job: {'outputs': {}, 'result': result} for job, result in results.items()}),
        'REPOSITORY': 'kaweah-tech/example',
        'RUN_URL': 'https://github.com/kaweah-tech/example/actions/runs/1/attempts/1',
        'VERSION': version,
        'WEBHOOK_URL': webhook,
        'WORKFLOW': 'Production "Deploy"',
    }
    return subprocess.run(['bash', '-e', '-c', SCRIPT], env=env, capture_output=True, text=True)


assert alert({'build': 'success', 'ios': 'failure', 'play': 'cancelled', 'beta': 'skipped'}, 'v1.2.3').returncode == 0
assert posts == [{'text': (
    '🔴 *kaweah-tech/example: Production "Deploy" v1.2.3 failed*\n'
    'Jobs: ios (failure), play (cancelled)\n'
    'Started by: github-actions[bot]\n'
    '<https://github.com/kaweah-tech/example/actions/runs/1/attempts/1|Open the run>'
)}], posts

alert({'deploy': 'cancelled'})
assert posts[0]['text'].startswith('🔴 *kaweah-tech/example: Production "Deploy" was cancelled or timed out*\n'), posts

missing = alert({'deploy': 'failure'}, webhook='')
assert missing.returncode == 1 and 'GOOGLE_CHAT_WEBHOOK_URL is not available' in missing.stdout and not posts

status = 400
assert alert({'deploy': 'failure'}).returncode != 0, 'a rejected post must fail the job'

print('alertFailure.yml: 4 cases passed')

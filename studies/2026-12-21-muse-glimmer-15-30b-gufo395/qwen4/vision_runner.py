"""One frozen synthetic image task, using the engine's native image reader."""
import base64
import json
import os
import subprocess
import sys
import threading
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'suite'))
from resource_probe import sampler
from transport import call, payload, verify_freeze


def main(task_id, round_id):
    verify_freeze()
    fixture = next(row for row in json.loads((ROOT / 'vision-fixtures/fixtures.json').read_text(encoding='utf-8'))['fixtures'] if row['id'] == task_id)
    folder = ROOT / 'results' / os.environ['EVAL_PROFILE'] / 'vision' / f'{task_id}-r{round_id}'
    folder.mkdir(parents=True, exist_ok=False)
    image = (ROOT / 'vision-fixtures' / fixture['image']).read_bytes()
    message = [{'type': 'text', 'text': fixture['prompt']},
               {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(image).decode()}}]
    body = payload('local', os.environ['EVAL_MODEL'], [{'role': 'user', 'content': message}], 2048, low=True)
    result = {'task': task_id, 'profile': os.environ['EVAL_PROFILE'], 'round': int(round_id), 'expected': fixture['expected'], 'image': fixture['image'], 'started_at_epoch': time.time()}
    stop = threading.Event()
    thread = threading.Thread(target=sampler, args=(stop, folder / 'resources.jsonl'), daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        result['admission'] = json.loads(subprocess.check_output(json.loads(os.environ['EVAL_GUARD_COMMAND']), text=True))
        data, timing = call(os.environ['EVAL_BASE_URL'], '', body, 600, folder / 'events.jsonl')
        result.update(response=data, latency=timing)
        result['content'] = data['choices'][0]['message'].get('content') or ''
        decoded = json.loads(result['content'])
        expected = dict(fixture['expected'])
        if task_id == 'V01':
            decoded['total'] = str(Decimal(str(decoded['total'])).quantize(Decimal('0.01')))
        result['grade'] = {'pass': decoded == expected, 'checks': [{'name': 'exact_json_fields', 'pass': decoded == expected}]}
    except Exception as error:
        result.update(error=str(error), grade={'pass': False})
    finally:
        stop.set()
        thread.join(timeout=3)
    result['elapsed_s'] = time.monotonic() - started
    (folder / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'task': task_id, 'round': round_id, 'grade': result['grade'], 'error': result.get('error')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])

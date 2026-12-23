"""Human-run DEV API recipe. Credential prompted privately; never printed or written."""
import argparse
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import getpass
import json
from pathlib import Path
import ssl
import sys
import urllib.error
import urllib.request
from uuid import uuid4
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'backend'), str(Path(__file__).resolve().parent)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    parser.add_argument('--receipt-id', help='Read only an existing receipt; no admission')
    parser.add_argument('--admit-synthetic-test', action='store_true', help='Admit one clearly identified synthetic test measure, then replay and conflict')
    args = parser.parse_args()
    if bool(args.receipt_id) == args.admit_synthetic_test:
        parser.error('Choose --receipt-id ID or --admit-synthetic-test')
    if not sys.stdin.isatty():
        parser.error('Interactive private terminal required')
    import manage
    from app.services.ingestion import token_id
    config = manage.load_config(args.config)
    ca = Path(config['b2b_transport']['sslrootcert'])
    if sha256(ca.read_bytes()).hexdigest().lower() != config['b2b_transport']['ca_sha256'].lower():
        raise ValueError('INGESTION_RECIPE_CA_MISMATCH')
    tls = ssl.create_default_context(cafile=str(ca))
    token = getpass.getpass('Technical credential (hidden): ')
    token_id(token)
    def request(method, path, body=None):
        data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode('utf-8') if body else None
        headers = {'Authorization':'Bearer '+token, 'Cache-Control':'no-store'}
        if body: headers['Content-Type']='application/json'
        req = urllib.request.Request('https://127.0.0.1:4443/api/v1/ingestion/'+path, data=data, headers=headers, method=method)
        try:
            response = urllib.request.urlopen(req, context=tls, timeout=30)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            payload = json.loads(response.read())
            print(json.dumps(dict(http_status=response.code, response=payload), ensure_ascii=False, indent=2))
            return response.code, payload
    if args.receipt_id:
        request('GET','batches/'+args.receipt_id)
        return
    run = 'ING012-HUMAN-SYNTHETIC-' + str(uuid4())
    body = dict(schema_version='ingestion-v1', batch_key=run,
        events=[dict(event_id=run,sensor_ref='temperature',observed_at=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(timespec='microseconds'),
            value=42.125,unit='°C',quality='suspect')])
    code, receipt = request('POST','batches',body)
    if code != 201: return
    request('POST','batches',body)
    request('GET','batches/'+receipt['batch_id'])
    body['events'][0]['value'] = 43.125
    request('POST','batches',body)  # expected 409, original measure unchanged
    token = None


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('ING012_RECIPE_FAILED; no credential or raw exception disclosed.', file=sys.stderr)
        raise SystemExit(2)

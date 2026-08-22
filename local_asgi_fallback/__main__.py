"""Tiny local fallback for restricted environments where real `uvicorn`/`fastapi`
cannot be installed. It is not a production ASGI server; it exposes the Finance
Comps Engine HTTP API using only the standard library.

This package is intentionally NOT named `uvicorn` so that it can never shadow
the real `uvicorn` package on sys.path. Prefer the real package
(`python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`)
whenever it is installed; use `python -m local_asgi_fallback` only when it is not.
"""
from __future__ import annotations
import argparse, json, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
from backend.app.services.table import financial_table
from backend.app.services.comparison import company_list, document_list, validation_list, build_comparison

class Handler(BaseHTTPRequestHandler):
    def _json(self, payload, status=200):
        data=json.dumps(payload).encode(); self.send_response(status)
        self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data)))
        self.send_header('Access-Control-Allow-Origin','*'); self.end_headers(); self.wfile.write(data)
    def do_OPTIONS(self): self._json({})
    def do_GET(self):
        parsed=urllib.parse.urlparse(self.path); path=parsed.path; qs=urllib.parse.parse_qs(parsed.query)
        with connect() as db:
            init_db(db); seed_metrics(db)
            if path=='/health': return self._json({'status':'ok'})
            if path=='/companies': return self._json(company_list(db))
            if path=='/documents': return self._json(document_list(db))
            if path.startswith('/companies/') and path.endswith('/financials'):
                return self._json(financial_table(db, int(path.split('/')[2])))
            if path.startswith('/companies/') and path.endswith('/validations'):
                return self._json(validation_list(db, int(path.split('/')[2])))
            if path=='/comparisons/build':
                ids=[int(x) for x in qs.get('company_ids',[''])[0].split(',') if x]
                return self._json(build_comparison(db, ids, qs.get('period_type',[None])[0], qs.get('fiscal_year',[None])[0], qs.get('quarter',[None])[0]))
        return self._json({'error':'Not found'},404)
    def do_POST(self):
        parsed=urllib.parse.urlparse(self.path); qs=urllib.parse.parse_qs(parsed.query)
        with connect() as db:
            init_db(db); seed_metrics(db)
            if parsed.path=='/documents/ingest-local':
                path=qs.get('path',[None])[0]
                if not path: return self._json({'error':'path is required'},400)
                return self._json(ingest_pdf(db,path))
        return self._json({'error':'Not found'},404)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('target', nargs='?'); parser.add_argument('--host', default='127.0.0.1'); parser.add_argument('--port', type=int, default=8000); parser.add_argument('--reload', action='store_true')
    args=parser.parse_args(); Path('database/uploads').mkdir(parents=True, exist_ok=True)
    HTTPServer((args.host,args.port),Handler).serve_forever()
if __name__=='__main__': main()

"""Localhost child process that independently protects a synthetic workspace."""
from __future__ import annotations
import argparse, json, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .capabilities import CapabilityVerifier
from .resource_service import ProtectedFilesystemService, ResourceServiceError

def main() -> None:
    parser=argparse.ArgumentParser(); parser.add_argument("--port",type=int,required=True); parser.add_argument("--bind-host",default="127.0.0.1",help="127.0.0.1 locally; an internal container address only in the Docker demo."); parser.add_argument("--workspace",required=True); parser.add_argument("--public-key",required=True); parser.add_argument("--token-file",required=True); parser.add_argument("--state-db",required=True); parser.add_argument("--policy-version",required=True)
    args=parser.parse_args(); token=Path(args.token_file).read_text(encoding="utf-8").strip()
    service=ProtectedFilesystemService(workspace_label="protected-workspace",workspace_root=Path(args.workspace),verifier=CapabilityVerifier(Path(args.public_key).read_bytes(),args.state_db,"your-warden-protected-filesystem"),policy_version=args.policy_version,allowed_subjects=frozenset({"phase4-agent"}))
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_): pass
        def _send(self,status,payload):
            raw=json.dumps(payload).encode(); self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(raw))); self.end_headers(); self.wfile.write(raw)
        def _auth(self): return secrets.compare_digest(self.headers.get("Authorization",""),f"Bearer {token}")
        def do_GET(self):
            if self.path!="/health": return self._send(404,{"error":"not_found"})
            if not self._auth(): return self._send(401,{"error":"unauthenticated"})
            self._send(200,{"status":"ready","service":"your-warden-resource"})
        def do_POST(self):
            if not self._auth(): return self._send(401,{"error":"unauthenticated"})
            try: body=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))).decode())
            except Exception: return self._send(400,{"error":"invalid_json"})
            if self.path=="/v1/read":
                if set(body)!={"capability","correlation_id"} or not isinstance(body.get("capability"),str) or not isinstance(body.get("correlation_id"),str): return self._send(400,{"error":"invalid_request"})
                try: result=service.read(body["capability"]); self._send(200,{"result":result,"correlation_id":body["correlation_id"]})
                except Exception as exc: self._send(403,{"error":"authorization_or_resource_denied","error_type":type(exc).__name__,"correlation_id":body["correlation_id"]})
            elif self.path=="/shutdown":
                self._send(200,{"status":"stopping"}); threading.Thread(target=server.shutdown,daemon=True).start()
            else: self._send(404,{"error":"not_found"})
    server=ThreadingHTTPServer((args.bind_host,args.port),Handler); server.serve_forever(); server.server_close()
if __name__=="__main__": main()

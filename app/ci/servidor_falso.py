"""Servidor mínimo para conferir o roteiro ci/prova-conjunta.sh. Não substitui a API."""

import hashlib
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SEEN: set[str] = set()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/v1/device/enroll":
            key = {"device_public_id": "dev_falso", "device_key": "sintetica", "camera_profile": "front-fixed-v1"}
            return self.answer(201, key)
        if self.path == "/v1/device/token":
            return self.answer(200, {"access_token": "sintetico", "token_type": "Bearer", "expires_in": 900})
        if self.path == "/v1/photos":
            boundary = re.search("boundary=(.+)", self.headers["Content-Type"])[1].encode()
            parts = [p.split(b"\r\n\r\n", 1)[1][:-2] for p in body.split(b"--" + boundary)[1:-1]]
            metadata, digest = json.loads(parts[0]), hashlib.sha256(parts[1]).hexdigest()
            if metadata["image"]["sha256"] != digest:
                return self.answer(422, {"code": "invalid_image"})
            duplicate = metadata["photo_id"] in SEEN
            SEEN.add(metadata["photo_id"])
            ack = {"photo_id": metadata["photo_id"], "processing_state": "received", "duplicate": duplicate}
            return self.answer(200 if duplicate else 202, ack)
        closing = self.path.endswith("/close")
        shift_id = self.path.split("/")[3] if closing else json.loads(body)["shift_id"]
        return self.answer(200 if closing else 201, {"shift_id": shift_id})

    def answer(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

"""Runs the api/*.py functions on this computer. Started by `npm run dev`."""
import importlib.util
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

API = Path(__file__).resolve().parent.parent / "api"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8001


def load(path):
    spec = importlib.util.spec_from_file_location(f"api_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.handler


ROUTES = {f"/api/{p.stem}": load(p) for p in API.glob("*.py")}


class Router(BaseHTTPRequestHandler):
    def do_POST(self):
        target = ROUTES.get(self.path.split("?")[0])
        if target is None:
            self.send_error(404)
            return
        self.run = lambda data: target.run(self, data)
        target.do_POST(self)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Python API ready on http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Router).serve_forever()

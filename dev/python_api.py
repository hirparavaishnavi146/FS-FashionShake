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
    def route(self, method):
        target = ROUTES.get(self.path.split("?")[0])
        if target is None:
            self.send_error(404)
            return
        self.__class__ = target
        getattr(self, method)()

    def do_GET(self):
        self.route("do_GET")

    def do_POST(self):
        self.route("do_POST")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # so emails print correctly on Windows
    print(f"Python API ready on http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Router).serve_forever()

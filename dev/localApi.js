// Vite plugin: lets `npm run dev` serve the api/ folder the way Vercel does.
import { spawn } from 'node:child_process';
import { POST as chat } from '../api/chat.js';

const PYTHON_PORT = 8001;

export function localApi() {
  const setup = (server) => {
    const command = process.platform === 'win32' ? 'python' : 'python3';
    const python = spawn(command, ['dev/python_api.py', String(PYTHON_PORT)], {
      cwd: server.config.root,
      stdio: 'inherit',
    });
    python.on('error', () =>
      server.config.logger.error('Python not found. Install Python 3 to use accounts, search and orders.')
    );
    const stop = () => python.kill();
    server.httpServer?.on('close', stop);
    process.on('exit', stop);

    server.middlewares.use('/api', async (req, res) => {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const init = {
        method: req.method,
        headers: {
          'Content-Type': req.headers['content-type'] ?? '',
          Cookie: req.headers.cookie ?? '',
        },
        body: req.method === 'POST' ? Buffer.concat(chunks) : undefined,
      };
      let reply;
      try {
        reply =
          req.url === '/chat' && req.method === 'POST'
            ? await chat(new Request('http://localhost/api/chat', init))
            : await fetch(`http://127.0.0.1:${PYTHON_PORT}/api${req.url}`, init);
      } catch {
        reply = Response.json({ error: 'Python API is not running' }, { status: 502 });
      }
      res.statusCode = reply.status;
      res.setHeader('Content-Type', reply.headers.get('Content-Type') ?? 'text/plain');
      const cookie = reply.headers.get('Set-Cookie');
      if (cookie) res.setHeader('Set-Cookie', cookie);
      res.end(await reply.text());
    });
  };
  return { name: 'local-api', configureServer: setup, configurePreviewServer: setup };
}

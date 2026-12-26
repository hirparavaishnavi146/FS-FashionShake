// Vite plugin: lets `npm run dev` serve the api/ folder the way Vercel does.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { POST as chat } from '../api/chat.js';

const PYTHON_PORT = 8001;

export function localApi() {
  const setup = (server) => {
    // Your own keys, if you made a .env file (see SETUP.md)
    const envFile = join(server.config.root, '.env');
    if (existsSync(envFile)) process.loadEnvFile(envFile);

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
        redirect: 'manual',
        headers: {
          'Content-Type': req.headers['content-type'] ?? '',
          Cookie: req.headers.cookie ?? '',
          'X-Forwarded-Host': req.headers.host ?? '',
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
      const cookies = reply.headers.getSetCookie();
      if (cookies.length) res.setHeader('Set-Cookie', cookies);
      const location = reply.headers.get('Location');
      if (location) res.setHeader('Location', location);
      res.end(await reply.text());
    });
  };
  return { name: 'local-api', configureServer: setup, configurePreviewServer: setup };
}

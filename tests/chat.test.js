import test from 'node:test';
import assert from 'node:assert/strict';
import { POST } from '../api/chat.js';

const ask = (body) => POST(new Request('http://x/api/chat', { method: 'POST', body: JSON.stringify(body) }));

test('answers a question', async () => {
  const response = await ask({ message: 'How do I PAY?' });
  assert.match((await response.json()).reply, /Cash on Delivery/);
});

test('rejects an empty message', async () => {
  assert.equal((await ask({ message: ' ' })).status, 400);
});

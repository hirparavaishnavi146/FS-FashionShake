// TypeScript client for the functions in api/

export interface Discount {
  valid: boolean;
  code: string;
  percentage: number;
}

export interface Bill {
  subtotal: number;
  discount: number;
  creditsUsed: number;
  total: number;
}

export interface CheckoutRequest {
  items: { id: number; quantity: number }[];
  code: string;
  credits: number;
}

async function post<T>(name: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/${name}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  });
  if (!response.ok) throw new Error(`/api/${name} failed (${response.status})`);
  return response.json() as Promise<T>;
}

export const searchProducts = (query: string, signal?: AbortSignal) =>
  post<{ ids: number[] }>('search', { query }, signal).then((r) => r.ids);

export const findSize = (height: number, weight: number) =>
  post<{ size: string }>('size', { height, weight });

export const checkDiscount = (code: string) => post<Discount>('discount', { code });

export const checkout = (request: CheckoutRequest) => post<Bill>('checkout', request);

export const askChatbot = (message: string) =>
  post<{ reply: string }>('chat', { message }).then((r) => r.reply);

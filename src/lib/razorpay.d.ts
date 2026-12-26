export function openPayment(options: {
  checkout: { key: string; order_id: string; amount: number };
  name: string;
  email: string;
  phone: string;
}): Promise<void>;

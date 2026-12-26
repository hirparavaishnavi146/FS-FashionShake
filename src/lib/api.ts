// TypeScript client for the functions in api/
import type {
  Account,
  Address,
  Buyback,
  CartLine,
  Features,
  FriendReviewData,
  Order,
  OwnerData,
  ReviewList,
} from './types';

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function send<T>(path: string, body?: unknown, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, {
      ...options,
      ...(body !== undefined && {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    });
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new ApiError('Cannot reach the server. Check your internet connection.', 0);
  }
  const reply = await response.json().catch(() => null);
  if (!response.ok || reply === null) {
    throw new ApiError(reply?.error ?? 'Something went wrong. Please try again.', response.status);
  }
  return reply as T;
}

export const errorText = (error: unknown) =>
  error instanceof Error ? error.message : 'Something went wrong. Please try again.';

// Accounts
export const signUp = (name: string, email: string, password: string) =>
  send('auth', { action: 'signup', name, email, password });
export const signIn = (email: string, password: string) =>
  send('auth', { action: 'login', email, password });
export const signOut = () => send('auth', { action: 'logout' });
export const loadAccount = () =>
  send<Account | { user: null; features: Features }>('account').then((reply) => ({
    account: reply.user ? (reply as Account) : null,
    features: reply.features,
  }));
export const forgotPassword = (email: string) => send('auth', { action: 'forgot', email });
export const resetPassword = (token: string, password: string) =>
  send('auth', { action: 'reset', token, password });
export const verifyEmail = (token: string) => send('auth', { action: 'verify', token });
export const sendVerification = () => send('auth', { action: 'send-verification' });
export const saveAccount = (cart: CartLine[], favorites: number[]) =>
  send('account', { cart, favorites }, { keepalive: true });

// Shopping
export const searchProducts = (query: string, signal?: AbortSignal) =>
  send<{ ids: number[] }>('search', { query }, { signal }).then((r) => r.ids);
export const findSize = (height: number, weight: number) =>
  send<{ size: string }>('size', { height, weight });
export const checkDiscount = (code: string) =>
  send<{ valid: boolean; code: string; percentage: number }>('discount', { code });
export const askChatbot = (message: string) =>
  send<{ reply: string }>('chat', { message }).then((r) => r.reply);

// Orders
export interface OrderRequest {
  key: string;
  items: CartLine[];
  code: string;
  useCredits: boolean;
  payment: 'cod' | 'online';
  address: Address;
}
export const placeOrder = (order: OrderRequest) =>
  send<{ order: Order; credits: number }>('orders', { action: 'place', ...order });
export const cancelOrder = (id: string) =>
  send<{ order: Order; credits: number }>('orders', { action: 'cancel', id });
export const startPayment = (id: string) =>
  send<{ order: Order; checkout?: { key: string; order_id: string; amount: number } }>('orders', {
    action: 'pay',
    id,
  });
export const confirmPayment = (id: string) => send<{ order: Order }>('orders', { action: 'confirm', id });
export const loadOrders = () => send<{ orders: Order[] }>('orders').then((r) => r.orders);

// Buy-back and friend votes
export const sellClothes = (quantity: number, description: string, photos: string[]) =>
  send<{ reference: string }>('buyback', { quantity, description, photos });
export const loadBuybacks = () => send<{ buybacks: Buyback[] }>('buyback').then((r) => r.buybacks);
export const inviteFriend = (token: string, email: string) =>
  send('friends', { action: 'invite', token, email });
export const createFriendReview = (productId: number) =>
  send<FriendReviewData>('friends', { action: 'create', productId });
export const loadFriendReview = (token: string) =>
  send<FriendReviewData>(`friends?token=${encodeURIComponent(token)}`);
export const voteForFriend = (token: string, name: string, vote: 'yes' | 'no', comment: string) =>
  send<FriendReviewData>('friends', { action: 'vote', token, name, vote, comment });

// Reviews
export const loadReviews = (productId: number) => send<ReviewList>(`reviews?productId=${productId}`);
export const sendReview = (productId: number, rating: number, comment: string) =>
  send<ReviewList>('reviews', { productId, rating, comment });

// Owner page
export const loadOwnerPage = () => send<OwnerData>('admin');
export const ownerAction = (action: string, id: string) => send<OwnerData>('admin', { action, id });
export const loadBuybackPhotos = (id: string) =>
  send<{ photos: string[] }>(`admin?photos=${encodeURIComponent(id)}`).then((r) => r.photos);

export interface Product {
  id: number;
  name: string;
  price: number;
  originalPrice?: number;
  image: string;
  category: string;
  rating: number;
  isNew?: boolean;
  discount?: string;
  isEco?: boolean;
  isTreasure?: boolean;
  treasureCode?: string;
  treasureDiscount?: string;
}

export interface CartLine {
  id: number;
  size: string;
  quantity: number;
}

export interface CartItem extends CartLine {
  name: string;
  price: number;
  image: string;
}

export interface Account {
  user: { name: string; email: string };
  credits: number;
  cart: CartLine[];
  favorites: number[];
}

export interface Address {
  name: string;
  phone: string;
  line: string;
  city: string;
  pincode: string;
}

export interface Order {
  id: string;
  items: { id: number; name: string; price: number; size: string; quantity: number }[];
  address: Address;
  code: string;
  subtotal: number;
  discount: number;
  creditsUsed: number;
  total: number;
  payment: string;
  status: string;
  created: number;
}

export interface FriendReviewData {
  token: string;
  productId: number;
  owner: string;
  votes: { name: string; vote: 'yes' | 'no'; comment: string }[];
}

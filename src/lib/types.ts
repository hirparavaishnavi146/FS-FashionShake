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

export interface Features {
  google: boolean;
  facebook: boolean;
  email: boolean;
  online: boolean;
}

export interface Account {
  user: { name: string; email: string; verified: boolean; isOwner: boolean };
  features: Features;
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
  paymentStatus: string;
  status: string;
  created: number;
}

export interface FriendReviewData {
  token: string;
  productId: number;
  owner: string;
  votes: { name: string; vote: 'yes' | 'no'; comment: string }[];
}

export interface Buyback {
  reference: string;
  quantity: number;
  credits: number;
  status: string;
  created: number;
}

export interface ReviewList {
  count: number;
  average: number | null;
  canReview: boolean;
  reviews: { id: string; name: string; rating: number; comment: string; created: number; mine: boolean }[];
}

export interface OwnerData {
  stats: { sales: number; orders: number; open: number; customers: number };
  orders: (Order & { email: string })[];
  buybacks: (Buyback & { name: string; email: string; description: string; has_photos: boolean })[];
  reviews: { id: string; name: string; product: string; rating: number; comment: string }[];
  setup: Features & { label: boolean };
}

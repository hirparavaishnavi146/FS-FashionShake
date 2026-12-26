import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { ImageWithFallback } from './figma/ImageWithFallback';
import { CheckCircle, ShoppingCart, Trash2, Plus, Minus, Tag, Recycle } from 'lucide-react';
import { Input } from './ui/input';
import { useState } from 'react';
import { toast } from 'sonner';
import { checkDiscount, errorText, placeOrder } from '../../lib/api';
import type { Address, CartItem, Order } from '../../lib/types';
import { Switch } from './ui/switch';
import { Label } from './ui/label';

interface CartDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  items: CartItem[];
  onUpdateQuantity: (id: number, size: string, quantity: number) => void;
  onRemoveItem: (id: number, size: string) => void;
  onOrderPlaced: (order: Order, credits: number) => void;
  buybackCredits?: number;
  canPayOnline: boolean;
}

const addressFields: {
  key: keyof Address;
  label: string;
  pattern?: string;
  title?: string;
  inputMode?: 'numeric';
  autoComplete: string;
}[] = [
  { key: 'name', label: 'Full Name', autoComplete: 'name' },
  {
    key: 'phone',
    label: 'Mobile Number',
    pattern: '[6-9][0-9]{9}',
    title: '10-digit mobile number',
    inputMode: 'numeric',
    autoComplete: 'tel-national',
  },
  { key: 'line', label: 'Address', autoComplete: 'street-address' },
  { key: 'city', label: 'City', autoComplete: 'address-level2' },
  {
    key: 'pincode',
    label: 'PIN Code',
    pattern: '[1-9][0-9]{5}',
    title: '6-digit PIN code',
    inputMode: 'numeric',
    autoComplete: 'postal-code',
  },
];

export function CartDrawer({
  isOpen,
  onClose,
  items,
  onUpdateQuantity,
  onRemoveItem,
  onOrderPlaced,
  buybackCredits = 0,
  canPayOnline,
}: CartDrawerProps) {
  const [discountCode, setDiscountCode] = useState('');
  const [appliedDiscount, setAppliedDiscount] = useState<{
    code: string;
    percentage: number;
  } | null>(null);
  const [useBuybackCredits, setUseBuybackCredits] = useState(false);
  const [isCheckingOut, setIsCheckingOut] = useState(false);
  const [step, setStep] = useState<'cart' | 'address' | 'done'>('cart');
  const [order, setOrder] = useState<Order | null>(null);
  const [payment, setPayment] = useState<'cod' | 'online'>('cod');
  const [orderKey, setOrderKey] = useState('');
  const [address, setAddress] = useState<Address>({
    name: '',
    phone: '',
    line: '',
    city: '',
    pincode: '',
  });

  // Discount codes are checked in Python (api/discount.py)
  const handleApplyDiscount = async () => {
    try {
      const result = await checkDiscount(discountCode);
      if (result.valid) {
        setAppliedDiscount({ code: result.code, percentage: result.percentage });
      } else {
        toast.error('This discount code is not valid');
      }
    } catch (e) {
      toast.error(errorText(e));
    }
  };

  const subtotal = items.reduce((sum, item) => sum + item.price * item.quantity, 0);
  const discount = appliedDiscount
    ? (subtotal * appliedDiscount.percentage) / 100
    : 0;
  
  // Calculate buyback credits discount
  const buybackDiscount = useBuybackCredits ? Math.min(buybackCredits, subtotal - discount) : 0;
  const total = subtotal - discount - buybackDiscount;

  const handleClose = () => {
    setStep('cart');
    onClose();
  };

  const handleStartCheckout = () => {
    // One key per checkout, so a repeated click can never place two orders
    setOrderKey(crypto.randomUUID());
    setStep('address');
  };

  // Python (api/orders.py) works out the bill from the real prices and saves the order
  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isCheckingOut) return;
    setIsCheckingOut(true);
    try {
      const { order, credits } = await placeOrder({
        key: orderKey,
        items: items.map(({ id, size, quantity }) => ({ id, size, quantity })),
        code: appliedDiscount?.code ?? '',
        useCredits: useBuybackCredits,
        address,
        payment: canPayOnline ? payment : 'cod',
      });
      if (order.status === 'Payment Pending') {
        setStep('cart'); // the shop closes this window and opens Razorpay
      } else {
        setOrder(order);
        setStep('done');
      }
      setAppliedDiscount(null);
      setDiscountCode('');
      setUseBuybackCredits(false);
      onOrderPlaced(order, credits);
    } catch (e) {
      toast.error(errorText(e));
    } finally {
      setIsCheckingOut(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-hidden flex flex-col" aria-describedby="cart-description">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <ShoppingCart className="w-5 h-5" />
            Shopping Cart ({items.length} items)
          </DialogTitle>
          <p id="cart-description" className="sr-only">
            View and manage items in your shopping cart
          </p>
        </DialogHeader>

        <div className="flex-1 overflow-y-auto">
          {step === 'done' && order ? (
            <div className="text-center py-8">
              <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <CheckCircle className="w-12 h-12 text-green-600" />
              </div>
              <h3 className="text-2xl mb-2">Order Placed!</h3>
              <p className="text-xl tracking-wider text-purple-600 mb-2">{order.id}</p>
              <p className="text-gray-600 mb-6">
                {order.total > 0 && `Pay ₹${order.total.toFixed(2)} in cash when it arrives. `}
                You can see it in My Orders.
              </p>
              <Button onClick={handleClose}>Continue Shopping</Button>
            </div>
          ) : step === 'address' && items.length > 0 ? (
            <form id="address-form" onSubmit={handlePlaceOrder} className="space-y-4 p-1">
              <h3>Delivery Address</h3>
              {addressFields.map(({ key, label, ...field }) => (
                <div key={key} className="space-y-2">
                  <Label htmlFor={`address-${key}`}>{label}</Label>
                  <Input
                    id={`address-${key}`}
                    value={address[key]}
                    onChange={(e) => setAddress((prev) => ({ ...prev, [key]: e.target.value }))}
                    required
                    maxLength={200}
                    {...field}
                  />
                </div>
              ))}
              <fieldset className="space-y-2">
                <legend className="mb-2">Payment</legend>
                <label className="flex items-center gap-2 text-sm">
                  <input type="radio" name="payment" checked={payment === 'cod'} onChange={() => setPayment('cod')} />
                  Cash on Delivery
                </label>
                <label className={`flex items-center gap-2 text-sm ${canPayOnline ? '' : 'text-gray-400'}`}>
                  <input
                    type="radio"
                    name="payment"
                    disabled={!canPayOnline}
                    checked={payment === 'online'}
                    onChange={() => setPayment('online')}
                  />
                  Pay Online (UPI, card, net banking){!canPayOnline && ' - not available yet'}
                </label>
              </fieldset>
              <div className="bg-gradient-to-br from-purple-50 to-pink-50 rounded-lg p-4 flex justify-between">
                <span>Total</span>
                <span className="text-purple-600">₹{total.toFixed(2)}</span>
              </div>
            </form>
          ) : items.length === 0 ? (
            <div className="text-center py-12">
              <ShoppingCart className="w-16 h-16 mx-auto mb-4 text-gray-300" />
              <p className="text-gray-500 mb-4">Your cart is empty</p>
              <Button onClick={onClose}>Continue Shopping</Button>
            </div>
          ) : (
            <div className="space-y-4">
              {items.map((item) => (
                <div
                  key={`${item.id}-${item.size}`}
                  className="flex gap-4 bg-gray-50 rounded-lg p-4"
                >
                  <div className="w-24 h-24 bg-gray-200 rounded-lg overflow-hidden shrink-0">
                    <ImageWithFallback
                      src={item.image}
                      alt={item.name}
                      className="w-full h-full object-cover"
                    />
                  </div>
                  <div className="flex-1">
                    <h3 className="text-sm mb-1">{item.name}</h3>
                    {item.size && (
                      <p className="text-xs text-gray-500 mb-2">Size: {item.size}</p>
                    )}
                    <p className="text-lg text-purple-600 mb-2">₹{item.price}</p>
                    <div className="flex items-center gap-2">
                      <Button
                        size="icon"
                        variant="outline"
                        className="h-8 w-8"
                        onClick={() =>
                          onUpdateQuantity(item.id, item.size, Math.max(1, item.quantity - 1))
                        }
                      >
                        <Minus className="w-4 h-4" />
                      </Button>
                      <span className="w-8 text-center">{item.quantity}</span>
                      <Button
                        size="icon"
                        variant="outline"
                        className="h-8 w-8"
                        onClick={() => onUpdateQuantity(item.id, item.size, Math.min(99, item.quantity + 1))}
                      >
                        <Plus className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                  <div className="flex flex-col items-end justify-between">
                    <Button
                      size="icon"
                      variant="ghost"
                      onClick={() => onRemoveItem(item.id, item.size)}
                    >
                      <Trash2 className="w-4 h-4 text-red-500" />
                    </Button>
                    <p className="text-lg">
                      ₹{(item.price * item.quantity).toFixed(2)}
                    </p>
                  </div>
                </div>
              ))}

              {/* Buyback Credits Section */}
              {buybackCredits > 0 && (
                <div className="border-t pt-4">
                  <div className="bg-gradient-to-br from-green-50 to-emerald-50 rounded-lg p-4 border border-green-200">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-2">
                        <Recycle className="w-5 h-5 text-green-700" />
                        <div>
                          <p className="text-sm">Buyback Credits Available</p>
                          <p className="text-xs text-gray-600">From selling old clothes</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-xl text-green-700">₹{buybackCredits.toFixed(2)}</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between bg-white rounded-lg p-3">
                      <Label htmlFor="use-credits" className="text-sm cursor-pointer">
                        Use buyback credits on this order
                      </Label>
                      <Switch
                        id="use-credits"
                        checked={useBuybackCredits}
                        onCheckedChange={setUseBuybackCredits}
                      />
                    </div>
                    {useBuybackCredits && (
                      <p className="text-xs text-green-700 mt-2">
                        ✓ Applying ₹{buybackDiscount.toFixed(2)} from your buyback credits
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* Discount Code */}
              <div className="border-t pt-4">
                <div className="flex gap-2 mb-4">
                  <Input
                    placeholder="Enter discount code"
                    value={discountCode}
                    onChange={(e) => setDiscountCode(e.target.value)}
                    className="flex-1"
                  />
                  <Button
                    onClick={handleApplyDiscount}
                    variant="outline"
                    className="shrink-0"
                  >
                    <Tag className="w-4 h-4 mr-2" />
                    Apply
                  </Button>
                </div>

                {appliedDiscount && (
                  <div className="bg-green-50 border border-green-200 rounded-lg p-3 mb-4">
                    <p className="text-sm text-green-700">
                      ✓ Code "{appliedDiscount.code}" applied! {appliedDiscount.percentage}
                      % discount
                    </p>
                  </div>
                )}
              </div>

              {/* Total */}
              <div className="border-t pt-4 space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">Subtotal</span>
                  <span>₹{subtotal.toFixed(2)}</span>
                </div>
                {appliedDiscount && (
                  <div className="flex justify-between text-sm text-green-600">
                    <span>Discount ({appliedDiscount.percentage}%)</span>
                    <span>-₹{discount.toFixed(2)}</span>
                  </div>
                )}
                {useBuybackCredits && buybackDiscount > 0 && (
                  <div className="flex justify-between text-sm text-green-600">
                    <span className="flex items-center gap-1">
                      <Recycle className="w-3 h-3" />
                      Buyback Credits
                    </span>
                    <span>-₹{buybackDiscount.toFixed(2)}</span>
                  </div>
                )}
                <div className="flex justify-between text-lg pt-2 border-t">
                  <span>Total</span>
                  <span className="text-purple-600">₹{total.toFixed(2)}</span>
                </div>
                {useBuybackCredits && buybackDiscount > 0 && (
                  <p className="text-xs text-gray-500">
                    Remaining credits after purchase: ₹{(buybackCredits - buybackDiscount).toFixed(2)}
                  </p>
                )}
              </div>
            </div>
          )}
        </div>

        {items.length > 0 && step === 'cart' && (
          <div className="border-t pt-4 flex gap-3">
            <Button onClick={handleClose} variant="outline" className="flex-1">
              Continue Shopping
            </Button>
            <Button
              onClick={handleStartCheckout}
              className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            >
              Proceed to Checkout
            </Button>
          </div>
        )}
        {items.length > 0 && step === 'address' && (
          <div className="border-t pt-4 flex gap-3">
            <Button onClick={() => setStep('cart')} variant="outline" className="flex-1">
              Back to Cart
            </Button>
            <Button
              type="submit"
              form="address-form"
              disabled={isCheckingOut}
              className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            >
              {payment === 'online' && canPayOnline && total > 0 ? 'Continue to Payment' : 'Place Order'}
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
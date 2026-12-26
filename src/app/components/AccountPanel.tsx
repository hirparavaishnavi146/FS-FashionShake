import { useEffect, useState } from 'react';
import { LogOut, Package, Recycle, User } from 'lucide-react';
import { toast } from 'sonner';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { cancelOrder, errorText, loadOrders } from '../../lib/api';
import type { Account, Order } from '../../lib/types';

interface AccountPanelProps {
  isOpen: boolean;
  onClose: () => void;
  user: Account['user'];
  credits: number;
  onCreditsChanged: (credits: number) => void;
  onLogout: () => void;
}

export function AccountPanel({
  isOpen,
  onClose,
  user,
  credits,
  onCreditsChanged,
  onLogout,
}: AccountPanelProps) {
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [error, setError] = useState('');
  const [cancelling, setCancelling] = useState('');

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    loadOrders()
      .then(setOrders)
      .catch((e) => setError(errorText(e)));
  }, [isOpen]);

  const handleCancel = async (id: string) => {
    setCancelling(id);
    try {
      const { order, credits: left } = await cancelOrder(id);
      setOrders((prev) => prev && prev.map((o) => (o.id === id ? order : o)));
      onCreditsChanged(left);
      toast.success(`Order ${id} cancelled`);
    } catch (e) {
      toast.error(errorText(e));
    } finally {
      setCancelling('');
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto grid-cols-[minmax(0,1fr)]" aria-describedby="account-description">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <User className="w-5 h-5" />
            My Account
          </DialogTitle>
          <p id="account-description" className="sr-only">
            Your details, credits and orders
          </p>
        </DialogHeader>

        <div className="bg-gradient-to-br from-purple-50 to-pink-50 rounded-lg p-4 flex items-center justify-between gap-3 min-w-0">
          <div className="min-w-0">
            <p className="text-lg truncate">{user.name}</p>
            <p className="text-sm text-gray-600 truncate">{user.email}</p>
            <p className="text-sm text-green-700 mt-1 flex items-center gap-1">
              <Recycle className="w-4 h-4" />
              ₹{credits.toFixed(2)} buyback credits
            </p>
          </div>
          <Button onClick={onLogout} variant="outline" className="shrink-0">
            <LogOut className="w-4 h-4 mr-2" />
            Log Out
          </Button>
        </div>

        <h3 className="flex items-center gap-2">
          <Package className="w-5 h-5" />
          My Orders
        </h3>
        {error && <p className="text-sm text-red-600">{error}</p>}
        {!error && !orders && <p className="text-sm text-gray-500">Loading orders...</p>}
        {orders?.length === 0 && (
          <p className="text-sm text-gray-500 text-center py-6">You have no orders yet</p>
        )}
        <div className="space-y-3">
          {orders?.map((order) => (
            <div key={order.id} className="bg-gray-50 rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <div>
                  <p className="text-sm">{order.id}</p>
                  <p className="text-xs text-gray-500">
                    {new Date(order.created * 1000).toLocaleString('en-IN', {
                      dateStyle: 'medium',
                      timeStyle: 'short',
                    })}
                  </p>
                </div>
                <Badge className={order.status === 'Cancelled' ? 'bg-red-600' : 'bg-green-600'}>
                  {order.status}
                </Badge>
              </div>
              {order.items.map((item) => (
                <p key={`${item.id}-${item.size}`} className="text-sm text-gray-600">
                  {item.name} · Size {item.size} × {item.quantity}
                </p>
              ))}
              <div className="flex items-center justify-between mt-2">
                <p className="text-sm">
                  <span className="text-purple-600">₹{order.total.toFixed(2)}</span>{' '}
                  <span className="text-gray-500">· {order.payment}</span>
                </p>
                {order.status === 'Placed' && (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={cancelling === order.id}
                    onClick={() => handleCancel(order.id)}
                  >
                    Cancel Order
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
}

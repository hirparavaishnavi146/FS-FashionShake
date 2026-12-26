import { useEffect, useState } from 'react';
import { ArrowLeft, Check, Star, X } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { FashionShakeLogo } from './FashionShakeLogo';
import { errorText, loadBuybackPhotos, loadOwnerPage, ownerAction } from '../../lib/api';
import type { OwnerData } from '../../lib/types';

const nextStep: Record<string, string> = { Placed: 'Packed', Packed: 'Shipped', Shipped: 'Delivered' };

const setupNames: Record<keyof OwnerData['setup'], string> = {
  email: 'Email sending',
  online: 'Online payment',
  google: 'Google login',
  facebook: 'Facebook login',
  label: 'Shop address for Buy-Back labels',
};

const paymentNames: Record<string, string> = {
  created: 'not paid',
  paid: 'paid',
  refunding: 'refund started',
  refunded: 'refunded',
  refund_failed: 'REFUND FAILED',
};

const when = (seconds: number) =>
  new Date(seconds * 1000).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });

const statusColor = (status: string) =>
  ['Cancelled', 'Rejected'].includes(status)
    ? 'bg-red-600'
    : ['Pending', 'Payment Pending'].includes(status)
      ? 'bg-orange-600'
      : 'bg-green-600';

export function OwnerPage({ onBack }: { onBack: () => void }) {
  const [data, setData] = useState<OwnerData | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [photos, setPhotos] = useState<Record<string, string[]>>({});

  useEffect(() => {
    loadOwnerPage()
      .then(setData)
      .catch((e) => setError(errorText(e)));
  }, []);

  const act = async (action: string, id: string, question?: string) => {
    if (question && !window.confirm(question)) return;
    setBusy(id);
    try {
      setData(await ownerAction(action, id));
      toast.success('Saved');
    } catch (e) {
      toast.error(errorText(e));
    } finally {
      setBusy('');
    }
  };

  const showPhotos = async (id: string) => {
    try {
      const found = await loadBuybackPhotos(id);
      setPhotos((prev) => ({ ...prev, [id]: found }));
    } catch (e) {
      toast.error(errorText(e));
    }
  };

  const tiles = data && [
    ['Total Sales', `₹${data.stats.sales.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`],
    ['Orders', data.stats.orders],
    ['To Deliver', data.stats.open],
    ['Customers', data.stats.customers],
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <FashionShakeLogo className="w-8 h-8" />
            <h1 className="text-xl bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent">
              Owner Page
            </h1>
          </div>
          <Button variant="outline" onClick={onBack}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            Shop
          </Button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-6">
        {error && <p role="alert" className="text-red-600">{error}</p>}
        {!data && !error && <p className="text-gray-500">Loading...</p>}
        {data && tiles && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {tiles.map(([label, value]) => (
                <div key={label} className="bg-white rounded-lg p-4 shadow-sm">
                  <p className="text-sm text-gray-500">{label}</p>
                  <p className="text-2xl text-purple-600">{value}</p>
                </div>
              ))}
            </div>

            <Tabs defaultValue="orders">
              <TabsList>
                <TabsTrigger value="orders">Orders</TabsTrigger>
                <TabsTrigger value="buybacks">Buy-Back</TabsTrigger>
                <TabsTrigger value="reviews">Reviews</TabsTrigger>
                <TabsTrigger value="setup">Setup</TabsTrigger>
              </TabsList>

              <TabsContent value="orders" className="space-y-3">
                {data.orders.length === 0 && <p className="text-gray-500 py-6 text-center">No orders yet</p>}
                {data.orders.map((order) => (
                  <div key={order.id} className="bg-white rounded-lg p-4 shadow-sm">
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div>
                        <p>{order.id}</p>
                        <p className="text-xs text-gray-500">{when(order.created)}</p>
                      </div>
                      <Badge className={statusColor(order.status)}>{order.status}</Badge>
                    </div>
                    <div className="grid md:grid-cols-2 gap-3 text-sm">
                      <div>
                        {order.items.map((item) => (
                          <p key={`${item.id}-${item.size}`}>
                            {item.name} · Size {item.size} × {item.quantity}
                          </p>
                        ))}
                        <p className="text-purple-600 mt-1">
                          ₹{order.total.toFixed(2)}{' '}
                          <span className={order.paymentStatus === 'refund_failed' ? 'text-red-600' : 'text-gray-500'}>
                            · {order.payment}
                            {order.paymentStatus && ` (${paymentNames[order.paymentStatus]})`}
                          </span>
                        </p>
                      </div>
                      <div className="text-gray-600 break-words">
                        <p>{order.address.name} · {order.address.phone}</p>
                        <p>{order.address.line}, {order.address.city} {order.address.pincode}</p>
                        <p>{order.email}</p>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2 mt-3">
                      {nextStep[order.status] && (
                        <Button size="sm" disabled={busy === order.id} onClick={() => act('advance', order.id)}>
                          Mark as {nextStep[order.status]}
                        </Button>
                      )}
                      {['Placed', 'Packed', 'Payment Pending'].includes(order.status) && (
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={busy === order.id}
                          onClick={() => act('cancel', order.id, `Cancel order ${order.id}? Online payments are refunded.`)}
                        >
                          Cancel Order
                        </Button>
                      )}
                      {order.paymentStatus === 'refund_failed' && (
                        <Button size="sm" disabled={busy === order.id} onClick={() => act('retry-refund', order.id)}>
                          Retry Refund
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </TabsContent>

              <TabsContent value="buybacks" className="space-y-3">
                {data.buybacks.length === 0 && <p className="text-gray-500 py-6 text-center">No requests yet</p>}
                {data.buybacks.map((sale) => (
                  <div key={sale.reference} className="bg-white rounded-lg p-4 shadow-sm text-sm">
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div>
                        <p className="text-base">{sale.reference}</p>
                        <p className="text-xs text-gray-500">{when(sale.created)}</p>
                      </div>
                      <Badge className={statusColor(sale.status)}>{sale.status}</Badge>
                    </div>
                    <p>{sale.quantity} items · ₹{sale.credits} credits</p>
                    <p className="text-gray-600 break-words">{sale.name} · {sale.email}</p>
                    {sale.description && <p className="text-gray-600 break-words">{sale.description}</p>}
                    {photos[sale.reference] && (
                      <div className="flex flex-wrap gap-2 mt-2">
                        {photos[sale.reference].map((photo, i) => (
                          <img key={i} src={photo} alt={`Item photo ${i + 1}`} className="h-40 rounded" />
                        ))}
                      </div>
                    )}
                    <div className="flex flex-wrap gap-2 mt-3">
                      {sale.has_photos && !photos[sale.reference] && (
                        <Button size="sm" variant="outline" onClick={() => showPhotos(sale.reference)}>
                          Show Photos
                        </Button>
                      )}
                      {sale.status === 'Pending' && (
                        <>
                          <Button size="sm" disabled={busy === sale.reference} onClick={() => act('approve', sale.reference)}>
                            Approve & Add Credits
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={busy === sale.reference}
                            onClick={() => act('reject', sale.reference, `Reject ${sale.reference}?`)}
                          >
                            Reject
                          </Button>
                        </>
                      )}
                    </div>
                  </div>
                ))}
              </TabsContent>

              <TabsContent value="reviews" className="space-y-3">
                {data.reviews.length === 0 && <p className="text-gray-500 py-6 text-center">No reviews yet</p>}
                {data.reviews.map((review) => (
                  <div key={review.id} className="bg-white rounded-lg p-4 shadow-sm text-sm flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-base">{review.product}</p>
                      <p className="flex items-center gap-1 text-gray-600">
                        <Star className="w-4 h-4 fill-yellow-400 text-yellow-400" />
                        {review.rating} · {review.name}
                      </p>
                      <p className="break-words">{review.comment}</p>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={busy === review.id}
                      onClick={() => act('delete-review', review.id, 'Delete this review?')}
                    >
                      Delete
                    </Button>
                  </div>
                ))}
              </TabsContent>

              <TabsContent value="setup" className="bg-white rounded-lg p-4 shadow-sm space-y-2">
                {(Object.keys(setupNames) as (keyof OwnerData['setup'])[]).map((key) => (
                  <p key={key} className="flex items-center gap-2 text-sm">
                    {data.setup[key] ? <Check className="w-4 h-4 text-green-600" /> : <X className="w-4 h-4 text-red-600" />}
                    {setupNames[key]}: {data.setup[key] ? 'ready' : 'keys not added yet'}
                  </p>
                ))}
                <p className="text-xs text-gray-500">See SETUP.md in the project for the steps.</p>
              </TabsContent>
            </Tabs>
          </>
        )}
      </main>
    </div>
  );
}

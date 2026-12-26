import { useEffect, useState } from 'react';
import { Star } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from './ui/button';
import { Textarea } from './ui/textarea';
import { errorText, loadReviews, sendReview } from '../../lib/api';
import type { ReviewList } from '../../lib/types';

interface ProductReviewsProps {
  productId: number;
  onLoaded: (list: ReviewList) => void;
}

export function ProductReviews({ productId, onLoaded }: ProductReviewsProps) {
  const [list, setList] = useState<ReviewList | null>(null);
  const [error, setError] = useState('');
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [isWriting, setIsWriting] = useState(false);

  const show = (latest: ReviewList) => {
    setList(latest);
    onLoaded(latest);
    const mine = latest.reviews.find((r) => r.mine);
    setRating(mine?.rating ?? 0);
    setComment(mine?.comment ?? '');
  };

  useEffect(() => {
    let active = true;
    loadReviews(productId)
      .then((latest) => active && show(latest))
      .catch((e) => active && setError(errorText(e)));
    return () => {
      active = false;
    };
  }, [productId]);

  const handleSend = async () => {
    if (!rating) {
      toast.error('Choose 1 to 5 stars');
      return;
    }
    setIsSending(true);
    try {
      show(await sendReview(productId, rating, comment));
      setIsWriting(false);
      toast.success('Thank you for your review!');
    } catch (e) {
      toast.error(errorText(e));
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="border-t pt-3">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm">Customer Reviews</h3>
        {list?.canReview && (
          <Button size="sm" variant="outline" onClick={() => setIsWriting(!isWriting)}>
            {isWriting ? 'Close' : 'Write a Review'}
          </Button>
        )}
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {isWriting && list && (
        <div className="bg-purple-50 rounded-lg p-2 space-y-2">
          <div className="flex items-center justify-between">
          <div className="flex gap-1" role="radiogroup" aria-label="Your rating">
            {[1, 2, 3, 4, 5].map((star) => (
              <button
                key={star}
                type="button"
                role="radio"
                aria-checked={rating === star}
                aria-label={`${star} star${star > 1 ? 's' : ''}`}
                onClick={() => setRating(star)}
              >
                <Star
                  className={`w-6 h-6 ${star <= rating ? 'fill-yellow-400 text-yellow-400' : 'text-gray-300'}`}
                />
              </button>
            ))}
          </div>
          <Button size="sm" onClick={handleSend} disabled={isSending} className="bg-purple-600 hover:bg-purple-700">
            {list.reviews.some((r) => r.mine) ? 'Update Review' : 'Post Review'}
          </Button>
          </div>
          <Textarea
            aria-label="Your review"
            placeholder="How is the quality and fit?"
            maxLength={1000}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            rows={2}
            className="bg-white min-h-0 max-h-16"
          />
        </div>
      )}
      {list && !list.canReview && (
        <p className="text-xs text-gray-500 mb-1">You can write a review after you order this product.</p>
      )}
      {list?.count === 0 && !isWriting && <p className="text-sm text-gray-500">No reviews yet</p>}
      <div className={`space-y-2 max-h-24 overflow-y-auto ${isWriting ? 'hidden' : ''}`}>
        {list?.reviews.map((review) => (
          <div key={review.id} className="bg-gray-50 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 bg-purple-100 rounded-full flex items-center justify-center">
                  <span className="text-xs text-purple-600">{review.name.charAt(0)}</span>
                </div>
                <div>
                  <p className="text-sm">{review.name}</p>
                  <div className="flex items-center gap-1" aria-label={`${review.rating} out of 5 stars`}>
                    {[...Array(review.rating)].map((_, i) => (
                      <Star key={i} className="w-3 h-3 fill-yellow-400 text-yellow-400" />
                    ))}
                  </div>
                </div>
              </div>
              <span className="text-xs text-gray-500">
                {new Date(review.created * 1000).toLocaleDateString('en-IN', { dateStyle: 'medium' })}
              </span>
            </div>
            <p className="text-sm text-gray-600 break-words">{review.comment}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

import { useEffect, useState } from 'react';
import { ThumbsDown, ThumbsUp } from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { FashionShakeLogo } from './FashionShakeLogo';
import { ImageWithFallback } from './figma/ImageWithFallback';
import { errorText, loadFriendReview, voteForFriend } from '../../lib/api';
import { products } from '../../lib/products';
import type { FriendReviewData } from '../../lib/types';

// Opened from a shared link (/?vote=...). Friends do not need an account.
export function FriendVotePage({ token }: { token: string }) {
  const [review, setReview] = useState<FriendReviewData | null>(null);
  const [error, setError] = useState('');
  const [name, setName] = useState('');
  const [comment, setComment] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [hasVoted, setHasVoted] = useState(() => localStorage.getItem(`voted-${token}`) !== null);

  useEffect(() => {
    loadFriendReview(token)
      .then(setReview)
      .catch((e) => setError(errorText(e)));
  }, [token]);

  const handleVote = async (vote: 'yes' | 'no') => {
    if (!name.trim()) {
      setError('Enter your name');
      return;
    }
    setError('');
    setIsSending(true);
    try {
      setReview(await voteForFriend(token, name, vote, comment));
      localStorage.setItem(`voted-${token}`, vote);
      setHasVoted(true);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setIsSending(false);
    }
  };

  const product = products.find((p) => p.id === review?.productId);
  const yesVotes = review?.votes.filter((v) => v.vote === 'yes').length ?? 0;
  const noVotes = (review?.votes.length ?? 0) - yesVotes;

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-pink-800 to-orange-600 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-6">
          <FashionShakeLogo className="w-16 h-16 mx-auto mb-3" />
          <h1 className="text-white text-3xl tracking-wide">FASHION SHAKE</h1>
        </div>
        <div className="bg-white rounded-2xl p-6 shadow-2xl space-y-4">
          {!review && !error && <p className="text-center text-gray-600">Loading...</p>}
          {review && product && (
            <>
              <h2 className="text-center">Should {review.owner} buy this?</h2>
              <div className="aspect-square bg-gray-100 rounded-lg overflow-hidden">
                <ImageWithFallback
                  src={product.image}
                  alt={product.name}
                  className="w-full h-full object-cover"
                />
              </div>
              <div className="text-center">
                <h3>{product.name}</h3>
                <p className="text-2xl text-purple-600">₹{product.price}</p>
              </div>
              {hasVoted ? (
                <p className="bg-green-50 border border-green-200 rounded-lg p-3 text-center text-green-700">
                  ✓ Thanks for voting! {yesVotes} Yes · {noVotes} No
                </p>
              ) : (
                <>
                  <div className="space-y-2">
                    <Label htmlFor="voter">Your Name</Label>
                    <Input id="voter" maxLength={60} value={name} onChange={(e) => setName(e.target.value)} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="comment">Comment (Optional)</Label>
                    <Input id="comment" maxLength={300} value={comment} onChange={(e) => setComment(e.target.value)} />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <Button disabled={isSending} onClick={() => handleVote('yes')} className="bg-green-600 hover:bg-green-700">
                      <ThumbsUp className="w-4 h-4 mr-2" />
                      Yes
                    </Button>
                    <Button disabled={isSending} onClick={() => handleVote('no')} className="bg-red-600 hover:bg-red-700">
                      <ThumbsDown className="w-4 h-4 mr-2" />
                      No
                    </Button>
                  </div>
                </>
              )}
            </>
          )}
          {error && <p role="alert" className="text-sm text-center text-red-600">{error}</p>}
          <a href="/" className="block text-center text-sm text-purple-600 hover:underline">
            Visit Fashion Shake
          </a>
        </div>
      </div>
    </div>
  );
}

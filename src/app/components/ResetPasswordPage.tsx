import { useState } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { FashionShakeLogo } from './FashionShakeLogo';
import { errorText, loadAccount, resetPassword } from '../../lib/api';
import type { Account } from '../../lib/types';

interface ResetPasswordPageProps {
  token: string;
  onLogin: (account: Account) => void;
  onBack: () => void;
}

// Opened from the link in the password email (/?reset=...)
export function ResetPasswordPage({ token, onLogin, onBack }: ResetPasswordPageProps) {
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isSending, setIsSending] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsSending(true);
    try {
      await resetPassword(token, password);
      const { account } = await loadAccount();
      if (account) onLogin(account);
      else onBack();
    } catch (e) {
      setError(errorText(e));
      setIsSending(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-pink-800 to-orange-600 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <FashionShakeLogo className="w-20 h-20 mx-auto mb-4" />
          <h1 className="text-white text-3xl mb-2 tracking-wide">FASHION SHAKE</h1>
        </div>
        <form onSubmit={handleSubmit} className="bg-white rounded-2xl p-8 shadow-2xl space-y-4">
          <h2 className="text-2xl text-center">Choose a New Password</h2>
          <div className="space-y-2">
            <Label htmlFor="new-password">New Password</Label>
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              placeholder="At least 8 characters"
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
          <Button
            type="submit"
            disabled={isSending}
            className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
          >
            Save Password
          </Button>
          <button type="button" onClick={onBack} className="w-full text-center text-sm text-gray-600 hover:underline">
            Back to Sign In
          </button>
        </form>
      </div>
    </div>
  );
}

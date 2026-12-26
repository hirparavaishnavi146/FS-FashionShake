import { useState } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { FashionShakeLogo } from './FashionShakeLogo';
import { toast } from 'sonner';
import { errorText, forgotPassword, loadAccount, signIn, signUp } from '../../lib/api';
import type { Account, Features } from '../../lib/types';

interface LoginPageProps {
  features: Features | null;
  onLogin: (account: Account) => void;
}

export function LoginPage({ features, onLogin }: LoginPageProps) {
  const [isSignUp, setIsSignUp] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [isSending, setIsSending] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSending) return;
    setError('');
    setIsSending(true);
    try {
      await (isSignUp ? signUp(name, email, password) : signIn(email, password));
      const { account } = await loadAccount();
      if (!account) throw new Error('Please allow cookies to sign in.');
      onLogin(account);
    } catch (e) {
      setError(errorText(e));
      setIsSending(false);
    }
  };

  const handleSocial = (provider: 'google' | 'facebook', name: string) => {
    if (features?.[provider]) {
      window.location.href = `/api/oauth?provider=${provider}`;
    } else {
      toast.info(`${name} sign-in is not set up yet. Please use your email and password.`);
    }
  };

  const handleForgot = async () => {
    setError('');
    if (!email.trim()) {
      setError('Enter your email above, then press "Forgot password?" again');
      return;
    }
    try {
      await forgotPassword(email);
      toast.success('If this email has an account, a link to choose a new password is on its way.');
    } catch (e) {
      setError(errorText(e));
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-pink-800 to-orange-600 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center mb-4">
            <FashionShakeLogo className="w-20 h-20" />
          </div>
          <h1 className="text-white text-3xl mb-2 tracking-wide">FASHION SHAKE</h1>
          <p className="text-white/80 text-sm">Shop Smart. Shop Sustainable.</p>
        </div>

        <div className="bg-white rounded-2xl p-8 shadow-2xl">
          <div className="mb-6">
            <h2 className="text-2xl text-center mb-2">
              {isSignUp ? 'Create Account' : 'Welcome Back'}
            </h2>
            <p className="text-gray-600 text-sm text-center">
              {isSignUp ? 'Sign up to get started' : 'Sign in to continue shopping'}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {isSignUp && (
              <div className="space-y-2">
                <Label htmlFor="name">Full Name</Label>
                <Input
                  id="name"
                  type="text"
                  placeholder="John Doe"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            {!isSignUp && (
              <div className="flex items-center justify-end">
                <button
                  type="button"
                  onClick={handleForgot}
                  className="text-sm text-gray-600 hover:text-black transition-colors"
                >
                  Forgot password?
                </button>
              </div>
            )}

            {error && <p role="alert" className="text-sm text-red-600">{error}</p>}

            <Button type="submit" disabled={isSending} className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700">
              {isSignUp ? 'Sign Up' : 'Sign In'}
            </Button>
          </form>

          <div className="mt-6 text-center">
            <p className="text-sm text-gray-600">
              {isSignUp ? 'Already have an account?' : "Don't have an account?"}
              {' '}
              <button
                type="button"
                onClick={() => {
                  setIsSignUp(!isSignUp);
                  setError('');
                }}
                className="text-black hover:underline"
              >
                {isSignUp ? 'Sign In' : 'Sign Up'}
              </button>
            </p>
          </div>

          <div className="mt-6">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-300" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-2 bg-white text-gray-500">Or continue with</span>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3">
              <Button
                type="button"
                variant="outline"
                className="w-full"
                onClick={() => handleSocial('google', 'Google')}
              >
                Google
              </Button>
              <Button
                type="button"
                variant="outline"
                className="w-full"
                onClick={() => handleSocial('facebook', 'Facebook')}
              >
                Facebook
              </Button>
            </div>
          </div>

          <p className="mt-6 text-center text-xs text-gray-600">
            <a href="/privacy.html" className="hover:underline">
              Privacy Policy
            </a>
          </p>
        </div>
      </div>
    </div>
  );
}
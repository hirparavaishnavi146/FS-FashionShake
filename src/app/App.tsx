import { useCallback, useEffect, useRef, useState } from 'react';
import { SplashScreen } from './components/SplashScreen';
import { LoginPage } from './components/LoginPage';
import { ShoppingPage } from './components/ShoppingPage';
import { FriendVotePage } from './components/FriendVotePage';
import { Toaster } from './components/ui/sonner';
import { OwnerPage } from './components/OwnerPage';
import { ResetPasswordPage } from './components/ResetPasswordPage';
import { toast } from 'sonner';
import { errorText, loadAccount, verifyEmail } from '../lib/api';
import type { Account, Features } from '../lib/types';

type AppScreen = 'splash' | 'login' | 'shop' | 'vote' | 'reset' | 'owner';

// Links from emails and from Google or Facebook carry one of these
const link = new URLSearchParams(window.location.search);
const voteToken = link.get('vote');
const resetToken = link.get('reset');
const verifyToken = link.get('verify');
const loginErrors: Record<string, string> = {
  setup: 'This sign-in is not set up yet. Please use your email and password.',
  cancelled: 'Sign-in was cancelled.',
  exists: 'You already have an account with this email. Sign in the way you did before.',
  noemail: 'That account did not share an email address. Please sign up with your email.',
  failed: 'Sign-in did not work. Please try again.',
};
const loginError = link.get('login_error');
// Keep one-time codes out of the address bar and history
if (!voteToken && link.size > 0) window.history.replaceState(null, '', '/');

export default function App() {
  const [currentScreen, setCurrentScreen] = useState<AppScreen>('splash');
  const [account, setAccount] = useState<Account | null>(null);
  const [features, setFeatures] = useState<Features | null>(null);
  const savedLogin = useRef<Promise<Account | null>>();

  // Check for a saved login while the splash is showing
  useEffect(() => {
    if (voteToken) return;
    const start = async () => {
      if (verifyToken) {
        await verifyEmail(verifyToken)
          .then(() => toast.success('Your email is confirmed!'))
          .catch((e) => toast.error(errorText(e)));
      }
      const { account, features } = await loadAccount();
      setFeatures(features);
      return account;
    };
    savedLogin.current = start().catch(() => null);
  }, []);

  const handleSplashComplete = async () => {
    if (voteToken) {
      setCurrentScreen('vote');
      return;
    }
    if (resetToken) {
      setCurrentScreen('reset');
      return;
    }
    const saved = await savedLogin.current;
    if (loginError && !saved) toast.error(loginErrors[loginError] ?? loginErrors.failed);
    setAccount(saved ?? null);
    setCurrentScreen(saved ? 'shop' : 'login');
  };

  const handleLogin = (signedIn: Account) => {
    setAccount(signedIn);
    setCurrentScreen('shop');
  };

  const handleSignedOut = useCallback(() => {
    setAccount(null);
    setCurrentScreen('login');
  }, []);

  // Load again: the cart was saved to the account while shopping
  const handleBackToShop = async () => {
    const { account: latest } = await loadAccount().catch(() => ({ account }));
    if (latest) handleLogin(latest);
    else handleSignedOut();
  };

  return (
    <>
      {currentScreen === 'splash' && (
        <SplashScreen onComplete={handleSplashComplete} />
      )}
      {currentScreen === 'login' && <LoginPage features={features} onLogin={handleLogin} />}
      {currentScreen === 'shop' && account && (
        <ShoppingPage
          account={account}
          onSignedOut={handleSignedOut}
          onOpenOwnerPage={() => setCurrentScreen('owner')}
        />
      )}
      {currentScreen === 'owner' && <OwnerPage onBack={handleBackToShop} />}
      {currentScreen === 'reset' && resetToken && (
        <ResetPasswordPage token={resetToken} onLogin={handleLogin} onBack={handleSignedOut} />
      )}
      {currentScreen === 'vote' && voteToken && <FriendVotePage token={voteToken} />}
      <Toaster />
    </>
  );
}

import { useCallback, useEffect, useRef, useState } from 'react';
import { SplashScreen } from './components/SplashScreen';
import { LoginPage } from './components/LoginPage';
import { ShoppingPage } from './components/ShoppingPage';
import { FriendVotePage } from './components/FriendVotePage';
import { Toaster } from './components/ui/sonner';
import { loadAccount } from '../lib/api';
import type { Account } from '../lib/types';

type AppScreen = 'splash' | 'login' | 'shop' | 'vote';

const voteToken = new URLSearchParams(window.location.search).get('vote');

export default function App() {
  const [currentScreen, setCurrentScreen] = useState<AppScreen>('splash');
  const [account, setAccount] = useState<Account | null>(null);
  const savedLogin = useRef<Promise<Account | null>>();

  // Check for a saved login while the splash is showing
  useEffect(() => {
    if (!voteToken) savedLogin.current = loadAccount().catch(() => null);
  }, []);

  const handleSplashComplete = async () => {
    if (voteToken) {
      setCurrentScreen('vote');
      return;
    }
    const saved = await savedLogin.current;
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

  return (
    <>
      {currentScreen === 'splash' && (
        <SplashScreen onComplete={handleSplashComplete} />
      )}
      {currentScreen === 'login' && <LoginPage onLogin={handleLogin} />}
      {currentScreen === 'shop' && account && (
        <ShoppingPage account={account} onSignedOut={handleSignedOut} />
      )}
      {currentScreen === 'vote' && voteToken && <FriendVotePage token={voteToken} />}
      <Toaster />
    </>
  );
}

import { useEffect } from 'react';

interface SplashScreenProps {
  onComplete: () => void;
}

// The splash itself is plain HTML (index.html) and CSS (src/styles/splash.css),
// so it shows before React loads. This waits for its fade-out to finish.
export function SplashScreen({ onComplete }: SplashScreenProps) {
  useEffect(() => {
    const splash = document.getElementById('splash');
    const fade = splash?.getAnimations()[0];
    Promise.resolve(fade?.finished)
      .catch(() => undefined)
      .then(() => {
        splash?.remove();
        onComplete();
      });
    // Runs once, when the app starts
  }, []);

  return null;
}

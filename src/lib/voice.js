// Real voice search using the browser's speech recognition.

export function isVoiceSupported() {
  return 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window;
}

/**
 * @param {{ onText: (text: string) => void, onError: (message: string) => void, onEnd: () => void }} handlers
 * @returns {() => void} stops listening
 */
export function listen({ onText, onError, onEnd }) {
  const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition;
  const recognition = new Recognition();
  recognition.lang = 'en-IN';
  recognition.onresult = (event) => onText(event.results[0][0].transcript);
  recognition.onerror = (event) => {
    if (event.error === 'aborted') return;
    const messages = {
      'not-allowed': 'Allow microphone access to use voice search.',
      'no-speech': 'I did not hear anything. Please try again.',
      'audio-capture': 'No microphone was found.',
    };
    onError(messages[event.error] ?? 'Voice search is not available right now.');
  };
  recognition.onend = onEnd;
  recognition.start();
  return () => recognition.abort();
}

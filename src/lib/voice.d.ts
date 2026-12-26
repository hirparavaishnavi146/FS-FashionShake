export function isVoiceSupported(): boolean;
export function listen(handlers: {
  onText: (text: string) => void;
  onError: (message: string) => void;
  onEnd: () => void;
}): () => void;

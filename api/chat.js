// JavaScript (Node) function: chatbot replies. POST /api/chat {"message": "..."}
import { readFileSync } from 'node:fs';

const products = JSON.parse(readFileSync(new URL('../data/products.json', import.meta.url), 'utf8'));

// Products sharing the most words with the message, e.g. "black dress"
function findProducts(message) {
  const words = (text) => (text.toLowerCase().match(/[a-z]{3,}/g) ?? []).map((w) => w.replace(/(?<=ss)es$|(?<!s)s$/, ''));
  const asked = new Set(words(message));
  const scored = products
    .map((p) => ({ ...p, score: words(p.name).filter((w) => asked.has(w)).length }))
    .filter((p) => p.score > 0);
  const best = Math.max(...scored.map((p) => p.score));
  return scored.filter((p) => p.score === best).slice(0, 3);
}

export function getBotResponse(userMessage) {
  const lowerMessage = userMessage.toLowerCase();

  if (lowerMessage.includes('size') || lowerMessage.includes('sizing')) {
    return "I can help you find your perfect size! Our smart size finder uses your measurements. What's your height and weight? Or you can check individual product pages for detailed size charts.";
  }
  if (lowerMessage.includes('payment') || lowerMessage.includes('pay')) {
    const online = process.env.RAZORPAY_KEY_ID && process.env.RAZORPAY_KEY_SECRET;
    return online
      ? 'You can pay online with UPI, card or net banking, or choose Cash on Delivery. Having trouble with checkout? Let me know!'
      : 'We currently accept Cash on Delivery: you pay when your order arrives. Having trouble with checkout? Let me know!';
  }
  if (lowerMessage.includes('return') || lowerMessage.includes('exchange')) {
    return "We offer easy 30-day returns and exchanges! Plus, check out our buy-back program for sustainable fashion. You can sell your old clothes back to us!";
  }
  if (lowerMessage.includes('sustainable') || /\beco\b/.test(lowerMessage)) {
    return "Great choice! 🌱 Look for items with the ECO badge. We partner with sustainable brands and offer recycling/upcycling options. Every purchase makes a difference!";
  }
  if (lowerMessage.includes('track') || lowerMessage.includes('order')) {
    return "Tap the profile icon at the top to open 'My Orders'. You can see each order's status there, or cancel it.";
  }
  if (lowerMessage.includes('discount') || lowerMessage.includes('offer')) {
    return "🎁 Try our Fashion Treasure Hunt! Hidden discount codes are scattered across product listings. Also check out daily deals and first-time buyer offers!";
  }
  if (lowerMessage.includes('friend') || lowerMessage.includes('share')) {
    return "Love our Friend Review Mode? Share any outfit with friends and get instant Yes/No votes before buying. Fashion is better with friends! 👯";
  }
  const found = findProducts(lowerMessage);
  if (found.length > 0) {
    const list = found.map((p) => `${p.name} (₹${p.price})`).join(', ');
    return `I found some great options! ${list}. Type the name in the search bar to see more.`;
  }

  return "I'm here to help with product searches, sizing, payments, returns, and more! You can also try voice shopping - just say what you're looking for! 🎤";
}

export async function POST(request) {
  const body = await request.json().catch(() => null);
  const message = typeof body?.message === 'string' ? body.message.trim() : '';
  if (!message || message.length > 500) {
    return Response.json({ error: 'message must be 1 to 500 characters' }, { status: 400 });
  }
  return Response.json({ reply: getBotResponse(message) });
}

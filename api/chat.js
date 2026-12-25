// JavaScript (Node) function: chatbot replies. POST /api/chat {"message": "..."}

export function getBotResponse(userMessage) {
  const lowerMessage = userMessage.toLowerCase();

  if (lowerMessage.includes('size') || lowerMessage.includes('sizing')) {
    return "I can help you find your perfect size! Our smart size finder uses your measurements. What's your height and weight? Or you can check individual product pages for detailed size charts.";
  }
  if (lowerMessage.includes('payment') || lowerMessage.includes('pay')) {
    return "We accept credit/debit cards, UPI, net banking, and digital wallets. All payments are secure and encrypted. Having payment issues? Let me know!";
  }
  if (lowerMessage.includes('return') || lowerMessage.includes('exchange')) {
    return "We offer easy 30-day returns and exchanges! Plus, check out our buy-back program for sustainable fashion. You can sell your old clothes back to us!";
  }
  if (lowerMessage.includes('sustainable') || lowerMessage.includes('eco')) {
    return "Great choice! 🌱 Look for items with the ECO badge. We partner with sustainable brands and offer recycling/upcycling options. Every purchase makes a difference!";
  }
  if (lowerMessage.includes('track') || lowerMessage.includes('order')) {
    return "You can track your order in the 'My Orders' section. Need your tracking number? Share your order ID and I'll help!";
  }
  if (lowerMessage.includes('discount') || lowerMessage.includes('offer')) {
    return "🎁 Try our Fashion Treasure Hunt! Hidden discount codes are scattered across product listings. Also check out daily deals and first-time buyer offers!";
  }
  if (lowerMessage.includes('friend') || lowerMessage.includes('share')) {
    return "Love our Friend Review Mode? Share any outfit with friends and get instant Yes/No votes before buying. Fashion is better with friends! 👯";
  }
  if (lowerMessage.includes('black') && lowerMessage.includes('dress')) {
    return "Looking for black dresses? I found some great options! Check our Party Wear section. Use voice search by saying 'Show me black party dresses under ₹2000' for instant results!";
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

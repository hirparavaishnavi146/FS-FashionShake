// Opens Razorpay's own payment window. Card and UPI details go to Razorpay, never to this shop.

function loadScript() {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = () => resolve();
    script.onerror = () => {
      script.remove();
      reject(new Error('The payment window could not open. Check your internet connection.'));
    };
    document.head.append(script);
  });
}

/**
 * Resolves when the customer finishes or closes the window.
 * The server then asks Razorpay whether the payment really happened.
 */
export async function openPayment({ checkout, name, email, phone }) {
  await loadScript();
  await new Promise((resolve) => {
    new window.Razorpay({
      ...checkout,
      currency: 'INR',
      name: 'Fashion Shake',
      prefill: { name, email, contact: phone },
      theme: { color: '#9333ea' },
      handler: () => resolve(),
      modal: { ondismiss: () => resolve() },
    }).open();
  });
}

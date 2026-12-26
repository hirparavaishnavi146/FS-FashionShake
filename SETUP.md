# Setup: add your own keys

Each service is optional. The shop works without it, and starts using it once its keys are added.

**Where to put the keys**

- **Online:** Vercel project → Settings → Environment Variables. Then deploy again.
- **On your computer:** copy `.env.example` to `.env`, fill it in, and restart `npm run dev`.

Keys are secret. Never put them in GitHub or in a chat. `.env` is already ignored by Git.

In the steps below, replace `YOUR-SITE` with your address, such as `fs-fashion-shake.vercel.app`.

## 1. Owner page

| Name | Value |
| --- | --- |
| `OWNER_EMAIL` | Your email address |

1. Sign up in the shop with that email.
2. Open the "Confirm Email" link you receive. (On your computer without email keys, the link is printed in the terminal.)
3. Refresh the shop. The menu (☰) now shows **Owner Page**.

## 2. Emails and password reset (Gmail)

| Name | Value |
| --- | --- |
| `SMTP_USER` | Your Gmail address |
| `SMTP_PASSWORD` | A Google **app password**, not your normal password |
| `SHOP_ADDRESS` | Address where customers send Buy-Back parcels |

1. Turn on 2-Step Verification in your Google account.
2. Open https://myaccount.google.com/apppasswords and create an app password.

The Buy-Back label is printable, but postage is not paid. Prepaid labels need a courier account.

## 3. Online payment (Razorpay)

| Name | Value |
| --- | --- |
| `RAZORPAY_KEY_ID` | Starts with `rzp_test_` while testing |
| `RAZORPAY_KEY_SECRET` | The secret shown with it |

1. Create an account at https://razorpay.com and switch the dashboard to **Test Mode**.
2. Generate API keys in the account settings. Test payments use no real money.
3. For real payments, Razorpay must approve your account. Then replace both keys with live keys.

## 4. Google login

| Name | Value |
| --- | --- |
| `GOOGLE_CLIENT_ID` | From Google Cloud |
| `GOOGLE_CLIENT_SECRET` | From Google Cloud |

1. Open https://console.cloud.google.com, create a project and set up the OAuth consent screen.
2. Create an **OAuth client ID** of type **Web application**.
3. Add these **Authorized redirect URIs**:
   - `https://YOUR-SITE/api/oauth`
   - `http://localhost:5173/api/oauth`
4. Publish the consent screen so that everyone can sign in, not only test users.

## 5. Facebook login

| Name | Value |
| --- | --- |
| `FACEBOOK_APP_ID` | From Meta for Developers |
| `FACEBOOK_APP_SECRET` | From Meta for Developers |

1. Open https://developers.facebook.com, create an app and add **Facebook Login**.
2. Allow the `email` permission.
3. Add `https://YOUR-SITE/api/oauth` as a **Valid OAuth Redirect URI**.
4. Switch the app to **Live**. Until then, only you and your testers can sign in. Meta may ask for a privacy policy page or extra checks.

## Check it

Open **Owner Page → Setup**. It shows which services have their keys.

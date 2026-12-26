
  # Online Clothing Shopping App

  This is a code bundle for Online Clothing Shopping App. The original project is available at https://www.figma.com/design/XHiLBPHNjuzR0zJGcVZdrV/Online-Clothing-Shopping-App.

  ## Running the code

  On Windows, double-click `START.bat`. Or do it by hand:

  Run `npm i` to install the dependencies.

  Run `npm run dev` to start the development server. Python 3 must be installed; it starts by itself.
  On your computer, data is saved in `.data/shop.db` (SQLite), so no database setup is needed.

  ## Technologies

  | Technology | What it does here |
  | --- | --- |
  | HTML | Page and splash screen (`index.html`) |
  | CSS | Splash animation (`src/styles/splash.css`), Tailwind theme (`src/styles/`) |
  | TypeScript + React | All shop screens (`src/app/`) and the API client (`src/lib/`) |
  | JavaScript (Node) | Chatbot replies (`api/chat.js`) |
  | Python | Accounts, search, sizes, discounts, orders, buy-back, friend votes (`api/*.py`) |
  | SQL | Database tables and queries (`api/_lib/db.py`): Postgres online, SQLite locally |
  | Vercel | Hosts the site and runs `api/` as functions (`vercel.json`) |

  Products are in `data/products.json`, used by both React and Python.

  ## API

  | Address | Method | What it does |
  | --- | --- | --- |
  | `/api/auth` | POST | `signup`, `login`, `logout`, `forgot`, `reset`, `verify` |
  | `/api/oauth` | GET | Google and Facebook login |
  | `/api/reviews` | GET, POST | Customer reviews |
  | `/api/admin` | GET, POST | Owner page |
  | `/api/account` | GET, POST | Read the account; save cart and favorites |
  | `/api/orders` | GET, POST | List orders; `place`, `pay`, `confirm`, `cancel` |
  | `/api/buyback` | GET, POST | List and send Buy-Back requests |
  | `/api/friends` | GET, POST | Friend voting links; `create`, `vote`, `invite` |
  | `/api/search`, `/api/size`, `/api/discount` | POST | Search, size finder, discount codes |
  | `/api/chat` | POST | Chatbot (JavaScript) |

  ## Put it online with Vercel

  1. In your Vercel project, open **Storage** and add a Postgres database such as Neon.
  2. Connect it to this project. This sets `DATABASE_URL`.
  3. Deploy again. The tables are created automatically.

  For the owner page, emails, online payment and Google or Facebook login, follow [SETUP.md](SETUP.md).

  ## Tests

  `npm run test:js` and `npm run test:py`

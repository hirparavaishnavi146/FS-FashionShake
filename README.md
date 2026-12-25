
  # Online Clothing Shopping App

  This is a code bundle for Online Clothing Shopping App. The original project is available at https://www.figma.com/design/XHiLBPHNjuzR0zJGcVZdrV/Online-Clothing-Shopping-App.

  ## Running the code

  Run `npm i` to install the dependencies.

  Run `npm run dev` to start the development server. Python 3 must be installed; it starts by itself.

  ## Technologies

  | Technology | What it does here |
  | --- | --- |
  | HTML | Page and splash screen (`index.html`) |
  | CSS | Splash animation (`src/styles/splash.css`), Tailwind theme (`src/styles/`) |
  | TypeScript + React | All shop screens (`src/app/`) and the API client (`src/lib/`) |
  | JavaScript (Node) | Chatbot replies (`api/chat.js`) |
  | Python | Search, size finder, discount codes and checkout bill (`api/*.py`) |
  | Vercel | Hosts the site and runs `api/` as functions (`vercel.json`) |

  Products are in `data/products.json`, used by both React and Python.

  ## Tests

  `npm run test:js` and `npm run test:py`

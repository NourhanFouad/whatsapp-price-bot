# WhatsApp price list bot

A small service that answers WhatsApp messages from a shop's price list: it
greets people, answers "how much is X" in Arabic or English, sends the whole
price list as a file when asked, and says plainly when it does not know a
product.

It speaks the real WhatsApp Cloud API: the same `GET /webhook` verification
handshake Meta uses and the same `POST /webhook` message payload. A local
simulator page runs the identical reply pipeline, so the whole conversation can
be demonstrated without a Meta account.

## What works right now

- **Webhook verification** — `GET /webhook` answers Meta's `hub.mode` /
  `hub.verify_token` / `hub.challenge` handshake and refuses a wrong token.
- **Inbound messages** — `POST /webhook` reads the Cloud API shape
  (`entry[].changes[].value.messages[]`), including text, button and list
  replies, and ignores delivery-status callbacks without erroring.
- **Price list import** — CSV or Excel (`.xlsx`), with columns recognised in
  English or Arabic (`name` / `اسم الصنف`, `price` / `السعر`, `sku`, `unit`,
  `category`, `aliases`). Rows with no readable price are skipped and counted,
  never invented.
- **Matching** — Arabic normalisation (diacritics, alef/ya/ta-marbuta folding,
  a light `ال` stem) plus fuzzy token matching, so "بكام البن التركي", "coffee
  beans" and "cofee beens" all land on the right product.
- **Replies** — greeting, price answer with code/category and near-miss
  alternatives, a not-found fallback that lists real products, the price list
  as a document, thanks, and a hand-off to a human.
- **Simulator** — `/` is a phone-shaped chat page that posts to
  `/simulator/messages`, which calls the same `handle_message` the webhook
  calls. Conversations are stored in SQLite and visible under
  `/admin/conversations`.
- **Outbound sends** — `app/whatsapp.py` posts to the Graph API when a token and
  phone number id are configured. Without them it runs in dry-run mode and
  returns the exact payload it would have sent.

## What needs a real WhatsApp Business account

- Actual delivery to a phone. That needs a Meta app, a WhatsApp Business
  account, a phone number id and a permanent token, set as
  `WHATSAPP_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID`. The code path is written and
  dry-run tested; it has not sent a real message from this repository.
- Sending the price list as a document requires the file to be reachable at a
  public URL (`PUBLIC_BASE_URL`), because the Cloud API takes a link, not an
  upload.
- Webhook delivery needs a public HTTPS URL registered in the Meta app. Locally
  you would tunnel one.
- Media messages from customers (voice notes, photos) are acknowledged but not
  interpreted; only text, button and list replies are answered.
- No conversation state beyond the log: this is a price lookup bot, not a
  ordering system, and it does not take payments.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export FLASK_APP=run.py
flask db migrate
flask seed-demo        # imports data/sample_price_list.csv

python3 run.py         # http://127.0.0.1:5005
```

Open `http://127.0.0.1:5005/` for the simulator, or upload your own list at
`/admin/price-list`.

## Point Meta at it

```bash
export WHATSAPP_VERIFY_TOKEN=choose-something
export WHATSAPP_TOKEN=EAAG...            # permanent token
export WHATSAPP_PHONE_NUMBER_ID=1234567890
export PUBLIC_BASE_URL=https://your-host
```

In the Meta app dashboard set the callback URL to `https://your-host/webhook`
and the verify token to the same value, then subscribe to the `messages` field.

## Tests

```bash
PYTHONPATH=. pytest -q
```

40 tests: matching (Arabic, English, aliases, typos, honest misses), intent and
reply composition, the webhook handshake and payload handling, the simulator
endpoints, and CSV/Excel import including skipped rows and price formats.

## Layout

```
app/
  __init__.py     app factory and configuration
  db.py           SQLite connection and migration runner
  migrations/     0001 products, price lists, conversations, messages
  pricing.py      CSV/Excel import and price parsing
  matcher.py      Arabic/English normalisation and fuzzy matching
  intents.py      intent detection and reply text
  bot.py          the reply pipeline shared by webhook and simulator
  webhook.py      Cloud API verification and inbound handling
  whatsapp.py     Cloud API client, with a dry-run mode
  simulator.py    the local chat page and its JSON endpoints
  admin.py        price list upload and conversation list
  seed.py         `flask seed-demo`
  templates/      simulator, price list, conversations
data/sample_price_list.csv
tests/
```

## Notes

- Prices are stored in piastres (integer cents) and formatted on the way out,
  so no floating point rounding creeps into a quote.
- The demo shop in the sample file and in the reply text ("Nour Fresh Market")
  is invented sample data, not a real business.
- Single-process SQLite, Flask development server: fine for a demo, not sized
  for production traffic.

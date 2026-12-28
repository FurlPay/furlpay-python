# Furlpay Python SDK

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Zero dependencies](https://img.shields.io/badge/Zero%20dependencies-4C1?style=flat-square)

```bash
pip install furlpay
```

```python
import os
from furlpay import Furlpay, construct_event

client = Furlpay(api_key=os.environ["FURLPAY_API_KEY"])

# Place a fractional order
order = client.investing_create_order(symbol="AAPL", side="buy", notional=25)

# Verify an incoming webhook (e.g. in a Flask route)
event = construct_event(
    request.data,
    request.headers.get("furlpay-signature"),
    os.environ["FURLPAY_ENDPOINT_SECRET"],
)
```

Uses only the Python standard library — no runtime dependencies.

## Async usage

`AsyncFurlpay` provides the same API methods and errors as `Furlpay`. Await
each call in an async application. For example, in a FastAPI app:

```python
import os

from fastapi import FastAPI
from furlpay import AsyncFurlpay

app = FastAPI()
client = AsyncFurlpay(api_key=os.environ["FURLPAY_API_KEY"])


@app.get("/wallets")
async def get_wallets():
    return await client.wallets_retrieve()
```

Use this pattern inside your application's authenticated routes. The async
client runs HTTP requests in the event loop's thread pool and adds no SDK
dependencies. Canceling an await does not stop a request that has already
started.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests use a local HTTP server and require no API keys.

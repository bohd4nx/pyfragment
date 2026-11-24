# Quick Start

Use this minimal example to verify that your credentials, cookies, and wallet setup are correct.

```python
import asyncio

from pyfragment import FragmentClient
from pyfragment.enums import PaymentMethod


async def main() -> None:
    async with FragmentClient(
        seed="word1 word2 ... word24",
        api_key="YOUR_API_KEY",  # tonconsole.com (tonapi, default) or t.me/toncenter
        cookies={
            "stel_ssid": "...",
            "stel_dt": "...",
            "stel_token": "...",
            "stel_ton_token": "...",
        },
        wallet_version="V5R1",   # or "V4R2", "HighloadV2", "HighloadV3R1", "TG"
        api_provider="tonapi",   # or "toncenter"
    ) as client:
        wallet = await client.get_wallet()
        print("GRAM: %s | USDT: %s" % (wallet.gram_balance, wallet.usdt_balance))

        recipient = "https://t.me/username"  # also: @username, username

        stars = await client.purchase_stars(recipient, amount=500, payment_method=PaymentMethod.USDT_GRAM)
        print("Sent %s Stars to %s | tx: %s" % (stars.amount, stars.username, stars.transaction_id))

        premium = await client.purchase_premium(recipient, months=6, payment_method=PaymentMethod.GRAM)
        print("Sent Premium %sm to %s | tx: %s" % (premium.amount, premium.username, premium.transaction_id))


asyncio.run(main())
```

If this script returns wallet data, your setup is healthy.

Fragment can refuse a request for reasons that depend on the recipient or the amount. Each has its own exception, so you never need to read message text:

```python
from pyfragment import BelowMinimumError, FragmentError, UserNotFoundError

try:
    await client.purchase_stars(recipient, amount=50)
except BelowMinimumError as error:
    print(f"Fragment sells this recipient at least {error.minimum} Stars")
except UserNotFoundError:
    print("No such user on Fragment")
except FragmentError as error:
    print(f"Failed (retryable={error.retryable}): {error}")
```

See [Error Handling](../reference/errors.md) for the full list.

Then move to feature pages:

- Stars: [Purchase](../client/stars/purchase.md), [Giveaway](../client/stars/giveaway.md)
- Premium: [Purchase](../client/premium/purchase.md), [Giveaway](../client/premium/giveaway.md)
- Marketplace: [Overview](../client/marketplace/overview.md)
- Your account: [Assets and purchase history](../client/assets/overview.md), [Wallet](../client/wallet.md)
- Numbers: [Anonymous Numbers](../client/anonymous-numbers/overview.md)
- Utility operations: [Raw API Calls](../client/raw-call.md)

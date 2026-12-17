# Error Handling

Tell failures apart by exception class and attributes, never by message text.

## Exception hierarchy

- `FragmentError` — every error has `retryable`: nothing was sent and repeating the call may succeed
  - `ClientError`
    - `ConfigurationError` — invalid argument or client option
    - `CookieError` — unreadable cookies or missing `stel_*` keys
  - `FragmentAPIError` — Fragment's API answered with an error (the message is Fragment's own text)
    - `NetworkError` — Fragment could not be reached (retryable)
    - `ServerError` — Fragment answered "Server error" in a normal response (retryable)
    - `HTTPStatusError` — unexpected HTTP status: `status`, `url` (retryable for 429 and 5xx)
    - `SessionExpiredError` — the session behind the cookies is logged out: refresh the cookies
    - `RecipientError`
      - `UserNotFoundError`
      - `ChannelNotFoundError`
      - `AlreadySubscribedError`
    - `AmountError` — an amount Fragment refuses: `minimum` and/or `maximum` when its message names them
      - `BelowMinimumError` — under the minimum (sometimes per recipient, e.g. 35,000 Stars)
      - `AboveMaximumError` — over the maximum (Stars, winners or subscriptions)
    - `InvalidPackageError` — not one of Fragment's fixed packages
    - `InvoiceExpiredError` — the invoice expired before its transaction was requested (retryable)
    - `WalletAlreadyLinkedError` — `link_wallet()` on a wallet that is already linked
    - `VerificationError` — KYC required
    - `ParseError`
    - `AnonymousNumberError`
  - `ChainError` — the GRAM (ex TON) side
    - `ProviderError` — tonapi/toncenter failed: `status` (retryable)
    - `TransactionError` — Fragment's transaction can't be signed (invalid, or its invoice expired: retryable)
    - `InsufficientFundsError` — the wallet can't pay for the transfer on top of the others in its message; nothing was sent
  - `UnexpectedError`

## Did money leave the wallet?

`retryable=True` on any error means nothing was paid and the purchase is safe to retry. The library signs and sends a transfer only once; if the send fails, Fragment's confirmation API is the authoritative signal. See [Payment Safety](../client/transfers.md).

## Recommended handling pattern

```python
from pyfragment import (
    ConfigurationError,
    FragmentError,
    SessionExpiredError,
    UserNotFoundError,
)

try:
    result = await client.purchase_stars("@username", amount=500)
except UserNotFoundError:
    ...  # recipient does not exist on Fragment
except SessionExpiredError:
    ...  # refresh the Fragment cookies
except ConfigurationError:
    ...  # invalid local input
except FragmentError as error:
    ...  # anything else; error.retryable says whether to try again
```

## Method-to-error mapping

- Stars purchase: `ConfigurationError`, `UserNotFoundError`, `BelowMinimumError`, `AboveMaximumError`, `InvoiceExpiredError`, `VerificationError`
- Premium purchase: the same plus `AlreadySubscribedError` (raised as soon as Fragment reports it at recipient lookup)
- Stars giveaway: `ConfigurationError`, `ChannelNotFoundError`, `InvalidPackageError`, `AboveMaximumError`, `InvoiceExpiredError`, `VerificationError`
- Premium giveaway: `ConfigurationError`, `ChannelNotFoundError`, `AboveMaximumError`, `InvoiceExpiredError`, `VerificationError`
- `link_wallet()`: `WalletAlreadyLinkedError`
- Any call to Fragment: `SessionExpiredError`, `HTTPStatusError`, `ServerError`, `NetworkError`
- Any purchase or giveaway, at the transfer step: `InsufficientFundsError`, `TransactionError`, `ProviderError`
- Wallet and transfer lookups: `ProviderError`

## Canonical messages

See `pyfragment/exceptions.py` for the message templates.

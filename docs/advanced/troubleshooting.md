# Troubleshooting

When something breaks, start here. Most issues are caused by cookies, session state, or wallet balance.

## Auth/session errors

`SessionExpiredError` covers every way Fragment reports a logged-out session: HTTP 401/403, "Access denied", a missing
request id, or a page without the API hash.

Actions:

- re-login on fragment.com,
- refresh cookies,
- ensure `stel_token` and `stel_ton_token` are present.
- verify constructor payload in [Library and Configuration](../getting-started/configuration.md).

If Fragment returned a specific reason, the exception is a `FragmentAPIError` whose message is that reason — a request
validation error, not a session problem, so re-logging in won't help. The common reasons have their own subclasses:
`BelowMinimumError` / `AboveMaximumError` (an amount or count outside what Fragment sells, with `minimum` / `maximum`),
`InvalidPackageError`, `InvoiceExpiredError` and `WalletAlreadyLinkedError`; see [Error Handling](../reference/errors.md). `HTTPStatusError` with
a 5xx `status` means Fragment is temporarily unavailable (retry it yourself in a moment; the library only repeats HTTP 429).

## Wrong or empty wallet

If `get_wallet()` shows an address your wallet app doesn't, the `wallet_version` or `mnemonic_type` is wrong: see
[Wallets](../getting-started/configuration.md#wallets). Don't pay from that configuration.

## Balance/transaction failures

- `InsufficientFundsError`: the wallet's GRAM balance doesn't cover the transfer, the ones ahead of it in the same message and the 0.1 GRAM gas reserve. Nothing was signed for it; top up the wallet and start the purchase again.
- A USDT balance that is too low isn't detected up front: the transfer fails on-chain and `confirmed` stays `False`, exactly as for a slow confirmation. Check it with `get_wallet()` first, and look the transfer up by `transaction_id` before retrying.
- The log line `The previous transfer has not landed yet, is the wallet funded?` means the last message hasn't advanced the wallet's seqno after 15 seconds; the next payments wait until it lands or expires (up to 60 seconds).
- `ProviderError`: tonapi/toncenter failed (a rejected API key shows up here with the provider's message, e.g.
  `401 invalid token`). Nothing was sent.
- USDT has to be on the **Fragment-linked wallet**.

## `confirmed` is `False`

The transfer was signed and sent — `transaction_id` is set. `confirmed` is a separate, best-effort signal: after
sending, the client reports the transaction to Fragment and waits up to ~60s (`confirm_timeout`) for Fragment's own
backend to acknowledge it. `False` usually means that acknowledgement didn't arrive in time (slow Fragment backend,
network blip) although the payment went through. It is also what a transfer that failed on-chain looks like (for
example, not enough USDT), because Fragment never confirms it. So don't retry on it blindly, and don't assume it was paid:
look the transfer up on-chain by `transaction_id` (or the `Ref#…` in `comment`) and check the balance with
`get_wallet()`. The reverse holds too: Fragment confirms per session, so `confirmed=True` can come from another
purchase running at the same time. See [Result Models](../reference/models.md#confirmed).

## A purchase failed and left an open invoice

If a purchase/giveaway fails *after* Fragment already opened an invoice (for example KYC is required or the
wallet fails to sign), the invoice stays open until it expires on its own; Fragment offers no way to cancel a GRAM or
USDT invoice (`cancelInvoice` answers "Bad request" for it). Nothing is charged for an invoice that was never paid.
See [Payment Safety](../client/transfers.md) for how the library handles transfer errors.

## SSL-related broadcast failures

If a broadcast error mentions SSL during **TON transaction broadcast** (not Fragment page loading — those use curl_cffi with bundled SSL):

```bash
pip install --upgrade certifi
```

On macOS, also run Python's `Install Certificates.command` if needed.

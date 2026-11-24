# Stars Giveaway

Use this method to run a Stars giveaway for a channel audience.

## Method

```python
await client.giveaway_stars(
    channel: str,
    winners: int,
    amount: int,
    payment_method: PaymentMethod = PaymentMethod.GRAM,
) -> StarsGiveawayResult
```

## Parameters

- `channel`: accepts `@channel`, `channel`, or `https://t.me/channel`
- `winners`: integer from `1` to `amount // 100` (up to `10_000`)
- `amount`: one of Fragment's packages, from `500` to `1_000_000` (500, 1000, 1500, 2500, 5000, 10000, 25000, 35000, 50000, 100000, 150000, 500000, 1000000)
- `payment_method`: `PaymentMethod.GRAM` (default) or `PaymentMethod.USDT_GRAM` — any other value raises `ConfigurationError`

**The package is split between the winners**: `amount=1000` with `winners=10` gives 100 Stars each, and every winner gets at least 100.

## Return

- `StarsGiveawayResult(transaction_id, channel, winners, amount, confirmed, comment, boc)`

`confirmed` reflects Fragment's own post-broadcast acknowledgement, not whether the transfer happened — see [Result Models](../../reference/models.md#confirmed).

## Typical errors

- `ConfigurationError`: bad argument, or more winners than the package allows
- `ChannelNotFoundError`: unknown name, or a user or bot instead of a channel
- `InvalidPackageError`: `amount` is not one of Fragment's packages
- `AboveMaximumError`: Fragment allows fewer winners for this package (`maximum`)
- `InvoiceExpiredError`: the invoice expired before it was paid (retryable)
- `VerificationError`

## Example

```python
result: StarsGiveawayResult = await client.giveaway_stars("@channel", winners=3, amount=1000)
print(result.transaction_id)
```

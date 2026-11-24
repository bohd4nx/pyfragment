# Premium Giveaway

Use this method to run a Telegram Premium giveaway for your channel.

## Method

```python
await client.giveaway_premium(
    channel: str,
    winners: int,
    months: int = 3,
    payment_method: PaymentMethod = PaymentMethod.GRAM,
) -> PremiumGiveawayResult
```

## Parameters

- `channel`: accepts `@channel`, `channel`, or `https://t.me/channel`
- `winners`: integer from `1` to `24_000`
- `months`: one of `3`, `6`, `12`
- `payment_method`: `PaymentMethod.GRAM` (default) or `PaymentMethod.USDT_GRAM` — any other value raises `ConfigurationError`

**`winners` must be a positive integer, and large values can increase total cost significantly.**

## Return

- `PremiumGiveawayResult(transaction_id, channel, winners, amount, confirmed, comment, boc)`

`confirmed` reflects Fragment's own post-broadcast acknowledgement, not whether the transfer happened — see [Result Models](../../reference/models.md#confirmed).

## Typical errors

- `ConfigurationError`
- `ChannelNotFoundError`: unknown name, or a user or bot instead of a channel
- `AboveMaximumError`: more subscriptions than Fragment allows (`maximum`)
- `InvoiceExpiredError`: the invoice expired before it was paid (retryable, nothing was charged)
- `VerificationError`

## Example

```python
result: PremiumGiveawayResult = await client.giveaway_premium("@channel", winners=100, months=3)
print(result.amount)
```

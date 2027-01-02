# Payment Safety

Every purchase ends with a GRAM (ex TON) transfer signed by your wallet. This page explains what the library guarantees about it.

## What the library guarantees

- **A transfer is signed and sent once.** A second payment is never made.
- **A transfer expires.** The signed message is valid for at most 60 seconds, and never past the deadline Fragment set for the invoice. An already-expired invoice is not paid.
- **Send errors are logged, not raised.** The blockchain provider's answer to the send call is not the source of truth — toncenter answers 500 to some sends that went through. Only a definite rejection (HTTP 4xx other than 429) raises `ProviderError` with `retryable=False`.
- **Fragment's payload is signed byte for byte**, in exact integer units. Before a group is signed, the wallet balance is read afresh and the group is checked as a whole, plus a 0.1 GRAM gas reserve. A payment the wallet can't cover fails with `InsufficientFundsError` (`retryable=False`) and nothing is signed for it; the others go out. Only the GRAM a transfer carries is checked, not the USDT balance. Still confirm on-chain: V5R1 and Telegram Wallet require `IGNORE_ERRORS` in the send mode, so a transfer the chain refuses is skipped without an error, and Fragment never confirms it (`confirmed=False`).
- **Purchases run concurrently; only signing and sending is serialized.** Waiting for Fragment's confirmation never holds up another purchase. Processes that share a seed pass one shared `TransferCoordinator` (for example backed by Redis) to the client. Keep the system clock synced (NTP).

## Concurrency and batching

A node rejects a message whose seqno is ahead of the chain, so a wallet can land one message per block (about 5 seconds). Payments therefore queue per wallet, and while one message waits for its block the next ones pile up. With `max_batch` above `1` everything that has queued goes out together in **one external message**: one seqno and one provider call for the whole group. A lone payment is never held back to wait for company.

```python
client = FragmentClient(..., wallet_version="V5R1", max_batch=50)
```

- Any purchase queues this way — Stars, Premium, giveaways, in GRAM or USDT — and different kinds can share one message.
- The wallet caps the group: W5 and Telegram Wallet 255, V4R2 4, HighloadV2 254, HighloadV3R1 64516.
- Payments queue per wallet within a process, so share one client (or a few) per process to let them group. Clients that share a wallet share its queue, and a group follows its first payment's client: give them the same `max_batch` and `transfer_coordinator`.
- Payments of one group share `msg_hash` and `boc`; each still gets its own `TransferIntent` and its own `on_transfer_prepared` call.
- A payment whose invoice expired while queued fails as retryable.
- Cancelling a purchase (or a timeout such as `asyncio.wait_for`) only stops it while it is still queued. Once its group is being signed and sent, the transfer goes out anyway and the caller never sees its `transaction_id` (the log says `Payment sent after its caller was cancelled` with its `msg_hash` and `comment`; if every caller of a group is cancelled before the send, nothing is sent). Don't blindly retry after a timeout: use `on_transfer_prepared` or the log to find out.
- `on_transfer_prepared` runs in a task of its own, with a copy of the context (`contextvars`) of the purchase that queued it. A task-scoped resource, such as a session scoped to the current task, is not the caller's. If it raises for one payment, only that payment fails and is not sent: the message is signed again without it, and the hooks of the other payments are called again with the new intent (same `req_id`, new `msg_hash`), so key what you store by `req_id`. If the hooks of a group take so long that the signed message is no longer valid, its payments fail as retryable and nothing is sent.
- Rate limits (HTTP 429) and transient errors of the blockchain provider are retried by its client (tonutils' default HTTP retry policy).

### Several processes

Pass the same `TransferCoordinator` to every process that signs from the wallet. It is a lock plus the seqno of the last sent message, per wallet address, so the next group waits for the previous one to land:

```python
class RedisCoordinator:
    def lock(self, address: str):
        return redis.lock(f"lock:{address}", timeout=120, blocking_timeout=300)

    async def load_pending(self, address: str):  # (seqno, valid_until) or None
        ...

    async def save_pending(self, address: str, seqno: int, valid_until: float) -> None:
        ...


client = FragmentClient(..., transfer_coordinator=RedisCoordinator())
```

Without one, the default coordinator covers a single process. Every coordinator call names the wallet, so one instance serves any number of wallets.

## When a purchase fails

Every error has `retryable`. `True` means nothing was paid and the purchase can be started again safely.

```python
try:
    result = await client.purchase_stars("@username", amount=500)
except SessionExpiredError:
    ...  # refresh the Fragment cookies
except UserNotFoundError:
    ...  # recipient doesn't exist on Fragment
except FragmentError as error:
    if error.retryable:
        ...  # nothing was paid; safe to retry
    else:
        ...  # something unexpected happened
```

## Surviving a crash mid-purchase

Pass an async callback to receive the signed transfer before it is sent. If the process dies between signing and returning the result, the stored `msg_hash` lets you verify the payment externally (e.g. on a block explorer or with tonapi).

```python
from pyfragment import TransferIntent


async def save(intent: TransferIntent) -> None:
    await db.save_payment(intent.req_id, intent.msg_hash, intent.comment, intent.valid_until)


client = FragmentClient(..., on_transfer_prepared=save)
```

If the callback raises, that payment is not sent (the other payments of its group still are, signed again; their callbacks run again with the new `msg_hash`, so store by `req_id`).

`TransferIntent` fields: `msg_hash`, `boc`, `destination`, `amount_nano`, `comment`, `payment_method`, `req_id`, `valid_until`.

## `confirmed`

After paying, the client reports the transfer to Fragment and waits up to `confirm_timeout` seconds (default `60`, `0` to skip waiting) for Fragment to acknowledge it. `confirmed=False` usually means Fragment was slow, but it is also what a transfer that failed on-chain looks like (for example, not enough USDT): Fragment never confirms it. **Don't retry just because `confirmed` is `False`, and don't assume it was paid either: look the transfer up on-chain by `transaction_id` (or the `Ref#…` in `comment`) first.**

Fragment reports its progress per session, not per invoice. With several purchases in flight (and always with batching), `confirmed=True` can reflect another purchase's payment. The proof that a payment went out is its transfer on-chain: look it up by the `Ref#…` in `comment`, or by `msg_hash` from `on_transfer_prepared`.

See [Result Models](../reference/models.md#confirmed).

from __future__ import annotations

import asyncio
import contextvars
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import TYPE_CHECKING, NamedTuple
from weakref import WeakKeyDictionary

from tonutils.clients.protocol import ClientProtocol
from tonutils.exceptions import ProviderResponseError

from pyfragment.constants.chain import TRANSFER_GAS_RESERVE
from pyfragment.domains.wallet.models import TransferIntent
from pyfragment.domains.wallet.transfers.coordinator import LocalTransferCoordinator
from pyfragment.domains.wallet.transfers.request import TransferRequest
from pyfragment.exceptions import InsufficientFundsError, ProviderError, TransactionError
from pyfragment.utils.transaction import signing_expiry

if TYPE_CHECKING:
    from tonutils.contracts.wallet import ExternalMessage

    from pyfragment.domains.wallet.wallet import TonWallet, TransferParams

logger = logging.getLogger(__name__)


@dataclass(eq=False)
class Entry:
    request: TransferRequest
    wallet: TonWallet
    done: asyncio.Future[TransferIntent]
    # So the caller's on_transfer_prepared hook sees its contextvars.
    context: contextvars.Context = field(default_factory=contextvars.copy_context)


class TransferQueue:
    """Sends the payments of one wallet in groups, one external message per group.

    A message has to wait for the previous one to land before it can take the next seqno, so while one group waits for
    its block the next one fills up: whatever has queued by then goes out together, up to what the wallet carries in
    one message. A lone payment is never held back to wait for company.
    """

    def __init__(self) -> None:
        self.coordinator = LocalTransferCoordinator()  # the default one is per wallet, not per client
        self._waiting: list[Entry] = []
        self._runner: asyncio.Task[None] | None = None

    async def submit(self, wallet: TonWallet, request: TransferRequest) -> TransferIntent:
        loop = asyncio.get_running_loop()
        entry = Entry(request, wallet, loop.create_future())
        self._waiting.append(entry)
        if self._runner is None or self._runner.done():
            self._runner = loop.create_task(self._run())
        return await entry.done

    async def _run(self) -> None:
        try:
            while self._prune():
                await self._serve(self._waiting[0].wallet)
        except BaseException as exc:
            # The runner is going down: nobody is left to serve the rest.
            fail(self._waiting, exc)
            self._waiting.clear()
            raise
        finally:
            self._runner = None

    def _prune(self) -> bool:
        """Drop the entries whose caller gave up; whether any entry is left."""
        self._waiting[:] = [entry for entry in self._waiting if not entry.done.cancelled()]
        return bool(self._waiting)

    async def _serve(self, wallet: TonWallet) -> None:
        """Wait for the previous message to land, then send one group; what goes wrong fails the group's callers."""
        group: list[Entry] = []
        intents: list[TransferIntent] = []
        attempted = False
        try:
            async with wallet.coordinator.lock(wallet.address):
                # Formed after the wait, so everything queued meanwhile goes together.
                seqno = await wallet.next_seqno()
                group = self._take(wallet.batch_limit)
                attempted = True
                if group:
                    # The payments' own client signs: the first submitter's may be closed.
                    group, intents = await self._send(group[0].wallet, group, seqno)
        except Exception as exc:
            if intents:
                logger.warning("Failed to release the transfer lock after sending: %s", exc)
            else:
                # A lock that fails to release must not take the next group down.
                fail(group if attempted else self._take(wallet.batch_limit), exc)
        except BaseException as exc:
            if not intents:
                fail(group, exc)
            raise
        finally:
            resolve(group, intents)

    def _take(self, limit: int) -> list[Entry]:
        """The next entries still worth sending: not cancelled, and with their invoice still open."""
        taken = [entry for entry in self._waiting[:limit] if not entry.done.cancelled()]
        del self._waiting[:limit]
        return drop_expired(taken)

    async def _send(self, wallet: TonWallet, group: list[Entry], seqno: int | None) -> tuple[list[Entry], list[TransferIntent]]:
        """Sign, announce and send ``group``; returns the entries that went out with their intents.

        A payment whose hook raises fails alone: the message is signed again without it, and the hooks of the others
        are called again with the new intent (same ``req_id``, new ``msg_hash``).
        """
        while group:
            group = await fundable(wallet, group)
            if not group:
                return [], []
            signed = await sign_group(wallet, group, seqno)
            rejected = await announce(group, signed.intents)
            if rejected:
                group = drop_expired([entry for entry in group if entry not in rejected])
            elif all(entry.done.cancelled() for entry in group):
                return [], []  # nobody waits for the outcome and nothing went out
            elif signed.valid_until <= time.time():
                # Slow hooks used up the validity: the wallet would reject it.
                fail(group, TransactionError.expired(signed.valid_until))
                return [], []
            else:
                await broadcast(await wallet.ton(), signed.external.as_hex)
                await wallet.commit_seqno(signed.params, signed.valid_until)
                return group, signed.intents
        return [], []


async def fundable(wallet: TonWallet, group: list[Entry]) -> list[Entry]:
    """The entries the wallet can pay for together; the others fail before anything is signed.

    The wallet skips, without an error, whatever its balance can't cover once the messages before it are paid, so
    this is checked first - with the balance read afresh, and the group's total, not each payment alone.
    """
    try:
        balance = int((await wallet.state()).balance)
    except Exception as exc:
        raise ProviderError.from_exception(ProviderError.WALLET_STATE_FAILED, exc) from exc
    funded: list[Entry] = []
    committed = TRANSFER_GAS_RESERVE
    for entry in group:
        needed = committed + entry.request.amount_nano
        if needed > balance:
            fail([entry], InsufficientFundsError.short(balance, needed))
        else:
            funded.append(entry)
            committed = needed
    return funded


class Signed(NamedTuple):
    params: TransferParams
    external: ExternalMessage
    intents: list[TransferIntent]
    valid_until: int


async def sign_group(wallet: TonWallet, group: list[Entry], seqno: int | None) -> Signed:
    valid_until = signing_expiry((entry.request.deadline for entry in group), time.time())
    params = await wallet.transfer_params(valid_until, seqno)
    external = await wallet.sign([entry.request.builder for entry in group], params)
    intents = [entry.request.intent(external, valid_until) for entry in group]
    logger.debug("Signed transfers (count=%d, msg_hash=%s, valid_until=%d)", len(intents), intents[0].msg_hash, valid_until)
    return Signed(params, external, intents, valid_until)


async def announce(group: list[Entry], intents: list[TransferIntent]) -> list[Entry]:
    """Run every entry's ``on_transfer_prepared`` hook; the entries whose hook raised fail with its error."""
    rejected = []
    for entry, intent in zip(group, intents, strict=True):
        hook = entry.request.on_prepared
        if hook is None:
            continue
        try:
            await asyncio.create_task(call_hook(hook, intent), context=entry.context)
        except (Exception, asyncio.CancelledError) as exc:
            current = asyncio.current_task()
            if isinstance(exc, asyncio.CancelledError) and current is not None and current.cancelling():
                raise  # the runner itself is being cancelled, not just the hook
            fail([entry], exc)
            rejected.append(entry)
    return rejected


async def call_hook(hook: Callable[[TransferIntent], Awaitable[None]], intent: TransferIntent) -> None:
    await hook(intent)


def resolve(group: list[Entry], intents: list[TransferIntent]) -> None:
    """Hand each entry its intent; ``intents`` is empty when the message never went out."""
    if not intents:
        return
    for entry, intent in zip(group, intents, strict=True):
        if entry.done.cancelled():
            logger.warning(
                "Payment sent after its caller was cancelled (msg_hash=%s, comment=%s)", intent.msg_hash, intent.comment
            )
        elif not entry.done.done():
            entry.done.set_result(intent)


def fail(group: list[Entry], exc: BaseException) -> None:
    """Settle the entries with ``exc``; a cancellation of the runner cancels its callers instead of hanging them."""
    for entry in group:
        if entry.done.done():
            continue
        if isinstance(exc, Exception):
            entry.done.set_exception(exc)
        else:
            entry.done.cancel()


def drop_expired(group: list[Entry]) -> list[Entry]:
    """The entries whose invoice is still open; the others fail as retryable."""
    kept = []
    for entry in group:
        deadline = entry.request.deadline
        if deadline is not None and deadline <= time.time():
            entry.done.set_exception(TransactionError.expired(deadline))
        else:
            kept.append(entry)
    return kept


async def broadcast(ton: ClientProtocol, boc_hex: str) -> None:
    """Send the signed message. Only a definite rejection raises: the chain decides whether it landed.

    Other send errors are logged: Fragment's confirmation API reports the outcome, and toncenter answers 500 to some
    sends that went through. Rate limits and transient errors were already retried by the tonutils client.
    """
    try:
        await ton.send_message(boc_hex)
    except ProviderResponseError as exc:
        code = exc.code
        if code is not None and 400 <= code < 500 and code != HTTPStatus.TOO_MANY_REQUESTS:
            raise ProviderError(f"Transfer rejected by provider (HTTP {code}): {exc}", status=code) from exc
        logger.warning("Failed to send transfer: %s", exc)
    except Exception as exc:
        logger.warning("Failed to send transfer: %s", exc)


# One queue per wallet and event loop, so clients sharing a wallet share groups.
_queues: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[str, TransferQueue]] = WeakKeyDictionary()


def queue_for(address: str) -> TransferQueue:
    queues = _queues.setdefault(asyncio.get_running_loop(), {})
    queue = queues.get(address)
    if queue is None:
        queue = queues[address] = TransferQueue()
    return queue

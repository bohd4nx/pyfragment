from __future__ import annotations

import asyncio
import logging
import time
from typing import TYPE_CHECKING, Any

from pyfragment.constants.fragment import CONFIRM_STATE_POLL_INTERVAL
from pyfragment.domains.payments.invoice import wallet_fields
from pyfragment.domains.payments.state import state_nonce
from pyfragment.enums import StateMode
from pyfragment.schemas import PageState, TransactionLink

if TYPE_CHECKING:
    from pyfragment.client.base import BaseClient
    from pyfragment.domains.payments.flow import PurchaseFlow

logger = logging.getLogger(__name__)


async def confirm_purchase(
    client: BaseClient,
    flow: PurchaseFlow,
    account: dict[str, Any],
    tx_boc: str,
    transaction_data: dict[str, Any],
) -> bool:
    """Report the broadcast transaction to Fragment and wait for its own confirmation.

    Mirrors what fragment.com's frontend does after a wallet sends a transaction: it posts the signed boc to the
    `confirm_method` named in the transaction payload (e.g. "confirmReq", with `confirm_params` such as
    `{"id": req_id}`), then long-polls the page's state endpoint until it reports `need_update: false`, for at most
    ``client.confirm_timeout`` seconds. The transfer is already sent by now but not necessarily on-chain (another
    sender of the wallet may have taken its seqno), so failures here are logged and only leave the purchase
    unconfirmed.
    """
    link = TransactionLink.from_response(transaction_data)
    dh = state_nonce()
    try:
        if link.confirm_method:
            body = {**wallet_fields(account), "boc": tx_boc, **link.confirm_params}
            await client.call(link.confirm_method, body, page_url=flow.page_url)
        return await wait_for_confirmation(client, flow, dh)
    except Exception as exc:
        logger.debug("Failed to confirm purchase (method=%s, dh=%s): %s", flow.state_method, dh, exc)
        return False


async def wait_for_confirmation(client: BaseClient, flow: PurchaseFlow, dh: str) -> bool:
    """Poll the page state until Fragment reports it done, or ``client.confirm_timeout`` runs out."""
    deadline = time.monotonic() + client.confirm_timeout
    mode: str = StateMode.NEW
    while time.monotonic() < deadline:
        response = await client.call(flow.state_method, flow.state_params(mode, dh), page_url=flow.page_url)
        state = PageState.from_response(response, default_mode=mode)
        mode = state.mode
        if state.is_done:
            logger.debug("Confirmed purchase (method=%s, dh=%s)", flow.state_method, dh)
            return True
        await asyncio.sleep(CONFIRM_STATE_POLL_INTERVAL)
    if client.confirm_timeout:
        logger.debug("Timed out waiting for purchase confirmation (method=%s, dh=%s)", flow.state_method, dh)
    return False

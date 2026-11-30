# Literal Types

These literals describe accepted string values for key method parameters.

## ApiProvider

```python
from pyfragment.enums import ApiProvider

ApiProvider.TONAPI    # tonconsole.com — default
ApiProvider.TONCENTER # t.me/toncenter
```

Pass as string to `FragmentClient(api_provider=...)`:

```python
FragmentClient(..., api_provider="tonapi")    # default
FragmentClient(..., api_provider="toncenter")
```

## PaymentMethod

```python
from pyfragment.enums import PaymentMethod

PaymentMethod.GRAM        # GRAM (ex TON) — default
PaymentMethod.USDT_GRAM   # USDT on GRAM (ex TON)
```

Fragment also offers USDT/USDC on other chains; the library can't sign for those, so they aren't listed.

## WalletVersion

```python
from pyfragment.enums import WalletVersion

WalletVersion.V5R1       # default
WalletVersion.V4R2
WalletVersion.HighloadV2
WalletVersion.HighloadV3R1
WalletVersion.TG         # Telegram Wallet
```

## MnemonicType

```python
from pyfragment.enums import MnemonicType

MnemonicType.TON         # default: TON wallet phrases
MnemonicType.MULTICHAIN  # BIP-39 phrases (multichain wallets, Telegram Wallet)
```

## ApiMethod

Every Fragment `/api` method the library calls (`ApiMethod.SEARCH_STARS_RECIPIENT`, `ApiMethod.INIT_BUY_STARS_REQUEST`, …). `client.call()` accepts an `ApiMethod` or any plain method name.

## ApiError

Error texts Fragment returns in the `error` field of an HTTP 200 response (`BAD_REQUEST`, `INVALID_METHOD`, `ACCESS_DENIED`, `NOT_A_USER`, `NO_USERS_FOUND`, `NO_CHANNELS_FOUND`, `ALREADY_SUBSCRIBED`, `NOT_A_CHANNEL`, `SERVER_ERROR`, `BELOW_MINIMUM`, `ABOVE_MAXIMUM_BUY`, `ABOVE_MAXIMUM_CHOOSE`, `AMOUNT_RANGE`, `INVALID_PACKAGE`, `INVOICE_EXPIRED`, `WALLET_ALREADY_LINKED`). Fragment reports failures in the body, not in the HTTP status.

## AuctionSort / AuctionFilter / MarketplaceType / GiftAttribute / GiftView

```python
from pyfragment import AuctionFilter, AuctionSort

await client.search_usernames("ton", sort=AuctionSort.PRICE_ASC, filter=AuctionFilter.SALE)
```

- `AuctionSort`: `PRICE` (default), `PRICE_DESC`, `PRICE_ASC`, `LISTED`, `ENDING`
- `AuctionFilter`: `AVAILABLE` (`""`, default), `AUCTION`, `SALE`, `SOLD`
- `MarketplaceType`: `USERNAMES`, `NUMBERS`, `GIFTS`
- `GiftAttribute`: `MODEL`, `BACKDROP`, `SYMBOL` — the trait names accepted by `search_gifts(attr=...)`
- `GiftView`: `GRID` (default, cards), `LIST` (table rows) — the layouts accepted by `search_gifts(view=...)`

## AssetType

`USERNAMES` (`1`), `NUMBERS` (`3`), `GIFTS` (`5`): the `type` of the `getAssetsList` request behind `get_my_usernames()`, `get_my_numbers()` and `get_my_gifts()`. You only need it when calling that method through `client.call()`.

## StateMode

`NEW`, `PROCESSING`, `DONE` — the `mode` of a purchase page while Fragment processes a transaction.

All enums are exported from both `pyfragment` (top-level) and `pyfragment.enums`.

## Usage notes

- Use `ApiProvider` when configuring the blockchain API provider in `FragmentClient`.
- Use `PaymentMethod` for purchase and giveaway operations.
- Use `WalletVersion` and `MnemonicType` when configuring `FragmentClient`.

**Passing unsupported values raises `ConfigurationError`.**

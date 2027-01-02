# Contributing to pyfragment

## Development setup

```bash
git clone https://github.com/bohd4nx/pyfragment.git
cd pyfragment
uv sync --extra dev
```

## Running checks

```bash
# Lint and format
uv run ruff check . --fix && uv run ruff format .

# Type check (the library, and the examples so they don't rot)
uv run mypy pyfragment $(git ls-files 'examples/*.py') --install-types --non-interactive --explicit-package-bases

# Tests
uv run pytest
```

All of them must pass before opening a PR (CI runs the same commands).

## Project structure

```
pyfragment/
  client/             — FragmentClient (client.py): BaseClient (base.py: setup, lifecycle, raw call) plus one mixin of public methods per group (purchases, marketplace, numbers, account)
  constants/          — fixed values by layer: fragment (pages, headers, cookie keys, retries, polling), chain (units, addresses, TTLs, TON Connect), limits (amount bounds)
  enums.py            — PaymentMethod, WalletVersion, MnemonicType, ApiProvider, ApiMethod, ApiError, marketplace enums
  exceptions.py       — exception hierarchy and canonical messages
  schemas.py          — typed views of Fragment's response bodies
  utils/              — input validation (validation.py), reading Fragment's error text into exceptions (errors.py), exact money arithmetic and Fragment's number formatting (money.py), TON cell helpers (ton.py), transaction payload parsing (transaction.py)
  transport/          — HTTP layer: page (API hash), api (requests, 429 retry), session (reusable transport)
  domains/            — one package per feature domain
    anonymous_numbers/— get_login_code, toggle_login_codes, terminate_sessions
    assets/           — get_my_usernames, get_my_numbers, get_my_gifts (paged through getAssetsList)
    giveaways/        — stars.py (giveaway_stars), premium.py (giveaway_premium)
    history/          — get_stars_history, get_premium_history (+ HTML row parser)
    marketplace/      — search_usernames, search_numbers, search_gifts (+ HTML parsers)
    payments/         — the shared purchase flow: run_purchase, PurchaseFlow, PaymentResult, confirmation
    purchases/        — stars.py (purchase_stars, check_stars_recipient), premium.py (purchase_premium, check_premium_recipient)
    recipients/       — recipient lookup shared by the purchase flows (Recipient model)
    wallet/           — the GRAM (ex TON) wallet: TonWallet (wallet.py), balances (balance.py)
      transfers/      — signing and sending: request (Fragment payment to TransferRequest), queue (groups payments into one
                        message), coordinator (lock and seqno shared between processes)
    base.py           — operation(), the error guard around a domain function
tests/                — pytest suite mirroring the package (tests/domains/purchases/test_stars.py tests the purchases/stars.py module)
  support/            — fake_fragment.py (a scripted Fragment API), fake_ton.py (an in-memory blockchain API that signs with real
                        wallets), signing.py (reads a signed message back), data.py (throwaway credentials), fixtures.py (loaders)
  fixtures/           — real fragment.com responses and chain data (html/, json/, chain/); see its README
examples/             — runnable usage examples (type-checked in CI, never run)
```

## Conventions

- All public async methods live on `FragmentClient` (mixins in `client/`) and call a domain function with the client.
- Where things go: public result dataclasses in each domain's `models.py`; typed views of Fragment's responses in
  `schemas.py`; enums (and sets of their members) in `enums.py`; fixed values in `constants/`; helpers in `utils/`; message
  templates on the exception classes.
- A purchase page is one `PurchaseFlow` constant (page, search, prices, state, init and link methods); a marketplace section is one `Listing`. Domain code calls through them instead of repeating methods and pages.
- Domain functions receive the client (`BaseClient`), never raw HTTP clients.
- Patch targets in tests use the module where the name is **defined**, e.g. `pyfragment.domains.wallet.wallet.make_ton_client` or `pyfragment.domains.payments.flow.process_transaction`.
- Fragment method names and error texts are enums (`ApiMethod`, `ApiError`); response bodies are read through `pyfragment.schemas`. A new Fragment call means a new `ApiMethod` member; tests use the enums, not string literals.
- Errors: raise a `FragmentError` subclass with a message template defined on the exception class; wrap a whole operation with `domains.base.operation()`. Don't log what you raise: the caller decides.
- Logs: one capitalized sentence without a trailing period, then the context as `key=value` pairs in parentheses, then `: %s` for an error (`Failed to purchase Stars (username=%s, amount=%s): %s`). Values are never quoted. Debug for the flow, warning only for something that went wrong after money was sent.
- The library is a thin wrapper: no retries besides Fragment's 429; the blockchain provider client retries by tonutils' own policy. Report failures with a `retryable` flag and let the caller decide.
- Money: amounts are exact integer units (`utils/money.py`), never floats. A transfer is signed and sent once. Its group's balance is read afresh before signing (`InsufficientFundsError` for what the wallet can't cover), but Fragment's confirmation API stays the source of truth for whether it landed.
- tonutils swallows provider failures in some calls (`wallet.refresh()` turns a bad API key into an empty wallet): use the strict helpers on `domains/wallet/wallet.py`'s `TonWallet`.
- Parser changes are checked against real markup: add or refresh a trimmed response under `tests/fixtures/` (see its README).
- Tests mirror the package: `tests/<package path>/test_<module>.py`, one class per unit, names that say the behaviour. Script Fragment's answers with the `fragment` fixture and use `fake_ton` for the chain; nothing in the suite touches the network.
- Versioning follows [CalVer](https://calver.org/): `YYYY.MINOR.MICRO`. Bump in `pyproject.toml`; tag as `vYYYY.MINOR.MICRO`.

## Pull requests

- Keep PRs focused — one feature or fix per PR.
- Update `CHANGELOG.md` under `[Unreleased]`.
- Add or update tests for any changed behaviour.

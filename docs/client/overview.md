# Client Overview

`FragmentClient` is the main API surface.

The client keeps one HTTP session and one blockchain API connection and reuses them across calls, so use it as `async with FragmentClient(...) as client:` (or call `await client.aclose()`) to release the connection when you are done.

Main async methods on `FragmentClient`:

- `purchase_stars(...)`
- `purchase_premium(...)`
- `giveaway_stars(...)`
- `giveaway_premium(...)`
- `get_wallet()`
- `get_stars_history(...)`, `get_premium_history(...)`
- `get_stars_price(...)`, `get_stars_packages()`, `get_premium_packages()`
- `check_stars_recipient(...)`, `check_premium_recipient(...)`
- `link_wallet()`, `disconnect_wallet()`
- `get_login_code(...)`
- `toggle_login_codes(...)`
- `terminate_sessions(...)`
- `search_usernames(...)`
- `search_numbers(...)`
- `search_gifts(...)`
- `get_my_usernames()`, `get_my_numbers()`, `get_my_gifts()`
- `logout()`
- `call(...)`

All methods are async and should be used inside `async with FragmentClient(...) as client:`.

## Flow map

- Stars: [Purchase](stars/purchase.md), [Giveaway](stars/giveaway.md)
- Premium: [Purchase](premium/purchase.md), [Giveaway](premium/giveaway.md)
- Marketplace: [Overview](marketplace/overview.md)
- Your account: [Assets and purchase history](assets/overview.md)
- Numbers: [Anonymous Numbers](anonymous-numbers/overview.md)
- Payments: [Payment Safety](transfers.md)
- Utility operations: [Raw API Calls](raw-call.md), [Wallet](wallet.md)

**If you are new to the library, start with Stars Purchase or Wallet read (`get_wallet`) first.**

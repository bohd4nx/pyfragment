# My Assets

Fetch items owned by the authenticated Fragment account.

## Methods

```python
await client.get_my_usernames() -> MyUsernamesResult
await client.get_my_numbers()   -> MyNumbersResult
await client.get_my_gifts()     -> MyGiftsResult
```

All three read your assets from Fragment's `/my/assets` list (`getAssetsList`), following its pages until the end, and parse the rows with the same parser as the marketplace search.

## Purchase history

```python
await client.get_stars_history(newest_first=True)   -> list[StarsHistoryEntry]
await client.get_premium_history(newest_first=True) -> list[PremiumHistoryEntry]
```

Read `/stars/history` and `/premium/history`. Each entry has `username` (`None` when Fragment shows the recipient by `name` only, e.g. a deleted account), `name`, `stars` or `months`, `gram` (`Decimal`) and `date` (`datetime`). Fragment lists at most 1000 entries per order: call with both orders to reach further back.

## Return types

Each result wraps a `list[AuctionItem]`:

- `MyUsernamesResult(items)`
- `MyNumbersResult(items)`
- `MyGiftsResult(items)`

Each `AuctionItem` is a `TypedDict` with `slug`, `name`, `status`, `price`, `date` — same as marketplace search results.

## Example

```python
usernames = await client.get_my_usernames()
numbers   = await client.get_my_numbers()
gifts     = await client.get_my_gifts()

for item in usernames.items:
    print(item["name"], item["status"])
```

## Errors

- `SessionExpiredError`: session cookies are invalid or expired (these pages require authentication)

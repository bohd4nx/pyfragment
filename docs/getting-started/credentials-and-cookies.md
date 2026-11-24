# Credentials and Cookies

This page covers the three things you need before making real requests: a blockchain API key, wallet seed, and Fragment cookies.

## API key

Generate an API key at https://tonconsole.com (tonapi, the default) or get one from [@toncenter](https://t.me/toncenter) and pass `api_provider="toncenter"`.

## Seed phrase

Use your GRAM (ex TON) wallet mnemonic: a TON wallet phrase (Tonkeeper, MyTonWallet, ...), the BIP-39 phrase of a
multichain wallet, or the phrase of your Telegram Wallet. See
[Library and Configuration](configuration.md#wallets) for the matching `wallet_version` and `mnemonic_type`.

- **Keep it private.**
- **Never log it or commit it to git.**

## Fragment cookies

You must be logged in to Fragment.

Export the Fragment cookies from your browser (developer tools → Application → Cookies → `fragment.com`) and pass them
as a dict or a JSON string. Both Telegram and your TON wallet must be connected on fragment.com when you copy them.

Required keys:

- `stel_token`
- `stel_ton_token`

Optional keys (nothing changes without them): `stel_ssid`, `stel_dt`.

## Common auth failures

- expired session cookies,
- not logged in on fragment.com,
- missing `stel_*` keys,
- stale cookies from another browser/profile.

The library reports all of these as `SessionExpiredError`: re-login on fragment.com and refresh the cookies.

## Next step

Proceed to [Quick Start](quickstart.md).

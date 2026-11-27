# Wallet Activity Reporter

A read-only EVM wallet summary tool for checking an address through any compatible JSON-RPC endpoint.

It reports native balance, confirmed outgoing transaction count (account nonce), latest block height, and whether the address currently has deployed bytecode.

## Features

- Read-only wallet inspection
- Native balance in wei and ETH units
- Confirmed outgoing transaction count via `eth_getTransactionCount`
- Contract/EOA detection with `eth_getCode`
- Latest chain block height
- Human-readable or JSON output
- No private key, seed phrase, signing, or transaction submission
- Standard-library only

Native-token balances are formatted with decimal arithmetic so Wei values retain their full integer precision; the JSON `balance_native` field is a decimal string, not a binary float.

## Requirements

- Python 3.10+

## Quick start

```bash
git clone https://github.com/SamAlpha1/WalletActivityReporter.git
cd WalletActivityReporter
python wallet_report.py --rpc https://ethereum-rpc.publicnode.com --address 0xYOUR_ADDRESS
```

Or configure the RPC endpoint in your environment:

```bash
cp .env.example .env
export RPC_URL="https://ethereum-rpc.publicnode.com"
python wallet_report.py --address 0xYOUR_ADDRESS
```

JSON output:

```bash
python wallet_report.py --rpc https://ethereum-rpc.publicnode.com --address 0xYOUR_ADDRESS --json
```

## What "transaction count" means

The JSON-RPC account nonce is the number of confirmed outgoing transactions for a normal EVM account. It is not a complete historical transaction index. Full inbound/outbound history normally requires an explorer/indexer API.

## Security

This project never asks for or reads private keys. A public wallet address and a read-only RPC endpoint are sufficient.

---

## More from SamAlpha1

Before running unfamiliar GitHub or Web3 code, scan the account and its public repositories with **[GitHub Trust Auditor](https://samalpha1.github.io/GitHubTrustAuditor/)**.

Maintained by **[SamAlpha1](https://github.com/SamAlpha1)** · Follow **[@samalpha_ on X](https://x.com/samalpha_)**

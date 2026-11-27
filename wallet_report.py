#!/usr/bin/env python3
"""Read-only EVM wallet summary reporter."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal, localcontext
import os
import re
from typing import Any
from urllib import request

ADDRESS_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")


def rpc_call(url: str, method: str, params: list[Any], timeout: float) -> Any:
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": "WalletActivityReporter/1.0"})
    with request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode())
    if "error" in body:
        raise RuntimeError(body["error"])
    return body.get("result")


def format_native_balance(balance_wei: int) -> str:
    """Format wei exactly, without float conversion or Decimal context rounding."""
    with localcontext() as context:
        context.prec = max(50, len(str(abs(balance_wei))) + 1)
        return format(Decimal(balance_wei) / Decimal(10**18), "f")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Report basic read-only EVM wallet activity.")
    parser.add_argument("--rpc", default=os.getenv("RPC_URL"), help="EVM JSON-RPC URL or set RPC_URL.")
    parser.add_argument("--address", required=True, help="Public EVM wallet address.")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.rpc:
        raise SystemExit("Provide --rpc or set RPC_URL.")
    if not ADDRESS_RE.fullmatch(args.address):
        raise SystemExit("Invalid EVM address. Expected 0x followed by 40 hex characters.")

    balance_wei = int(rpc_call(args.rpc, "eth_getBalance", [args.address, "latest"], args.timeout), 16)
    tx_count = int(rpc_call(args.rpc, "eth_getTransactionCount", [args.address, "latest"], args.timeout), 16)
    code = rpc_call(args.rpc, "eth_getCode", [args.address, "latest"], args.timeout) or "0x"
    latest_block = int(rpc_call(args.rpc, "eth_blockNumber", [], args.timeout), 16)
    chain_id = int(rpc_call(args.rpc, "eth_chainId", [], args.timeout), 16)

    report = {
        "address": args.address,
        "chain_id": chain_id,
        "latest_block": latest_block,
        "balance_wei": balance_wei,
        "balance_native": format_native_balance(balance_wei),
        "confirmed_outgoing_transaction_count": tx_count,
        "address_type": "contract" if code not in ("0x", "0x0", "") else "eoa_or_empty",
        "bytecode_bytes": max(0, (len(code) - 2) // 2),
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Address: {report['address']}")
        print(f"Chain ID: {report['chain_id']}")
        print(f"Latest block: {report['latest_block']}")
        print(f"Balance: {report['balance_native']} native")
        print(f"Confirmed outgoing tx count: {report['confirmed_outgoing_transaction_count']}")
        print(f"Type: {report['address_type']}")
        print(f"Bytecode: {report['bytecode_bytes']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

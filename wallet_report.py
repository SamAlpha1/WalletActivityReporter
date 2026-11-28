#!/usr/bin/env python3
"""Read-only EVM wallet summary reporter."""

from __future__ import annotations

import argparse
import json
import math
from decimal import Decimal, localcontext
import os
import re
from typing import Any
from urllib import parse, request

MAX_RESPONSE_BYTES = 1_048_576

ADDRESS_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")


def rpc_call(url: str, method: str, params: list[Any], timeout: float) -> Any:
    if not isinstance(url, str) or not url or any(char.isspace() for char in url):
        raise ValueError("RPC URL must not be empty or contain whitespace")
    try:
        parsed_url = parse.urlsplit(url)
    except ValueError as exc:
        raise ValueError("RPC URL is malformed") from exc
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.hostname:
        raise ValueError("RPC URL must be an absolute HTTP(S) URL with a hostname")
    if parsed_url.username is not None or parsed_url.password is not None:
        raise ValueError("RPC URL must not embed credentials")
    if parsed_url.fragment:
        raise ValueError("RPC URL must not contain a fragment")
    try:
        port = parsed_url.port
    except ValueError as exc:
        raise ValueError("RPC URL contains an invalid port or host") from exc
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("RPC URL port must be between 1 and 65535")
    if any(char.isspace() for char in parsed_url.netloc):
        raise ValueError("RPC URL host must not contain whitespace")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a finite positive number")
    if not isinstance(method, str) or not method or not isinstance(params, list):
        raise ValueError("JSON-RPC method and params are invalid")
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": "WalletActivityReporter/1.0"})
    with request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(MAX_RESPONSE_BYTES + 1)
    if len(raw) > MAX_RESPONSE_BYTES:
        raise RuntimeError("RPC response exceeds the 1 MiB safety limit")
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("RPC endpoint returned invalid JSON") from exc
    if (
        not isinstance(body, dict)
        or body.get("jsonrpc") != "2.0"
        or type(body.get("id")) is not int
        or body.get("id") != 1
    ):
        raise RuntimeError("Invalid JSON-RPC response envelope")
    if body.get("error") is not None:
        error = body["error"]
        if not isinstance(error, dict) or isinstance(error.get("code"), bool) or not isinstance(error.get("code"), int) or not isinstance(error.get("message"), str):
            raise RuntimeError("Invalid JSON-RPC error object")
        safe_message = " ".join(error["message"].split())[:512] or "unspecified RPC error"
        raise RuntimeError(f"JSON-RPC error {error['code']}: {safe_message}")
    if "result" not in body:
        raise RuntimeError("JSON-RPC response is missing result")
    return body["result"]


def parse_quantity(value: Any, field: str) -> int:
    """Parse a JSON-RPC QUANTITY without accepting malformed or negative values."""
    if not isinstance(value, str) or not re.fullmatch(r"0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)", value):
        raise ValueError(f"{field} must be a valid 0x-prefixed JSON-RPC quantity")
    return int(value, 16)


def bytecode_length(value: Any) -> int:
    """Validate eth_getCode output and return its byte length."""
    if not isinstance(value, str) or not value.startswith("0x"):
        raise ValueError("eth_getCode must return a 0x-prefixed hex string")
    raw = value[2:]
    if len(raw) % 2 or not re.fullmatch(r"[0-9a-fA-F]*", raw):
        raise ValueError("eth_getCode returned malformed bytecode")
    return len(raw) // 2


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

    if args.timeout <= 0 or not math.isfinite(args.timeout):
        raise SystemExit("--timeout must be a finite number greater than zero.")

    balance_wei = parse_quantity(rpc_call(args.rpc, "eth_getBalance", [args.address, "latest"], args.timeout), "balance")
    tx_count = parse_quantity(rpc_call(args.rpc, "eth_getTransactionCount", [args.address, "latest"], args.timeout), "transaction count")
    code = rpc_call(args.rpc, "eth_getCode", [args.address, "latest"], args.timeout)
    code_size = bytecode_length(code)
    latest_block = parse_quantity(rpc_call(args.rpc, "eth_blockNumber", [], args.timeout), "block number")
    chain_id = parse_quantity(rpc_call(args.rpc, "eth_chainId", [], args.timeout), "chain ID")

    report = {
        "address": args.address,
        "chain_id": chain_id,
        "latest_block": latest_block,
        "balance_wei": balance_wei,
        "balance_native": format_native_balance(balance_wei),
        "confirmed_outgoing_transaction_count": tx_count,
        "address_type": "contract" if code_size else "eoa_or_empty",
        "bytecode_bytes": code_size,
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

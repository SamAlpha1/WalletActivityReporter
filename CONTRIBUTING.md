# Contributing

WalletActivityReporter is a read-only wallet and chain reporting utility.

## Safety and correctness

- Keep all chain interactions read-only. Do not introduce signing, transaction submission, or private-key input.
- Validate addresses and JSON-RPC responses before using returned values.
- Preserve exact integer precision for wei and other base-unit values; use decimal-safe conversions.
- Never log credentials or expose RPC URL paths, query parameters, or fragments that may contain tokens.
- Add regression tests for malformed envelopes, invalid quantities, URL edge cases, provider errors, and precision boundaries.
- Keep tests deterministic and independent of live RPC endpoints.

## Local validation

Run the full test suite and Python syntax checks before submitting. Include the exact commands and results in the pull request. Update README examples when CLI behavior changes.

## Pull requests and security

Describe the issue, expected behavior, tests, and known limitations. Never commit API tokens, private keys, seed phrases, or real wallet data. Use [SECURITY.md](SECURITY.md) for sensitive vulnerability reports rather than public issues.

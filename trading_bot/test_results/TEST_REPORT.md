# Test Execution Report

Date: 2026-03-18
Project: trading_bot

## Command Used

```powershell
python -m pytest --junitxml=test_results/junit_results.xml | Tee-Object -FilePath test_results/pytest_console_output.txt
```

## Result Summary

- Total tests collected: 31
- Passed: 31
- Failed: 0
- Execution time: ~0.38s
- Final status: SUCCESS

## Detailed Artifacts

- Console output (verbose): `test_results/pytest_console_output.txt`
- JUnit XML result: `test_results/junit_results.xml`
- Detailed debug log file: `test_results/pytest_detailed.log`

## Coverage of Test Files

- `tests/test_validators.py`
  - symbol, side, order type, quantity, and price validation
- `tests/test_orders.py`
  - average price extraction and normalized order response shape
- `tests/test_client.py`
  - signed request behavior, API errors, network errors, and LIMIT order parameters
- `tests/test_cli.py`
  - request parsing, credential checks, and CLI exit codes for API/network failures

## Notes

- Tests are isolated and do not require live Binance calls.
- Mocking is used for HTTP and order-placement paths to make results deterministic.

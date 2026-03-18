# Simplified Trading Bot - Binance Futures Testnet

A small Python CLI app to place **MARKET** and **LIMIT** orders on Binance USDT-M Futures Testnet.

## Features

- Places MARKET and LIMIT orders on Binance Futures Testnet
- Supports both sides: BUY and SELL
- CLI input via argparse with validation and user-friendly errors
- Clean structure with separate API client and CLI layers
- Logging for API requests, responses, and errors to file
- Handles validation errors, API errors, and network failures

## Project Structure

```text
trading_bot/
  bot/
    __init__.py
    client.py
    exceptions.py
    logging_config.py
    orders.py
    validators.py
  cli.py
  requirements.txt
  README.md
  .env.example
  sample_logs/
    market_order.log
    limit_order.log
```

## Setup

1. Create and activate a Binance Futures Testnet account.
2. Generate API credentials from testnet.
3. Clone this repository and open the `trading_bot` folder.
4. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

5. Set credentials as environment variables:

```powershell
$env:BINANCE_API_KEY="your_key"
$env:BINANCE_API_SECRET="your_secret"
```

Base URL used by default:

```text
https://testnet.binancefuture.com
```

## Usage

Run from project root (`trading_bot`).

### Enhanced CLI UX (Interactive Mode)

Launch guided menus/prompts with validation messages:

```bash
python cli.py --interactive
```

You can also pre-fill some values and prompt for the rest:

```bash
python cli.py --interactive --symbol BTCUSDT --side BUY
```

### MARKET order example

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### LIMIT order example

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000
```

### With explicit credentials in command

```bash
python cli.py --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01 --api-key YOUR_KEY --api-secret YOUR_SECRET
```

## CLI Arguments

- `--symbol` (required): pair symbol, e.g. `BTCUSDT`
- `--side` (required): `BUY` or `SELL`
- `--type` (required): `MARKET` or `LIMIT`
- `--quantity` (required): positive numeric quantity
- `--price` (required only for LIMIT): positive numeric price
- `--api-key`: optional if `BINANCE_API_KEY` env var is set
- `--api-secret`: optional if `BINANCE_API_SECRET` env var is set
- `--base-url`: defaults to `https://testnet.binancefuture.com`
- `--log-file`: defaults to `logs/trading_bot.log`

In interactive mode, missing values are requested through prompts and validated with clear error messages.

## Lightweight UI (Optional)

A simple desktop UI is included for quick manual order placement.

Run:

```bash
python ui.py
```

UI log file:

```text
logs/ui.log
```

## Output

The app prints:

- order request summary
- order response details (`orderId`, `status`, `executedQty`, `avgPrice` if available)
- final success/failure message

## Logging

Default log file:

```text
logs/trading_bot.log
```

Logs include:

- API request metadata
- API response payloads
- exceptions and stack traces for failures

## Included Sample Logs

- `sample_logs/market_order.log`
- `sample_logs/limit_order.log`

These show the expected log format for one MARKET and one LIMIT order run.

## Tests

The project includes a detailed test suite for validators, order normalization, client behavior, and CLI error paths.

Run tests:

```bash
pytest
```

Generate explicit result artifacts:

```bash
pytest --junitxml=test_results/junit_results.xml | Tee-Object -FilePath test_results/pytest_console_output.txt
```

Detailed test logs are written to:

```text
test_results/pytest_detailed.log
```

## Assumptions

- Testnet API key has Futures permissions enabled.
- Quantity/price precision and min constraints are assumed to be valid for the chosen symbol.
- `avgPrice` may not be immediately available for open LIMIT orders.

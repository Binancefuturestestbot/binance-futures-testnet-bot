"""
cli.py — Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 50000
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 48000
"""

import argparse
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import get_logger, setup_logging
from bot.orders import (
    place_market_order,
    place_limit_order,
    place_stop_market_order,
    cancel_order,
    format_order_result,
)
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

setup_logging()
logger = get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet — simple order placer",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--symbol",     required=True,  help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side",       default=None,   help="BUY or SELL (required to place an order)")
    parser.add_argument("--type",       default=None,   dest="order_type",
                        help="MARKET | LIMIT | STOP_MARKET (required to place an order)")
    parser.add_argument("--quantity",   default=None,   help="Order quantity (required to place an order)")
    parser.add_argument("--price",      default=None,   help="Limit price (required for LIMIT)")
    parser.add_argument("--stop-price", default=None,   dest="stop_price",
                        help="Stop price (required for STOP_MARKET)")
    parser.add_argument("--cancel",     default=None,   dest="cancel_order_id",
                        help="Cancel an open order by orderId (use with --symbol)")
    parser.add_argument("--api-key",    default=None,
                        help="Binance API key (or set BINANCE_API_KEY env var)")
    parser.add_argument("--api-secret", default=None,
                        help="Binance API secret (or set BINANCE_API_SECRET env var)")
    return parser


def resolve_credentials(args) -> tuple[str, str]:
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        print("ERROR: API key and secret are required.\n"
              "  Pass --api-key / --api-secret  OR  set environment variables:\n"
              "    BINANCE_API_KEY\n"
              "    BINANCE_API_SECRET")
        sys.exit(1)
    return api_key, api_secret


def main():
    parser = build_parser()
    args = parser.parse_args()

    # ── Cancel branch ────────────────────────────────────────────────
    if args.cancel_order_id is not None:
        try:
            symbol = validate_symbol(args.symbol)
            order_id = int(args.cancel_order_id)
        except (ValueError, TypeError) as exc:
            logger.error("Validation error: %s", exc)
            print(f"\nValidation error: {exc}\n")
            sys.exit(1)

        api_key, api_secret = resolve_credentials(args)
        client = BinanceClient(api_key, api_secret)
        if not client.ping():
            print("ERROR: Could not reach Binance Futures Testnet. Check your connection.")
            sys.exit(1)

        print("\n" + "═" * 48)
        print("  CANCEL REQUEST")
        print("═" * 48)
        print(f"  Symbol   : {symbol}")
        print(f"  Order ID : {order_id}")
        print("═" * 48 + "\n")

        try:
            response = cancel_order(client, symbol, order_id)
        except BinanceAPIError as exc:
            logger.error("Cancel failed — API error %s: %s", exc.code, exc.msg)
            print(f"\n✗  Cancel FAILED — API error [{exc.code}]: {exc.msg}\n")
            sys.exit(1)
        except Exception as exc:
            logger.exception("Unexpected error while cancelling order")
            print(f"\n✗  Unexpected error: {exc}\n")
            sys.exit(1)

        print(format_order_result(response))
        print("✓  Order cancelled successfully!\n")
        logger.info("Order cancelled | orderId=%s status=%s",
                    response.get("orderId"), response.get("status"))
        return

    # ── Validate inputs (placement branch) ───────────────────────────
    missing = [n for n, v in (("--side", args.side),
                              ("--type", args.order_type),
                              ("--quantity", args.quantity)) if v is None]
    if missing:
        print(f"ERROR: missing required argument(s) for placing an order: {', '.join(missing)}")
        parser.print_help()
        sys.exit(1)

    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity   = validate_quantity(args.quantity)
        price      = validate_price(args.price)
        stop_price = validate_stop_price(args.stop_price)
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\nValidation error: {exc}\n")
        parser.print_help()
        sys.exit(1)

    # ── Extra cross-field validation ─────────────────────────────────
    if order_type == "LIMIT" and price is None:
        print("ERROR: --price is required for LIMIT orders.")
        sys.exit(1)
    if order_type == "STOP_MARKET" and stop_price is None:
        print("ERROR: --stop-price is required for STOP_MARKET orders.")
        sys.exit(1)

    # ── Print request summary ────────────────────────────────────────
    print("\n" + "═" * 48)
    print("  ORDER REQUEST SUMMARY")
    print("═" * 48)
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price:
        print(f"  Price      : {price}")
    if stop_price:
        print(f"  Stop Price : {stop_price}")
    print("═" * 48 + "\n")

    logger.info(
        "Order request | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )

    # ── Build client & place order ───────────────────────────────────
    api_key, api_secret = resolve_credentials(args)
    client = BinanceClient(api_key, api_secret)

    if not client.ping():
        print("ERROR: Could not reach Binance Futures Testnet. Check your connection.")
        sys.exit(1)

    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price)
        elif order_type == "STOP_MARKET":
            response = place_stop_market_order(client, symbol, side, quantity, stop_price)
        else:
            print(f"ERROR: Unhandled order type '{order_type}'.")
            sys.exit(1)

    except BinanceAPIError as exc:
        logger.error("Order failed — API error %s: %s", exc.code, exc.msg)
        print(f"\n✗  Order FAILED — API error [{exc.code}]: {exc.msg}\n")
        sys.exit(1)
    except Exception as exc:
        logger.exception("Unexpected error while placing order")
        print(f"\n✗  Unexpected error: {exc}\n")
        sys.exit(1)

    # ── Print result ─────────────────────────────────────────────────
    print(format_order_result(response))
    print("✓  Order placed successfully!\n")
    logger.info("Order placed successfully | orderId=%s", response.get("orderId"))


if __name__ == "__main__":
    main()

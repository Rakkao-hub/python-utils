"""
cli.py — Argparse helper for security tools

Provides a pre-wired ArgumentParser with common flags used across all
Cyber Security projects (target, port, output, verbosity, timeout).

Usage:
    from cli import build_parser, parse_args

    # Option 1 — Quick parse with defaults
    args = parse_args(description="Port Scanner v1")
    print(args.target, args.ports, args.output)

    # Option 2 — Extend the base parser
    parser = build_parser("Network Mapper")
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args()

    # Option 3 — use the decorator on your main()
    @cli_main(description="Recon Toolkit", require_target=True)
    def main(args):
        run_scan(args.target, args.ports)
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Callable, Optional


# ── Pre-defined argument groups ────────────────────────────────────────────────

def _add_target_args(parser: argparse.ArgumentParser) -> None:
    """Target specification flags."""
    group = parser.add_argument_group("Target")
    group.add_argument(
        "-t", "--target",
        metavar="HOST/IP",
        help="Target host, IP address, or CIDR range (e.g. 192.168.1.0/24)",
    )
    group.add_argument(
        "-p", "--ports",
        metavar="PORTS",
        default="1-1024",
        help="Port range or list to scan, e.g. '22,80,443' or '1-1024' (default: 1-1024)",
    )
    group.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        metavar="SEC",
        help="Per-connection timeout in seconds (default: 2.0)",
    )


def _add_output_args(parser: argparse.ArgumentParser) -> None:
    """Output / reporting flags."""
    group = parser.add_argument_group("Output")
    group.add_argument(
        "-o", "--output",
        metavar="FILE",
        help="Save results to file (format inferred from extension: .txt / .json / .csv)",
    )
    group.add_argument(
        "-v", "--verbose",
        action="count",
        default=0,
        help="Increase verbosity (-v = INFO, -vv = DEBUG)",
    )
    group.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress all output except results",
    )


def _add_auth_args(parser: argparse.ArgumentParser) -> None:
    """Optional authentication flags (for web scanners, etc.)."""
    group = parser.add_argument_group("Auth")
    group.add_argument("--username", "-u", metavar="USER", help="Username for authentication")
    group.add_argument("--password", "-P", metavar="PASS", help="Password for authentication")
    group.add_argument(
        "--cookie",
        metavar="COOKIE",
        help="Session cookie header value (e.g. 'PHPSESSID=abc123')",
    )


# ── Builder ────────────────────────────────────────────────────────────────────

def build_parser(
    description: str = "Security Tool",
    *,
    with_target: bool = True,
    with_output: bool = True,
    with_auth: bool = False,
    epilog: Optional[str] = None,
) -> argparse.ArgumentParser:
    """
    Build and return a pre-configured ArgumentParser.

    Args:
        description: Short description shown in --help.
        with_target: Include target / port / timeout flags (default True).
        with_output: Include output / verbosity flags (default True).
        with_auth:   Include username / password / cookie flags (default False).
        epilog:      Additional text shown at bottom of --help.

    Returns:
        argparse.ArgumentParser ready to call .parse_args() on.

    Example:
        parser = build_parser("Web Vuln Scanner", with_auth=True)
        parser.add_argument("--depth", type=int, default=3)
        args = parser.parse_args()
    """
    parser = argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=epilog or (
            "Examples:\n"
            f"  python {Path(sys.argv[0]).name} -t 192.168.1.1 -p 22,80,443\n"
            f"  python {Path(sys.argv[0]).name} -t 10.0.0.0/24 -o results.json -vv\n\n"
            "⚠  For ethical use only: DVWA, HackTheBox, TryHackMe, or local lab."
        ),
    )

    if with_target:
        _add_target_args(parser)
    if with_output:
        _add_output_args(parser)
    if with_auth:
        _add_auth_args(parser)

    return parser


def parse_args(
    description: str = "Security Tool",
    require_target: bool = False,
    **kwargs,
) -> argparse.Namespace:
    """
    Build parser and parse sys.argv in one call.

    Args:
        description:    Short description for --help.
        require_target: If True, exit with error when --target is missing.
        **kwargs:       Forwarded to build_parser (with_auth, with_output, etc.).

    Returns:
        Parsed argparse.Namespace.

    Example:
        args = parse_args("Port Scanner", require_target=True)
        log_level = ["WARNING", "INFO", "DEBUG"][min(args.verbose, 2)]
    """
    parser = build_parser(description, **kwargs)
    args = parser.parse_args()

    if require_target and not args.target:
        parser.error("--target / -t is required")

    return args


# ── Decorator ──────────────────────────────────────────────────────────────────

def cli_main(
    description: str = "Security Tool",
    require_target: bool = False,
    **kwargs,
) -> Callable:
    """
    Decorator that wires argument parsing to your main() function.

    Example:
        @cli_main(description="Recon Toolkit", require_target=True)
        def main(args):
            run_scan(args.target, args.ports)

        # Then just call: python script.py -t 192.168.1.1
    """
    def decorator(func: Callable) -> Callable:
        def wrapper():
            args = parse_args(description, require_target=require_target, **kwargs)
            return func(args)
        return wrapper
    return decorator


# ── Utilities ──────────────────────────────────────────────────────────────────

def verbosity_to_level(verbose: int) -> str:
    """
    Convert -v / -vv count to logging level string.

    Args:
        verbose: Count of -v flags (0, 1, or 2+).

    Returns:
        "WARNING", "INFO", or "DEBUG"

    Example:
        level = verbosity_to_level(args.verbose)
        log = get_logger(__name__, level=level)
    """
    return ["WARNING", "INFO", "DEBUG"][min(verbose, 2)]


def parse_ports(port_str: str) -> list[int]:
    """
    Parse a port string into a sorted list of port numbers.

    Supports comma-separated values and ranges with hyphen.

    Args:
        port_str: Port specification, e.g. "22,80,443" or "1-1024" or "22,80,8000-8080"

    Returns:
        Sorted list of unique port numbers.

    Raises:
        ValueError: If ports are out of range or format is invalid.

    Example:
        ports = parse_ports("22,80,8000-8080")
        # → [22, 80, 8000, 8001, ..., 8080]
    """
    ports = set()
    for part in port_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            ports.update(range(int(start), int(end) + 1))
        else:
            ports.add(int(part))

    invalid = [p for p in ports if not (1 <= p <= 65535)]
    if invalid:
        raise ValueError(f"Ports out of range (1-65535): {invalid}")

    return sorted(ports)


# ── Demo ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = build_parser("cli.py demo — Shared CLI Helper", with_auth=True)
    args = parser.parse_args(["--target", "192.168.1.1", "-p", "22,80,8000-8005", "-vv"])

    print(f"Target  : {args.target}")
    print(f"Ports   : {parse_ports(args.ports)}")
    print(f"Timeout : {args.timeout}s")
    print(f"Verbose : {args.verbose} → level={verbosity_to_level(args.verbose)}")
    print(f"Output  : {args.output or '(stdout)'}")

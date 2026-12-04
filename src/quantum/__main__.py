"""Linha de comandos.

python -m quantum run            pipeline completo (gera dados se não existirem)
python -m quantum run --fresh    gera dados novos antes de correr
"""

from __future__ import annotations

import argparse
import logging

from quantum import pipeline
from quantum.config import data_paths


def main() -> None:
    parser = argparse.ArgumentParser(prog="quantum")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Corre o pipeline completo")
    run.add_argument("--fresh", action="store_true", help="Gera dados de origem novos")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    if args.command == "run":
        pipeline.run(data_paths(), regenerate=args.fresh)


if __name__ == "__main__":
    main()

import argparse

from app.bootstrap import run
from app.observability.logging_config import setup_logging


def main() -> None:
    parser = argparse.ArgumentParser(description="KubePilot Kubernetes 运维 Agent")
    parser.add_argument("--debug", action="store_true", help="开启 DEBUG 日志")
    args = parser.parse_args()

    setup_logging(debug=args.debug)
    run()


if __name__ == "__main__":
    main()

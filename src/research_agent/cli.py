import argparse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="research-agent", description="Weekly Watch agent (stub until the run command lands)."
    )
    parser.parse_args(argv)
    return 0

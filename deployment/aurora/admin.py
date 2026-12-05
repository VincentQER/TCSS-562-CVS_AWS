"""Explicit administrator-only initialization and infrastructure lifecycle entry point."""
from deploy import cli

if __name__ == "__main__":
    cli(admin=True)

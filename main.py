"""Entry point for Memory Match Pro."""

from src.core.app import GameApp


def main() -> None:
    """Create and run the Memory Match Pro desktop application."""
    app = GameApp()
    app.run()


if __name__ == "__main__":
    main()

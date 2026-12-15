#!/usr/bin/env python3
"""
Astra AI Voice Assistant
========================
Entry point for CLI and GUI interfaces.
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.core.assistant import VoiceAssistant
from src.ui.cli import run_cli


def main():
    parser = argparse.ArgumentParser(
        description="Astra Voice Assistant - Intelligent Python voice assistant with NLP, APIs, and custom commands."
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch modern Desktop Graphical User Interface (Tkinter)."
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Launch interactive Command Line Interface (CLI)."
    )
    parser.add_argument(
        "--text-only", "-t",
        action="store_true",
        help="Force Text Input mode instead of capturing microphone voice."
    )
    parser.add_argument(
        "--command", "-c",
        type=str,
        help="Execute a single command directly and exit (useful for automated testing and scripting)."
    )

    args = parser.parse_args()

    # Initialize Voice Assistant core
    assistant = VoiceAssistant()

    # If single command mode is specified
    if args.command:
        print(f"\n[Command Mode] Executing: '{args.command}'")
        response = assistant.process_command(args.command)
        print(f"\nResponse: {response}")
        return

    # If GUI mode is requested
    if args.gui:
        try:
            from src.ui.gui import launch_gui
            launch_gui(assistant)
            return
        except Exception as e:
            print(f"[Warning] GUI launch failed ({e}). Falling back to CLI mode.")

    # Default to CLI mode
    default_mode = "text" if args.text_only else "voice"
    run_cli(assistant, default_mode=default_mode)


if __name__ == "__main__":
    main()

import json
import subprocess
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class CustomCommandSkill:
    """
    Allows users to execute and add custom voice commands stored in custom_commands.json.
    Supports actions: text_response, open_url, open_app, and run_command.
    """

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.commands: List[Dict[str, str]] = []
        self.load_commands()

    def load_commands(self):
        """Loads custom commands from json file."""
        if self.file_path.exists():
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.commands = data.get("commands", [])
            except Exception as e:
                print(f"[Warning] Failed to load custom commands from {self.file_path}: {e}")
                self.commands = []
        else:
            self.commands = []

    def save_commands(self):
        """Persists custom commands back to json file."""
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump({"commands": self.commands}, f, indent=2)
        except Exception as e:
            print(f"[Error] Failed to save custom commands: {e}")

    def find_match(self, user_text: str) -> Optional[Dict[str, str]]:
        """Checks if user_text matches any registered custom command trigger."""
        cleaned = user_text.lower().strip()
        for cmd in self.commands:
            trigger = cmd.get("trigger", "").lower().strip()
            if trigger and (trigger == cleaned or trigger in cleaned):
                return cmd
        return None

    def execute(self, cmd: Dict[str, str]) -> Tuple[bool, str]:
        """
        Executes the matched custom command according to its action type.
        Returns (success, response_message).
        """
        action = cmd.get("action", "text_response")
        target = cmd.get("target", "")
        response = cmd.get("response", "Custom command executed.")

        try:
            if action == "text_response":
                return True, response

            elif action == "open_url":
                if target:
                    webbrowser.open_new_tab(target)
                return True, response

            elif action == "open_app":
                if target:
                    subprocess.Popen(target, shell=True)
                return True, response

            elif action == "run_command":
                if target:
                    subprocess.Popen(target, shell=True)
                return True, response

            else:
                return False, f"Unknown action type: {action}"

        except Exception as e:
            return False, f"Failed to execute command '{cmd.get('trigger')}': {e}"

    def add_command(self, trigger: str, action: str, target: str, response: str) -> Tuple[bool, str]:
        """
        Adds a new custom command and writes it to custom_commands.json.
        """
        trigger = trigger.lower().strip()
        if not trigger:
            return False, "Command trigger phrase cannot be empty."

        valid_actions = ["text_response", "open_url", "open_app", "run_command"]
        if action not in valid_actions:
            action = "text_response"

        # Check for duplicate and update if existing
        for cmd in self.commands:
            if cmd.get("trigger", "").lower() == trigger:
                cmd["action"] = action
                cmd["target"] = target
                cmd["response"] = response
                self.save_commands()
                return True, f"Updated existing custom command for '{trigger}'."

        new_cmd = {
            "trigger": trigger,
            "action": action,
            "target": target,
            "response": response
        }
        self.commands.append(new_cmd)
        self.save_commands()
        return True, f"Successfully created new custom command for '{trigger}'."

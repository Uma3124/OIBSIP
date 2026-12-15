import sys
import time
from ..core.assistant import VoiceAssistant


def print_banner(assistant: VoiceAssistant):
    mic_status = "Available (Ready)" if assistant.recognizer.is_microphone_available() else "Not Found (Use Text Mode)"
    tts_status = "Ready (pyttsx3)" if assistant.tts.is_available else "Visual/Console"
    email_mode = "Simulation (Dummy Account)" if assistant.email.simulation_mode else "Live SMTP"

    banner = f"""
======================================================================
     _     ____  _____ ____     _        __      ______  _____ ____  
    / \\   / ___||_   _|  _ \\   / \\       \\ \\    / / __ \\|_   _/ ___| 
   / _ \\  \\___ \\  | | | |_) | / _ \\  _____\\ \\  / / |  | | | || |     
  / ___ \\  ___) | | | |  _ < / ___ \\|_____\\ \\/ /| |  | | | || |___  
 /_/   \\_\\|____/  |_| |_| \\_\\_/   \\_\\      \\__/  \\____/  |_| \\____| 
                                                                     
                  Python AI Voice Assistant v1.0
======================================================================
 Assistant Name : {assistant.assistant_name}
 Microphone     : {mic_status}
 Text-to-Speech : {tts_status}
 Email Mode     : {email_mode}
 Default City   : {assistant.weather.default_city}
 Custom Commands: {len(assistant.custom_commands.commands)} loaded
======================================================================
 Quick Controls:
   - Type or speak your command (e.g. 'hello', 'what time is it')
   - [V] Switch to Microphone Voice Mode
   - [T] Switch to Interactive Text Mode
   - [H] Show Help and Supported Features
   - [Q] Quit / Exit
======================================================================
"""
    print(banner)


def run_cli(assistant: VoiceAssistant, default_mode: str = "voice"):
    """Runs the interactive command line interface."""
    print_banner(assistant)

    # Initial Greeting
    assistant.speak(f"Hello! I am {assistant.assistant_name}, your voice assistant. Ready for your command.")

    # Determine input mode
    current_mode = default_mode
    if not assistant.recognizer.is_microphone_available() and current_mode == "voice":
        print("💡 [Notice] No microphone detected. Automatically defaulting to Text Input Mode.")
        current_mode = "text"

    while assistant.is_running:
        try:
            if current_mode == "voice":
                print("\n[Voice Mode] Press Enter to speak (or type 't' for text mode, 'q' to quit): ", end="")
                user_choice = input().strip().lower()

                if user_choice in ("t", "text"):
                    current_mode = "text"
                    print("Switched to [Text Mode].")
                    continue
                elif user_choice in ("q", "quit", "exit"):
                    assistant.process_command("exit")
                    break
                elif user_choice in ("h", "help"):
                    assistant.process_command("help")
                    continue
                elif user_choice:
                    # If user typed an actual command directly while in voice prompt, process it!
                    assistant.process_command(user_choice)
                    continue

                # Voice capture
                assistant.listen_and_respond()

            else:  # Text Mode
                print("\n[Text Mode] Enter your command (or 'v' for voice mode, 'q' to quit):")
                user_input = input("You > ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ("v", "voice"):
                    if assistant.recognizer.is_microphone_available():
                        current_mode = "voice"
                        print("Switched to [Voice Mode].")
                    else:
                        print("Cannot switch to Voice Mode: No microphone detected on this system.")
                    continue

                if user_input.lower() in ("q", "quit", "exit"):
                    assistant.process_command("exit")
                    break

                if user_input.lower() in ("h", "help"):
                    assistant.process_command("help")
                    continue

                # Process text command
                assistant.process_command(user_input)

        except KeyboardInterrupt:
            print("\nInterrupted by user. Exiting...")
            assistant.process_command("exit")
            break
        except Exception as e:
            print(f"[Error] An unexpected error occurred: {e}")

    print("\nThank you for using Astra Voice Assistant. Goodbye!")

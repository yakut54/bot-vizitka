from difflib import SequenceMatcher

OWNER_COMMANDS = ["/admin", "/set", "/price", "/leads", "/lead_done"]
CLIENT_COMMANDS = ["/start", "/help", "/id"]


def suggest(command: str, commands: list[str]) -> str | None:
    best = max(commands, key=lambda item: SequenceMatcher(None, command, item).ratio())
    if SequenceMatcher(None, command, best).ratio() >= 0.7:
        return best
    return None


def unknown_text(command: str, commands: list[str]) -> str:
    text = f"Неизвестная команда: {command}\n\nДоступно: {', '.join(commands)}"
    hint = suggest(command, commands)
    if hint:
        text += f"\nВозможно, вы имели в виду {hint}?"
    return text

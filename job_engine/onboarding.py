"""Interactive, resumable setup for a local job search profile.

The profile contains search preferences and references to evidence, never account
credentials. Each accepted answer is saved immediately so an interrupted session
can be resumed without repeating earlier work.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qsl, urlsplit


InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]

_SECRET_RE = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    r"\b(?:api[_ -]?key|access[_ -]?token|client[_ -]?secret|password|passwd|"
    r"authorization)\s*[:=]\s*\S+|"
    r"\bbearer\s+[A-Za-z0-9._~+/-]{12,}",
    re.IGNORECASE,
)
_SECRET_QUERY_KEYS = {"api_key", "apikey", "token", "access_token", "password", "secret"}


def _contains_secret(value: str) -> bool:
    if _SECRET_RE.search(value):
        return True
    for word in re.split(r"[\s,]+", value):
        if not word.startswith(("https://", "http://")):
            continue
        parsed = urlsplit(word)
        if parsed.username or parsed.password:
            return True
        if any(key.lower() in _SECRET_QUERY_KEYS for key, _ in parse_qsl(parsed.query)):
            return True
    return False


def _save(profile_path: Path, profile: dict[str, Any]) -> None:
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(profile, indent=2, ensure_ascii=False) + "\n"
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=profile_path.parent, prefix=f".{profile_path.name}.",
            suffix=".tmp", delete=False,
        ) as temp:
            temp_name = temp.name
            os.chmod(temp_name, 0o600)
            temp.write(payload)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, profile_path)
    finally:
        if temp_name is not None and os.path.exists(temp_name):
            os.unlink(temp_name)


def _load(profile_path: Path) -> dict[str, Any]:
    if not profile_path.exists():
        return {}
    try:
        with profile_path.open(encoding="utf-8") as stream:
            profile = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read profile {profile_path}: {exc}") from exc
    if not isinstance(profile, dict):
        raise ValueError(f"Profile {profile_path} must contain a JSON object")
    return profile


def _get(profile: dict[str, Any], section: str | None, key: str, default: Any) -> Any:
    container = profile if section is None else profile.get(section, {})
    if not isinstance(container, dict):
        raise ValueError(f"Profile section {section!r} must contain a JSON object")
    return container.get(key, default)


def _put(profile: dict[str, Any], section: str | None, key: str, value: Any) -> None:
    if section is None:
        profile[key] = value
    else:
        profile.setdefault(section, {})[key] = value


def _list(value: str) -> list[str]:
    return list(dict.fromkeys(item.strip() for item in value.split(",") if item.strip()))


def _employment(value: str) -> list[str]:
    if value.lower() == "both":
        return ["full_time", "contract"]
    names = {
        "fulltime": "full_time", "full-time": "full_time", "full_time": "full_time",
        "ft": "full_time", "contract": "contract", "contracting": "contract",
    }
    found: list[str] = []
    for item in _list(value.lower()):
        normalized = names.get(item)
        if normalized is None:
            raise ValueError("Choose full-time, contract, or both, separated by commas")
        if normalized not in found:
            found.append(normalized)
    if not found:
        raise ValueError("Select at least one employment type")
    return found


def _days(value: str, *, maximum: int = 365) -> int:
    if not value.isdecimal():
        raise ValueError(f"Enter a whole number from 1 to {maximum}")
    number = int(value)
    if not 1 <= number <= maximum:
        raise ValueError(f"Enter a whole number from 1 to {maximum}")
    return number


class NextQuestion(Exception):
    def __init__(self, field, prompt, default):
        self.question = dict(field=field, prompt=prompt, default=default)


def onboarding(
    profile_path: Path,
    *,
    input_fn: InputFn = input,
    output_fn: OutputFn = print,
    answers: dict[str, str] | None = None,
    accept_defaults: bool = False,
) -> dict[str, Any]:
    """Prompt for preferences and save progress after each answer.

    Press Enter to keep a displayed value. Required answers cannot be empty. An
    existing profile is editable; interrupted sessions resume from saved answers.
    ``KeyboardInterrupt`` and ``EOFError`` propagate after completed answers are saved.
    """
    profile_path = Path(profile_path).expanduser()
    profile = _load(profile_path)
    for key, default in (("cutoff_days", 7), ("fresh_days", 3)):
        try:
            _days(str(profile.get(key, default)))
        except ValueError as exc:
            raise ValueError(f"Existing {key} is invalid: {exc}") from exc
    if answers is not None and profile.get("onboarding_complete"):
        return profile
    if profile.get("onboarding_complete"):
        profile["onboarding_complete"] = False
        _save(profile_path, profile)
    output_fn("Job search setup. Press Enter to keep a value; separate lists with commas.")
    output_fn("Do not enter passwords, API keys, tokens, or other credentials.")

    def ask(
        label: str,
        section: str | None,
        key: str,
        default: Any,
        parser: Callable[[str], Any] = str,
        required: bool = False,
        formatter: Callable[[Any], str] = str,
    ) -> Any:
        current = _get(profile, section, key, default)
        while True:
            shown = formatter(current)
            field = f"{section}.{key}" if section else key
            if answers is None:
                raw = input_fn(f"{label} [{shown}]: ").strip()
            elif field in answers:
                raw = answers[field].strip()
            elif key in (profile.get(section, {}) if section else profile):
                return current
            elif accept_defaults and (current or not required):
                raw = ""
            else:
                raise NextQuestion(field, label, current)
            if not raw:
                if required and not current:
                    if answers is not None:
                        raise ValueError("This answer is required.")
                    output_fn("This answer is required.")
                    continue
                value = current
            else:
                if _contains_secret(raw):
                    if answers is not None:
                        raise ValueError("Credentials cannot be stored here.")
                    output_fn("Credential-like text is not stored. Enter a preference or local file path instead.")
                    continue
                try:
                    value = parser(raw)
                except ValueError as exc:
                    if answers is not None:
                        raise
                    output_fn(str(exc))
                    continue
                if required and not value:
                    if answers is not None:
                        raise ValueError("This answer is required.")
                    output_fn("This answer is required.")
                    continue
            _put(profile, section, key, value)
            _save(profile_path, profile)
            return value

    cutoff = ask("Maximum age of an included job, in days", None, "cutoff_days", 7, _days)
    previous_fresh = _get(profile, None, "fresh_days", 3)
    if previous_fresh > cutoff:
        profile["fresh_days"] = cutoff
        _save(profile_path, profile)
        output_fn(f"Fresh window reduced to {cutoff} day(s) to fit the cutoff.")
    fresh = ask(
        "Age of a fresh job, in days", None, "fresh_days", 3,
        lambda value: _days(value, maximum=cutoff),
    )
    if not isinstance(cutoff, int) or not isinstance(fresh, int) or not 1 <= fresh <= cutoff <= 365:
        raise ValueError("Existing profile needs 1 <= fresh_days <= cutoff_days <= 365")

    ask("Desired roles", None, "desired_roles", [], _list, required=True, formatter=lambda x: ", ".join(x))
    ask(
        "Employment types (full-time, contract, or both)", None, "employment_types",
        ["full_time"], _employment, required=True,
        formatter=lambda x: ", ".join(x).replace("full_time", "full-time"),
    )
    ask("Target locations", "constraints", "locations", [], _list, formatter=lambda x: ", ".join(x))
    ask(
        "Work modes (remote, hybrid, on-site, or any)", "constraints", "work_modes", ["any"],
        lambda raw: _choices(raw, {"remote", "hybrid", "on-site", "any"}),
        formatter=lambda x: ", ".join(x),
    )
    ask("Other non-negotiable constraints", "constraints", "notes", "")
    ask("Professional headline or short summary", "profile", "headline", "")
    ask("Key skills", "profile", "skills", [], _list, formatter=lambda x: ", ".join(x))
    ask("Industries of interest", "profile", "industries", [], _list, formatter=lambda x: ", ".join(x))
    ask("Resume file paths", "evidence", "resume_paths", [], _list, formatter=lambda x: ", ".join(x))
    ask("Portfolio or public profile links", "evidence", "links", [], _list, formatter=lambda x: ", ".join(x))
    ask("Preferred job sources", "sources", "preferred", [], _list, formatter=lambda x: ", ".join(x))
    ask("Sources to exclude", "sources", "excluded", [], _list, formatter=lambda x: ", ".join(x))
    ask("Optional search notes", "extras", "notes", "")
    profile["onboarding_complete"] = True
    _save(profile_path, profile)
    output_fn(f"Saved profile to {profile_path}")
    return profile


def _choices(value: str, allowed: set[str]) -> list[str]:
    choices = _list(value.lower())
    if not choices or any(choice not in allowed for choice in choices):
        raise ValueError(f"Choose from: {', '.join(sorted(allowed))}")
    if "any" in choices and len(choices) > 1:
        raise ValueError("Choose 'any' alone, or specific work modes")
    return choices


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create or edit a local job search profile")
    parser.add_argument("profile_path", type=Path, help="JSON profile to create or resume")
    args = parser.parse_args(argv)
    try:
        onboarding(args.profile_path)
    except (KeyboardInterrupt, EOFError):
        print("\nSetup paused. Run the command again to resume.")
        return 130
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

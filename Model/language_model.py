import json
from pathlib import Path
from typing import Any, Optional


class LanguageModel:
    def __init__(self, file_path: Optional[str] = None):
        if file_path:
            self.file_path = Path(file_path)
        else:
            self.file_path = Path(__file__).resolve().parents[1] / "Json Data" / "languages.json"
        self.translations: dict[str, dict] = {}
        self.load()

    def load(self, file_path: Optional[str] = None) -> None:
        path = Path(file_path) if file_path else self.file_path
        if not path.exists():
            raise FileNotFoundError(f"Language file not found: {path}")

        with path.open("r", encoding="utf-8") as f:
            self.translations = json.load(f)

    def available_languages(self) -> list[str]:
        return list(self.translations.keys())

    def get_section(self, lang: str, section: str, area: Optional[str] = None) -> dict[str, Any]:
        section_data = self.translations.get(lang, {}).get(section, {})
        if area and isinstance(section_data, dict):
            nested = section_data.get(area)
            if isinstance(nested, dict):
                return nested
        return section_data if isinstance(section_data, dict) else {}

    def get(self, lang: str, section: str, key: str, default: Optional[str] = None, area: Optional[str] = None) -> str:
        section_data = self.get_section(lang, section, area)
        if isinstance(section_data, dict) and key in section_data:
            return section_data[key]

        if lang != "en":
            return self.get("en", section, key, default, area)

        return default if default is not None else key

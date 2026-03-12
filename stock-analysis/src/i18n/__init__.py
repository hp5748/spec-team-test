"""
Internationalization (i18n) module for Stock Analysis Platform
"""
import json
import streamlit as st
from pathlib import Path

SUPPORTED_LANGUAGES = {
    "zh": "中文",
    "en": "English"
}

def get_locales_dir() -> Path:
    """Get the locales directory path"""
    return Path(__file__).parent / "locales"

def load_translations(lang: str) -> dict:
    """Load translations for a specific language"""
    locale_file = get_locales_dir() / f"{lang}.json"
    if locale_file.exists():
        with open(locale_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def get_current_language() -> str:
    """Get the current language from session state"""
    if "language" not in st.session_state:
        st.session_state.language = "zh"
    return st.session_state.language

def set_language(lang: str):
    """Set the language and reload translations"""
    st.session_state.language = lang
    st.session_state.translations = load_translations(lang)

def t(key: str, default: str = None, **kwargs) -> str:
    """
    Translation function - get text for current language based on key

    Args:
        key: Translation key in dot notation (e.g., "nav.home")
        default: Default text if key not found
        **kwargs: Variables to format into the translation string

    Returns:
        Translated text string
    """
    translations = st.session_state.get("translations", {})
    if not translations:
        lang = get_current_language()
        translations = load_translations(lang)
        st.session_state.translations = translations

    # Support dot.nested.key format
    keys = key.split(".")
    value = translations
    for k in keys:
        if isinstance(value, dict) and k in value:
            value = value[k]
        else:
            return default if default else key

    result = value if isinstance(value, str) else key

    # Format with kwargs if provided
    if kwargs and isinstance(result, str):
        try:
            result = result.format(**kwargs)
        except (KeyError, ValueError):
            pass

    return result

def init_i18n():
    """Initialize i18n module"""
    lang = get_current_language()
    if "translations" not in st.session_state:
        st.session_state.translations = load_translations(lang)

def render_language_selector():
    """Render language selector in sidebar"""
    current = get_current_language()
    lang_options = {v: k for k, v in SUPPORTED_LANGUAGES.items()}

    # Display names list
    display_names = list(lang_options.keys())
    current_display = SUPPORTED_LANGUAGES.get(current, "中文")

    selected = st.sidebar.selectbox(
        f"🌐 {t('app.sidebar.language', 'Language')}",
        display_names,
        index=display_names.index(current_display),
        key="language_selector"
    )

    selected_lang = lang_options[selected]
    if selected_lang != current:
        set_language(selected_lang)
        st.rerun()

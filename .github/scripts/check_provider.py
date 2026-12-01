"""Exercise the installed wheel's provider adapters without sending requests."""

import sys
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings

from django_localekit.translation_providers import TranslationProviderFactory

PROVIDERS = ("aws", "deepl", "google_v2", "google_v3")


def check_provider(name):
    with ExitStack() as stack:
        if name.startswith("google_"):
            from google.auth.credentials import AnonymousCredentials

            stack.enter_context(patch("google.auth.default", return_value=(AnonymousCredentials(), "test-project")))

        provider = TranslationProviderFactory.get_provider(name)
        field, response = {
            "aws": ("translate_text", {"TranslatedText": "Hola"}),
            "deepl": ("translate_text", SimpleNamespace(text="Hola")),
            "google_v2": ("translate", {"translatedText": "Hola"}),
            "google_v3": ("translate_text", SimpleNamespace(translations=[SimpleNamespace(translated_text="Hola")])),
        }[name]
        method = stack.enter_context(patch.object(provider.client, field, autospec=True, return_value=response))
        assert provider.translate_text("Hello", "en", "es") == "Hola"
        method.assert_called_once()


if __name__ == "__main__":
    settings.configure(
        GOOGLE_CLOUD_PROJECT="test-project",
        GOOGLE_CLOUD_LOCATION="global",
        AWS_ACCESS_KEY_ID="test",
        AWS_SECRET_ACCESS_KEY="test",
        AWS_REGION_NAME="us-east-1",
        DEEPL_AUTH_KEY="test",
    )
    extra = sys.argv[1]
    if extra:
        for name in PROVIDERS if extra == "all" else (extra,):
            check_provider(name)

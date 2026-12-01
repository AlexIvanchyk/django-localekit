from django.conf import settings
from django.utils.translation import get_language


def get_translation(instance, field_name, as_dict: bool = False) -> str | None | dict[str, str]:
    """
    Return the translation for the given field on the instance.

    For list views, use prefetch_related('translations') on the queryset to avoid N+1 queries.
    """
    if as_dict:
        return {t.language: t.field_value for t in instance.translations.all() if t.field_name == field_name}

    user_language = get_language()
    if user_language != settings.LANGUAGE_CODE:
        for trans in instance.translations.all():
            if trans.field_name == field_name and trans.language == user_language:
                return trans.field_value
    return getattr(instance, field_name)

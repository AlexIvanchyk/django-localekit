import logging
from collections import defaultdict
from collections.abc import Iterator

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Q
from polib import POEntry

from django_localekit.models import TranslatableModel, Translation

logger = logging.getLogger(__name__)


class TranslationModelProcessor:
    def __init__(self, language):
        self.language = language

    @staticmethod
    def get_translatable_models():
        models = apps.get_models()
        return [model for model in models if issubclass(model, TranslatableModel)]

    def create_translation(self, obj, field_name: str, original_field_value: str):
        return Translation(
            content_object=obj,
            field_name=field_name,
            language=self.language,
            field_value=original_field_value if self.language == settings.LANGUAGE_CODE else "",
        )

    def get_translation_for_field(self, obj, field_name):
        return next(
            (t for t in obj.translations.all() if t.field_name == field_name and t.language == self.language), None
        )

    def get_translations_for_object(self, obj, translatable_model):
        translations = []
        for field_name in translatable_model.translatable_fields:
            original_field_value = getattr(obj, field_name)
            if original_field_value:
                translation = self.get_translation_for_field(obj, field_name)
                if not translation:
                    translation = self.create_translation(obj, field_name, original_field_value)
                translations.append(translation)
        return translations

    def _iter_translations_for_model(self, translatable_model) -> Iterator[Translation]:
        objects = translatable_model.objects.all().prefetch_related("translations")
        new_unsaved = []
        for obj in objects:
            for trans in self.get_translations_for_object(obj, translatable_model):
                if trans.pk is None:
                    new_unsaved.append(trans)
                else:
                    yield trans
        if new_unsaved:
            Translation.objects.bulk_create(new_unsaved, ignore_conflicts=True)
            content_type = ContentType.objects.get_for_model(translatable_model)
            object_ids_by_field = defaultdict(list)
            for translation in new_unsaved:
                object_ids_by_field[translation.field_name].append(translation.object_id)
            keys = Q()
            for field_name, object_ids in object_ids_by_field.items():
                keys |= Q(field_name=field_name, object_id__in=object_ids)
            yield from Translation.objects.filter(keys, content_type=content_type, language=self.language)

    def collect_translations_for_model(self, translatable_model):
        return list(self._iter_translations_for_model(translatable_model))

    def fetch_all_translations(self) -> Iterator[Translation]:
        for model in self.get_translatable_models():
            yield from self._iter_translations_for_model(model)

    @staticmethod
    def find_original_objects_by_text(translatable_models, original_text):
        objects_found = []

        for model in translatable_models:
            filters = Q()
            for field_name in getattr(model, "translatable_fields", []):
                filters |= Q(**{field_name: original_text})

            objs = model.objects.filter(filters)

            for obj in objs:
                for field_name in getattr(model, "translatable_fields", ()):
                    if getattr(obj, field_name) == original_text:
                        objects_found.append((obj, field_name))
        return objects_found if objects_found else None


class TranslationFromPOEntry:
    def __init__(self, po_entry: POEntry, language: str, translatable_models):
        self.po_entry = po_entry
        self.language = language
        self.translatable_models = translatable_models
        self.model = None
        self.field_name = None
        self.object_id = None
        self.field_value = self.po_entry.msgstr

        self.references = list(self._parse_tcomment())
        if self.references:
            self.model, self.field_name, self.object_id = self.references[0]

    def _parse_tcomment(self):
        tcomment = self.po_entry.tcomment or ""
        for comment in dict.fromkeys(tcomment.splitlines()):
            parts = comment.split("__", 2)
            if len(parts) != 3:
                continue
            model_name, field_name, object_id = parts
            model = next((m for m in self.translatable_models if m._meta.model_name == model_name), None)
            if model:
                yield model, field_name, object_id

    def is_valid(self):
        return self.model is not None and self.field_value != ""

    @transaction.atomic
    def update_or_create_translation(self):
        content_type = ContentType.objects.get_for_model(self.model)
        translation, _ = Translation.objects.update_or_create(
            content_type=content_type,
            object_id=self.object_id,
            field_name=self.field_name,
            language=self.language,
            defaults={"field_value": self.field_value},
        )
        for model, field_name, object_id in self.references[1:]:
            other, _ = Translation.objects.select_for_update().get_or_create(
                content_type=ContentType.objects.get_for_model(model),
                object_id=object_id,
                field_name=field_name,
                language=self.language,
                defaults={"field_value": self.field_value},
            )
            if other.field_value == "":
                other.field_value = self.field_value
                other.save(update_fields=["field_value", "updated_at"])
            elif other.field_value != self.field_value:
                logger.warning(
                    "Kept existing %s translation for %s.%s (pk=%s)",
                    self.language,
                    model._meta.label,
                    field_name,
                    object_id,
                )
        return translation

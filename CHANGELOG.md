# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-01

- Requires Python 3.10+ and Django 5.0+. Projects using Django 4.2 or Python 3.9 can stay on the 1.0 series with `django-localekit~=1.0.0`.
- On a compatible Django installation, upgrade with `python -m pip install --upgrade "django-localekit==1.1.0"`. The existing translation table and PO files are reused without a new package migration.
- Import every reference attached to a shared PO message. For example, when two books have the same title, both can receive the imported translation. A different existing translation on an additional reference is preserved and reported.
- Process each model field once during bulk translation, including runs with a mix of existing and missing translation rows.
- Save writable DRF translations and the model atomically, including models with a custom primary key.
- Support the DeepL 2.x client and existing 1.x installations.
- Read a loaded source field in the default language without querying the translation table.

## [1.0.0] - 2026-02-17

Initial release. This package was renamed from django-restful-translator to django-localekit.

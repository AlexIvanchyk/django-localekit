import os
import re
import subprocess
import sys
from pathlib import Path


def test_readme_quickstart(tmp_path):
    """Run the published snippets in an installed Django application."""
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    snippets = re.findall(r"^```python\n(.*?)^```", readme, re.MULTILINE | re.DOTALL)
    env = os.environ.copy()
    env.pop("DJANGO_SETTINGS_MODULE", None)

    def run(*args):
        subprocess.run([sys.executable, *args], cwd=tmp_path, env=env, check=True)

    run("-m", "django", "startproject", "quickstart", ".")
    run("manage.py", "startapp", "articles")
    settings = tmp_path / "quickstart" / "settings.py"
    with settings.open("a") as out:
        out.write('\nINSTALLED_APPS += ["django_localekit", "articles"]\nLANGUAGE_CODE = "en"\n')
    for name in ("models", "serializers"):
        snippet = next(code for code in snippets if code.startswith(f"# {name}.py"))
        (tmp_path / "articles" / f"{name}.py").write_text(snippet)
    run("manage.py", "makemigrations", "articles")
    run("manage.py", "migrate", "--noinput")
    run(
        "manage.py",
        "shell",
        "-c",
        "from articles.models import Article\n"
        "from articles.serializers import ArticleSerializer\n"
        "from django.utils.translation import override\n"
        "article = Article.objects.create(title='Hello', body='Text')\n"
        "article.translations.create(field_name='title', language='es', field_value='Hola')\n"
        "with override('es'):\n    assert ArticleSerializer(article).data['title'] == 'Hola'\n",
    )

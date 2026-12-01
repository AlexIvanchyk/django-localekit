from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("test_app", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="Label",
            fields=[
                ("code", models.CharField(max_length=80, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=200)),
            ],
        ),
    ]

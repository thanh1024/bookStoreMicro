from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0003_customer_phone_address"),
    ]

    operations = [
        migrations.AddField(
            model_name="customer",
            name="jobs",
            field=models.CharField(max_length=255, blank=True, default=""),
        ),
    ]

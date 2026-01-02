from tortoise import fields, models

class Users(models.Model):
    user_id = fields.BigIntField(pk=True, description="Discord User ID")
    last_post_at = fields.DatetimeField(null=True, description="Last successful post timestamp")

    class Meta:
        table = "users"

class Songs(models.Model):
    id = fields.IntField(pk=True)
    url = fields.CharField(max_length=2048, unique=True, index=True, description="Song URL")
    user_id = fields.BigIntField(description="Discord User ID of the poster")
    message_id = fields.BigIntField(null=True, unique=True, description="Discord Message ID")
    comment = fields.TextField(null=True, description="Comment text")
    created_at = fields.DatetimeField(auto_now_add=True, description="Posted timestamp")

    class Meta:
        table = "songs"

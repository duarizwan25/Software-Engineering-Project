from django.db import connection

def patch_cursor():
    connection.close_if_unusable_or_obsolete()

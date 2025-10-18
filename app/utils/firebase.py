# Firebase helper (minimal). To enable notifications:
# 1. Place your Firebase service account JSON at the path specified by FIREBASE_CRED env var.
# 2. Install firebase-admin and ensure credentials are correct.
# This helper will raise a clear error if credentials are missing, otherwise will send.

import os
import app.config as config

try:
    import firebase_admin
    from firebase_admin import messaging, credentials
    if os.path.exists(config.FIREBASE_CRED):
        cred = credentials.Certificate(config.FIREBASE_CRED)
        firebase_admin.initialize_app(cred)
    else:
        # initialize with no app — will raise when trying to send
        cred = None
except Exception:
    firebase_admin = None
    messaging = None

def send_notification(title: str, body: str, topic: str = None, token: str = None):
    if messaging is None:
        raise RuntimeError("firebase-admin is not configured or failed to initialize. Set FIREBASE_CRED correctly.")
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        topic=topic if topic else None,
        token=token if token else None
    )
    response = messaging.send(message)
    return response

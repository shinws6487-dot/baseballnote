"""웹 푸시 알림에 쓰는 VAPID 열쇠 한 쌍을 만들어 화면에 보여 줘요.

사용법 (backend 폴더에서):  python scripts/make_vapid_keys.py
나온 두 줄을 backend/.env 에 붙여 넣고 서버를 다시 켜요. 비밀 열쇠(PRIVATE)는 git 에 올리지 마세요.
열쇠를 바꾸면 이미 알림을 켠 기기는 알림을 다시 켜야 해요.
"""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


key = ec.generate_private_key(ec.SECP256R1())
private = key.private_numbers().private_value.to_bytes(32, "big")
public = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
print(f"PITCH_NOTE_VAPID_PUBLIC_KEY={b64(public)}")
print(f"PITCH_NOTE_VAPID_PRIVATE_KEY={b64(private)}")

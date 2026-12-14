"""앱 아이콘 만들기: 내야 잔디색 바탕 + 빨간 실밥이 보이는 야구공.

홈 화면 상단의 공(frontend/src/components/BallSeam.jsx)과 같은 모양·같은 색으로 그려요.
새 패키지 없이 이미 쓰는 OpenCV + NumPy 로 그려요.

실행 (backend 폴더에서)
  python scripts/make_icons.py      ← frontend/public/icons 의 PNG 4개를 새로 만들어요

만드는 파일
  icon-192.png, icon-512.png   둥근 사각형 (모서리는 투명) — 일반 아이콘
  icon-maskable-512.png        네모 꽉 채움 — 안드로이드가 원·물방울 등 자기 모양으로 잘라요
                               (잘려도 공이 다 보이게, 가운데 80% '안전 구역' 안에만 그려요)
  apple-touch-icon.png (180)   네모 꽉 채움 — 아이폰이 알아서 모서리를 둥글게 잘라요

휴대폰 앱 폴더(frontend/android, frontend/ios)가 있으면 앱 아이콘·시작 화면도 같이 바꿔요
  (Capacitor 기본 로고 대신 야구공. 파일 이름·크기는 Capacitor 가 만든 그대로 써요)
"""
from pathlib import Path

import cv2
import numpy as np

FRONT = Path(__file__).resolve().parents[2] / "frontend"
OUT = FRONT / "public" / "icons"
ANDROID_RES = FRONT / "android" / "app" / "src" / "main" / "res"
IOS_ASSETS = FRONT / "ios" / "App" / "App" / "Assets.xcassets"
SS = 4   # 4배 크게 그린 뒤 줄여서 테두리를 매끄럽게 해요 (안티에일리어싱)


def bgr(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (b, g, r)      # OpenCV 는 파랑·초록·빨강 순서예요


GRASS = bgr("#1D5A3E")         # 내야 잔디 (바탕)
GRASS_DARK = bgr("#154530")    # 공 아래 그림자
STITCH = bgr("#C8102E")        # 실밥 빨강

# 실밥 곡선 (BallSeam.jsx 와 같은 값. 230×230 상자 안, 공 반지름 112)
LEFT = [(62, 14), (10, 70), (10, 160), (62, 216)]
RIGHT = [(168, 14), (220, 70), (220, 160), (168, 216)]


def bezier(curve, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = curve
    u = 1 - t
    x = u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3
    y = u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3
    dx = 3 * u * u * (x1 - x0) + 6 * u * t * (x2 - x1) + 3 * t * t * (x3 - x2)
    dy = 3 * u * u * (y1 - y0) + 6 * u * t * (y2 - y1) + 3 * t * t * (y3 - y2)
    return x, y, dx, dy


def draw_ball(img: np.ndarray, cx: float, cy: float, r: float) -> None:
    """img(BGR) 위에 가운데 (cx, cy), 반지름 r 인 야구공을 그려요."""
    h, w = img.shape[:2]
    # 그림자: 공보다 살짝 아래에 진한 잔디색 원
    cv2.circle(img, (int(cx), int(cy + r * 0.10)), int(r), GRASS_DARK, -1, cv2.LINE_AA)

    # 가죽 공: 왼쪽 위가 밝고 바깥쪽이 살짝 어두운 둥근 명암
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    inside = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    hx, hy = cx - r * 0.24, cy - r * 0.36                     # 빛이 닿는 곳
    d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2) / (r * 1.5)
    d = np.clip(d, 0, 1)[..., None]
    light = np.array([255, 255, 255], np.float32)
    mid = np.array([230, 239, 241], np.float32)                # #F1EFE6 (BGR)
    edge = np.array([200, 214, 217], np.float32)               # #D9D6C8 (BGR)
    leather = np.where(d < 0.7, light + (mid - light) * (d / 0.7), mid + (edge - mid) * ((d - 0.7) / 0.3))
    img[inside] = leather[inside].astype(np.uint8)

    # 실밥: 곡선을 공 크기에 맞춰 옮긴 뒤, 흐린 가운데 선 + 굵은 V 모양 바늘땀
    scale = r / 112.0

    def place(x, y):
        return cx + (x - 115) * scale, cy + (y - 115) * scale

    seams = img.copy()       # 실밥은 따로 그린 뒤, 공 안쪽만 옮겨 붙여요 (공 테두리 밖으로 안 삐져나오게)
    for curve in (LEFT, RIGHT):
        pts = np.array([place(*bezier(curve, t / 60)[:2]) for t in range(61)], np.int32)
        overlay = seams.copy()
        cv2.polylines(overlay, [pts], False, STITCH, max(1, int(1.6 * scale)), cv2.LINE_AA)
        cv2.addWeighted(overlay, 0.35, seams, 0.65, 0, seams)   # 가운데 선은 흐리게
        count = 14
        for k in range(1, count):
            x, y, dx, dy = bezier(curve, k / count)
            n = np.hypot(dx, dy) or 1
            tx, ty = dx / n, dy / n
            nx, ny = -ty, tx
            for side in (-1, 1):
                a = place(x + side * 3 * nx, y + side * 3 * ny)
                b = place(x + side * 10 * nx - 4.5 * tx, y + side * 10 * ny - 4.5 * ty)
                cv2.line(seams, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), STITCH,
                         max(2, int(3.0 * scale)), cv2.LINE_AA)
    inner = (xx - cx) ** 2 + (yy - cy) ** 2 <= (r * 0.985) ** 2   # 테두리 바로 안쪽까지만
    img[inner] = seams[inner]


def rounded_mask(size: int, radius: float) -> np.ndarray:
    mask = np.zeros((size, size), np.uint8)
    r = int(radius)
    cv2.rectangle(mask, (r, 0), (size - r, size), 255, -1)
    cv2.rectangle(mask, (0, r), (size, size - r), 255, -1)
    for cx, cy in ((r, r), (size - r, r), (r, size - r), (size - r, size - r)):
        cv2.circle(mask, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return mask


def make(size: int, ball_ratio: float, rounded: bool) -> np.ndarray:
    big = size * SS
    img = np.full((big, big, 3), GRASS, np.uint8)
    r = big * ball_ratio
    draw_ball(img, big / 2, big / 2 - r * 0.04, r)
    alpha = rounded_mask(big, big * 0.22) if rounded else np.full((big, big), 255, np.uint8)
    rgba = np.dstack([img, alpha])
    return cv2.resize(rgba, (size, size), interpolation=cv2.INTER_AREA)


def circle_cut(rgba: np.ndarray) -> np.ndarray:
    """동그란 아이콘 (안드로이드 ic_launcher_round): 원 밖은 투명하게."""
    size = rgba.shape[0]
    mask = np.zeros((size, size), np.uint8)
    cv2.circle(mask, (size // 2, size // 2), size // 2, 255, -1, cv2.LINE_AA)
    rgba[..., 3] = np.minimum(rgba[..., 3], mask)
    return rgba


def splash(w: int, h: int) -> np.ndarray:
    """시작 화면: 잔디색 바탕 가운데 야구공 (아주 커서 4배로 그리지 않아요)."""
    img = np.full((h, w, 3), GRASS, np.uint8)
    r = min(w, h) * 0.12
    draw_ball(img, w / 2, h / 2, r)
    return img


def native_icons() -> None:
    """Capacitor 가 만든 앱 아이콘·시작 화면 파일을 같은 이름·크기로 덮어써요."""
    written = []
    # 안드로이드: mipmap-*/ic_launcher*.png (foreground 는 108dp 판 위 가운데 66dp 만 보여서 공을 작게)
    for f in sorted(ANDROID_RES.glob("mipmap-*/ic_launcher*.png")):
        size = cv2.imread(str(f), cv2.IMREAD_UNCHANGED).shape[0]
        if f.stem == "ic_launcher_foreground":
            png = make(size, 0.22, rounded=False)
        elif f.stem == "ic_launcher_round":
            png = circle_cut(make(size, 0.33, rounded=False))
        else:
            png = make(size, 0.33, rounded=True)
        written.append((f, png))
    # iOS 아이콘: 투명한 부분이 있으면 앱스토어가 거절해서 색 3개(BGR)만 저장해요
    for f in sorted(IOS_ASSETS.glob("AppIcon.appiconset/*.png")):
        size = cv2.imread(str(f)).shape[0]
        written.append((f, make(size, 0.32, rounded=False)[..., :3]))
    # 시작 화면: 안드로이드 drawable*/splash.png, iOS Splash.imageset/*.png
    for f in sorted([*ANDROID_RES.glob("drawable*/splash.png"), *IOS_ASSETS.glob("Splash.imageset/*.png")]):
        h, w = cv2.imread(str(f)).shape[:2]
        written.append((f, splash(w, h)))
    for f, png in written:
        cv2.imwrite(str(f), png)
    if written:
        print(f"휴대폰 앱 아이콘·시작 화면 {len(written)}개를 바꿨어요")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "icon-192.png": make(192, 0.33, rounded=True),
        "icon-512.png": make(512, 0.33, rounded=True),
        "icon-maskable-512.png": make(512, 0.27, rounded=False),   # 안전 구역(반지름 40%) 안쪽
        "apple-touch-icon.png": make(180, 0.32, rounded=False),
    }
    for name, png in files.items():
        cv2.imwrite(str(OUT / name), png)
        print(f"만들었어요: {OUT / name} ({png.shape[1]}×{png.shape[0]})")
    native_icons()


if __name__ == "__main__":
    main()

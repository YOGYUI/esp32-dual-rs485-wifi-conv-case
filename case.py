"""ESP32-C5 듀얼 RS485-WiFi 컨버터 케이스 (CadQuery).

좌표: PCB 왼쪽 아래 모서리 = (0, 0), PCB 윗면 = z 0, 단위 mm.
단자대는 y=0 면, USB-C와 안테나는 y=68 면.
"""
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).resolve().parent / "out"

# --- 보드 (드릴 파일, STEP에서 읽은 값) ---
PCB_W, PCB_L, PCB_R, PCB_T = 37.0, 68.0, 3.0, 1.6
HOLES = [(3.5, 3.5), (33.5, 3.5), (3.5, 64.5), (33.5, 64.5)]
USB_X, USB_Z = 12.3, 1.68
TERM_X0, TERM_X1 = 6.55, 30.4
BUTTONS = [(12.2, 12.55, "RST"), (22.2, 12.45, "BOOT")]
LEDS = [(1.5, 60.0, "PWR"), (1.5, 57.0, "485"), (1.5, 54.0, "NET")]

# --- 케이스 ---
GAP = 0.5            # PCB와 벽 사이
WALL = 2.0
FLOOR = ROOF = 2.0
UNDER = 3.0          # PCB 아래 공간 (단자 핀 돌출 1.8)
INNER_H = 12.5       # PCB 윗면부터 천장까지
TONGUE_T, TONGUE_H, FIT = 0.9, 1.5, 0.15

# 고정: M3x12 (플라스틱용 태핑) 4개를 바닥에서 체결
POST_D, POST_PILOT, POST_DEPTH = 5.6, 2.5, 10.0
BOSS_D, SCREW_D, HEAD_D, HEAD_H = 7.0, 3.4, 6.4, 2.4

# 개구부
USB_W, USB_H = 13.0, 7.4                 # 플러그 몰딩이 들어가는 크기
TERM_M, TERM_Z0, TERM_Z1 = 0.4, -1.6, 10.0
ANT_X, ANT_Z = 25.3, 7.0
ANT_D, ANT_FLAT = 6.6, 2.85              # 1/4-36UNS, 5.85 mm D컷 + 여유

Z_BOT = -PCB_T - UNDER - FLOOR
Z_TOP = INNER_H + ROOF


def slab(offset, z0, z1):
    """PCB 외곽을 offset만큼 키운 판"""
    return (cq.Workplane("XY", origin=(PCB_W / 2, PCB_L / 2, z0))
            .rect(PCB_W + 2 * offset, PCB_L + 2 * offset).extrude(z1 - z0)
            .edges("|Z").fillet(PCB_R + offset))


def cyl(x, y, z0, z1, d):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(d / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def openings():
    y1 = PCB_L + GAP
    usb = (box(USB_X - USB_W / 2, USB_X + USB_W / 2, y1 - 0.1, y1 + WALL + 1,
               USB_Z - USB_H / 2, USB_Z + USB_H / 2).edges("|Y").fillet(3.0))
    term = box(TERM_X0 - TERM_M, TERM_X1 + TERM_M, -GAP - WALL - 1, -GAP + 0.1, TERM_Z0, TERM_Z1)
    return usb.union(term)


def antenna_hole():
    y0 = PCB_L + GAP - 1
    hole = (cq.Workplane("XZ", origin=(ANT_X, y0 + WALL + 2, ANT_Z)).circle(ANT_D / 2).extrude(WALL + 2))
    return hole.cut(box(ANT_X - 5, ANT_X + 5, y0 - 1, y0 + WALL + 3, ANT_Z + ANT_FLAT, ANT_Z + 6))


def make_base():
    b = slab(GAP + WALL, Z_BOT, 0).faces("<Z").edges().chamfer(0.6)
    b = b.cut(slab(GAP, Z_BOT + FLOOR, 1))
    b = b.union(slab(GAP + TONGUE_T, -1, TONGUE_H).cut(slab(GAP, -2, TONGUE_H + 1)))
    for x, y in HOLES:
        b = b.union(cyl(x, y, Z_BOT + FLOOR - 0.5, -PCB_T, BOSS_D).intersect(slab(GAP + 0.5, Z_BOT, 0)))
    for x, y in HOLES:
        b = b.cut(cyl(x, y, Z_BOT - 1, 0, SCREW_D)).cut(cyl(x, y, Z_BOT - 1, Z_BOT + HEAD_H, HEAD_D))
    return b.cut(openings())


def make_lid():
    lid = slab(GAP + WALL, 0, Z_TOP).faces(">Z").edges().chamfer(0.8)
    lid = lid.cut(slab(GAP, -1, INNER_H))
    lid = lid.cut(slab(GAP + TONGUE_T + FIT, -1, TONGUE_H + 0.2))
    for x, y in HOLES:
        lid = lid.union(cyl(x, y, 0, INNER_H + 0.5, POST_D))
        # 기둥을 옆벽에 잇는 보강 살
        x0, x1 = (-GAP - 0.5, x) if x < PCB_W / 2 else (x, PCB_W + GAP + 0.5)
        lid = lid.union(box(x0, x1, y - 0.6, y + 0.6, 3.0, INNER_H + 0.5))
    # LED 칸막이: 옆 LED로 빛이 새지 않게 함
    lid = lid.union(box(-GAP - 0.5, 3.1, 52.4, 61.6, 1.9, INNER_H + 0.5))
    for x, y, _ in BUTTONS:
        lid = lid.union(cyl(x, y, 6.5, INNER_H + 0.5, 5.0))
    for x, y in HOLES:
        lid = lid.cut(cyl(x, y, -1, POST_DEPTH, POST_PILOT))
    for x, y, _ in LEDS:
        lid = lid.cut(cyl(x, y, 0, Z_TOP + 1, 2.0))
    for x, y, _ in BUTTONS:
        lid = lid.cut(cyl(x, y, 0, Z_TOP + 1, 2.4))

    def text(s, x, y, size, align="center"):
        return (cq.Workplane("XY", origin=(x, y, Z_TOP - 0.4))
                .text(s, size, 1.0, halign=align, valign="center", kind="bold"))
    for x, y, s in LEDS:
        lid = lid.cut(text(s, x + 2.0, y, 2.4, "left"))
    for x, y, s in BUTTONS:
        lid = lid.cut(text(s, x, y + 4.0, 3.0))
    # 단자 이름은 보드 실크 순서와 같음
    for s, x in (("2A", 8.7), ("2B", 12.2), ("1A", 15.7), ("1B", 19.2), ("+", 24.75), ("-", 28.25)):
        lid = lid.cut(text(s, x, 1.5, 2.4))
    return lid.cut(openings()).cut(antenna_hole())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    base, lid = make_base(), make_lid()
    for name, part in (("base", base), ("lid", lid)):
        assert part.solids().size() == 1 and part.val().isValid(), f"{name}: 형상 오류"
        b = part.val().BoundingBox()
        print(f"{name}: {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm, {part.val().Volume() / 1000:.1f} cm3")
        cq.exporters.export(part, str(OUT / f"{name}.step"))
    # 출력 방향: 하판은 그대로, 상판은 윗면이 바닥에 오도록 뒤집음
    cq.exporters.export(base.translate((0, 0, -Z_BOT)), str(OUT / "base.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(lid.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, Z_TOP)),
                        str(OUT / "lid.stl"), tolerance=0.02, angularTolerance=0.1)
    asm = cq.Assembly(name="case")
    asm.add(base, name="base", color=cq.Color(0.25, 0.28, 0.32))
    asm.add(lid, name="lid", color=cq.Color(0.8, 0.82, 0.85))
    asm.export(str(OUT / "case.step"))

"""SolidCraft용 케이스 명령 스크립트(case_build.json)를 만듭니다.

사용:
  python3 build_case.py
  solidcraft-cli run case_build.json --save case.sc --out case.step

좌표는 ../case.py와 같습니다. PCB 왼쪽 아래 모서리 = (0, 0), PCB 윗면 = z 0.
XZ 평면 스케치에서는 스케치 y가 -Z 방향입니다.
"""
import json
from pathlib import Path

cmds = []


def cmd(command, /, **params):
    cmds.append({"command": command, "params": params})


PARAMS = [
    # 보드 (Altium 산출물 값)
    ("pcb_w", 37, "PCB 폭"), ("pcb_l", 68, "PCB 길이"), ("pcb_r", 3, "PCB 모서리 반지름"),
    ("pcb_t", 1.6, "PCB 두께"), ("hole_in", 3.5, "고정홀 중심에서 PCB 가장자리까지"),
    ("usb_x", 12.3, "USB-C 중심 X"), ("usb_z", 1.68, "USB-C 중심 높이"),
    ("term_x0", 6.55, "단자 왼쪽 끝 X"), ("term_x1", 30.4, "단자 오른쪽 끝 X"),
    ("led_x", 1.5, "LED 중심 X"), ("led_y", 57, "가운데 LED 중심 Y"), ("led_p", 3, "LED 간격"),
    ("rst_x", 12.2, "RESET 버튼 X"), ("rst_y", 12.55, "RESET 버튼 Y"),
    ("boot_x", 22.2, "BOOT 버튼 X"), ("boot_y", 12.45, "BOOT 버튼 Y"),
    # 케이스
    ("gap", 0.5, "PCB와 벽 사이 틈"), ("wall", 2, "벽 두께"), ("floor_t", 2, "바닥 두께"),
    ("roof_t", 2, "윗면 두께"), ("under", 3, "PCB 아래 공간, 단자 핀 때문에 2.3 이상"),
    ("inner_h", 12.5, "PCB 윗면에서 천장까지, 안테나 때문에 12 이상"),
    ("tongue_t", 0.9, "하판 턱 두께"), ("tongue_h", 1.5, "하판 턱 높이"), ("fit", 0.15, "상판과 하판 턱 사이 공차"),
    ("post_d", 5.6, "상판 기둥 지름"), ("post_pilot", 2.5, "M3 태핑 나사 밑구멍"), ("post_depth", 10, "밑구멍 깊이"),
    ("boss_d", 7, "하판 받침 지름"), ("screw_d", 3.4, "나사 통과 구멍"),
    ("head_d", 6.4, "나사 머리 자리 지름"), ("head_h", 2.4, "나사 머리 자리 깊이"),
    ("usb_w", 13, "USB 구멍 폭"), ("usb_h", 7.4, "USB 구멍 높이"), ("usb_r", 3, "USB 구멍 모서리"),
    ("term_m", 0.4, "단자 좌우 여유"), ("term_z0", -1.6, "단자 구멍 아래 끝"), ("term_z1", 10, "단자 구멍 위 끝"),
    ("ant_x", 25.3, "안테나 중심 X"), ("ant_z", 7, "안테나 중심 높이"),
    ("ant_d", 6.6, "안테나 구멍 지름"), ("ant_flat", 2.85, "안테나 중심에서 D컷까지"),
    ("led_d", 2, "LED 구멍 지름"), ("btn_d", 2.4, "버튼 구멍 지름"), ("guide_d", 5, "버튼 안내관 지름"),
]
DERIVED = [
    ("z_bot", "-(pcb_t + under + floor_t)", "하판 바닥면 높이"),
    ("z_top", "inner_h + roof_t", "상판 윗면 높이"),
]
V = {n: v for n, v, _ in PARAMS}
V["z_bot"], V["z_top"] = -(V["pcb_t"] + V["under"] + V["floor_t"]), V["inner_h"] + V["roof_t"]


def sketch(name, plane="XY", offset="0"):
    cmd("sketch.create", plane=plane, name=name, offset=offset)


def outline(off):
    """PCB 외곽을 off만큼 키운 둥근 사각형"""
    cmd("sketch.rectangle.rounded", p0=[f"-({off})", f"-({off})"],
        p1=[f"pcb_w + {off}", f"pcb_l + {off}"], radius=f"pcb_r + {off}")


def rect(x0, y0, x1, y1):
    cmd("sketch.rectangle.two_point", p0=[x0, y0], p1=[x1, y1])


def circles(points, d):
    for x, y in points:
        cmd("sketch.circle.center", center=[x, y], diameter=d)


def extrude(name, dist, op, body, **kw):
    cmd("sketch.finish")
    extra = {"body_name": body} if op == "new" else {"targets": [body]}
    cmd("solid.extrude", name=name, distance=dist, operation=op, **extra, **kw)


HOLES = [("hole_in", "hole_in"), ("pcb_w - hole_in", "hole_in"),
         ("hole_in", "pcb_l - hole_in"), ("pcb_w - hole_in", "pcb_l - hole_in")]
LEDS = [("led_x", "led_y + led_p"), ("led_x", "led_y"), ("led_x", "led_y - led_p")]
BUTTONS = [("rst_x", "rst_y"), ("boot_x", "boot_y")]


def side_openings(body):
    sketch(f"{body} USB 스케치", "XZ", "pcb_l + gap - 0.1")
    cmd("sketch.rectangle.rounded", p0=["usb_x - usb_w/2", "-(usb_z + usb_h/2)"],
        p1=["usb_x + usb_w/2", "-(usb_z - usb_h/2)"], radius="usb_r")
    extrude(f"{body} USB 구멍", "wall + 1.1", "cut", body)
    sketch(f"{body} 단자 스케치", "XZ", "-(gap + wall + 1)")
    rect("term_x0 - term_m", "-term_z1", "term_x1 + term_m", "-term_z0")
    extrude(f"{body} 단자 구멍", "wall + 1.1", "cut", body)


def base():
    b = "Base"
    sketch("하판 외곽 스케치", offset="z_bot"); outline("gap + wall")
    extrude("하판 외곽", "-z_bot", "new", b)
    cmd("solid.chamfer", name="하판 모따기", body=b, distance=0.6,
        edges=[[V["pcb_w"] / 2, -(V["gap"] + V["wall"]), V["z_bot"]]])
    sketch("하판 내부 스케치", offset="z_bot + floor_t"); outline("gap")
    extrude("하판 내부", "pcb_t + under + 1", "cut", b)
    sketch("하판 턱 스케치", offset="-1"); outline("gap + tongue_t"); outline("gap")
    extrude("하판 턱", "tongue_h + 1", "join", b)
    sketch("PCB 받침 스케치", offset="z_bot + floor_t - 0.5"); circles(HOLES, "boss_d")
    extrude("PCB 받침", "under + 0.5", "join", b)
    sketch("나사 구멍 스케치", offset="z_bot - 1"); circles(HOLES, "screw_d")
    extrude("나사 구멍", "floor_t + under + 2", "cut", b)
    sketch("나사 머리 스케치", offset="z_bot - 1"); circles(HOLES, "head_d")
    extrude("나사 머리 자리", "head_h + 1", "cut", b)
    side_openings(b)


def lid():
    b = "Lid"
    sketch("상판 외곽 스케치"); outline("gap + wall")
    extrude("상판 외곽", "z_top", "new", b)
    cmd("solid.chamfer", name="상판 모따기", body=b, distance=0.8,
        edges=[[V["pcb_w"] / 2, -(V["gap"] + V["wall"]), V["z_top"]]])
    sketch("상판 내부 스케치", offset="-1"); outline("gap")
    extrude("상판 내부", "inner_h + 1", "cut", b)
    sketch("상판 턱 홈 스케치", offset="-1"); outline("gap + tongue_t + fit")
    extrude("상판 턱 홈", "tongue_h + 1.2", "cut", b)
    sketch("나사 기둥 스케치"); circles(HOLES, "post_d")
    extrude("나사 기둥", "inner_h + 0.5", "join", b)
    sketch("기둥 보강 스케치", offset="3")
    for y in ("hole_in", "pcb_l - hole_in"):
        rect("-gap - 0.5", f"{y} - 0.6", "hole_in", f"{y} + 0.6")
        rect("pcb_w - hole_in", f"{y} - 0.6", "pcb_w + gap + 0.5", f"{y} + 0.6")
    extrude("기둥 보강", "inner_h - 2.5", "join", b)
    sketch("LED 칸막이 스케치", offset="1.9")
    rect("-gap - 0.5", "led_y - led_p - 1.6", "led_x + 1.6", "led_y + led_p + 1.6")
    extrude("LED 칸막이", "inner_h - 1.4", "join", b)
    sketch("버튼 안내관 스케치", offset="6.5"); circles(BUTTONS, "guide_d")
    extrude("버튼 안내관", "inner_h - 6", "join", b)
    sketch("나사 밑구멍 스케치", offset="-1"); circles(HOLES, "post_pilot")
    extrude("나사 밑구멍", "post_depth + 1", "cut", b)
    sketch("LED 구멍 스케치"); circles(LEDS, "led_d")
    extrude("LED 구멍", "z_top + 1", "cut", b)
    sketch("버튼 구멍 스케치"); circles(BUTTONS, "btn_d")
    extrude("버튼 구멍", "z_top + 1", "cut", b)
    sketch("글자 스케치", offset="z_top - 0.4")

    def text(s, x, y, h, align="center"):
        cmd("sketch.text", text=s, at=[x, y], height=h, align=align, vertical_align="middle", font="Liberation Sans", bold=True)
    for s, (x, y) in zip(("PWR", "485", "NET"), LEDS):
        text(s, f"{x} + 2", y, 1.75, "left")
    for s, (x, y) in zip(("RST", "BOOT"), BUTTONS):
        text(s, x, f"{y} + 4", 2.2)
    for s, x in (("2A", 8.7), ("2B", 12.2), ("1A", 15.7), ("1B", 19.2), ("+", 24.75), ("-", 28.25)):
        text(s, x, 1.5, 1.5)
    extrude("글자 새김", "1", "cut", b)
    side_openings(b)
    sketch("안테나 구멍 스케치", "XZ", "pcb_l + gap - 1")
    circles([("ant_x", "-ant_z")], "ant_d")
    cmd("sketch.line", points=[["ant_x - ant_d/2", "-(ant_z + ant_flat)"], ["ant_x + ant_d/2", "-(ant_z + ant_flat)"]])
    extrude("안테나 D 구멍", "wall + 2", "cut", b, profiles=[{"point": [V["ant_x"], -V["ant_z"]]}])


for n, v, c in PARAMS:
    cmd("parameters.add", name=n, expression=f"{v} mm", comment=c)
for n, e, c in DERIVED:
    cmd("parameters.add", name=n, expression=e, comment=c)
for n in ("gap", "wall", "fit", "inner_h", "post_pilot", "usb_x", "usb_w", "usb_h", "term_z0", "term_z1", "ant_x", "ant_z"):
    cmd("parameters.favorite", name=n)
base()
lid()
cmd("body.print_face", body="Base", point=[V["pcb_w"] / 2, V["pcb_l"] / 2, V["z_bot"]])
cmd("body.print_face", body="Lid", point=[V["pcb_w"] / 2, V["pcb_l"] / 2, V["z_top"]])
cmd("appearance.assign", bodies=["Base"], color="#40474f")
cmd("appearance.assign", bodies=["Lid"], color="#d0d4da")

out = Path(__file__).resolve().parent / "case_build.json"
out.write_text(json.dumps({"commands": cmds}, ensure_ascii=False, indent=1), encoding="utf-8")
print(out.name, len(cmds), "commands")

"""보드 STEP, 안테나 커넥터, USB 플러그와 케이스의 간섭 검사.

사용: python check.py <Mainboard.step> [base|lid]
"""
import sys
import cadquery as cq
import case as c


def fixtures():
    """STEP에 없는 물체: 1.6 mm PCB(홀 포함), 안테나 커넥터, USB 플러그 몰딩, 나사 머리"""
    pcb = c.slab(0, -c.PCB_T, 0)
    for x, y in c.HOLES:
        pcb = pcb.cut(c.cyl(x, y, -5, 5, 3.2))
    wall_in, wall_out = c.PCB_L + c.GAP, c.PCB_L + c.GAP + c.WALL
    def ycyl(d, y0, y1):
        return cq.Workplane("XZ", origin=(c.ANT_X, y1, c.ANT_Z)).circle(d / 2).extrude(y1 - y0)
    thread = ycyl(6.25, wall_in, wall_in + 11).cut(
        c.box(c.ANT_X - 5, c.ANT_X + 5, wall_in - 1, wall_in + 12, c.ANT_Z - 3.125 + 5.85, c.ANT_Z + 5))
    # 육각은 방향과 상관없도록 외접원으로 검사
    hexa = ycyl(8 / 0.866, wall_in - 2, wall_in)
    boot = ycyl(4.0, wall_in - 14, wall_in - 2)
    knurl = ycyl(10.0, wall_out + 3, wall_out + 13)
    usb = c.box(c.USB_X - 6.2, c.USB_X + 6.2, c.PCB_L, c.PCB_L + 20, c.USB_Z - 3.25, c.USB_Z + 3.25).edges("|Y").fillet(2.5)
    return {"PCB 1.6": pcb, "ANT thread": thread, "ANT hex": hexa, "ANT boot": boot,
            "ANT knurl": knurl, "USB plug": usb}


def board_solids(path):
    out = []
    for s in cq.importers.importStep(path).solids().vals():
        b = s.BoundingBox()
        if b.xlen > 36 and b.ylen > 67:
            continue  # 두께가 0.41 mm인 기판은 fixtures()의 1.6 mm 기판으로 대신함
        out.append(s.translate(cq.Vector(-3, -5, 0)))
    return out


_boxes = {}


def bbox(shape):
    """경계 상자를 한 번만 계산 (CadQuery의 BoundingBox는 호출할 때마다 정밀 계산)"""
    if id(shape) not in _boxes:
        _boxes[id(shape)] = (shape, shape.BoundingBox())
    return _boxes[id(shape)][1]


ENVELOPE = c.box(0, c.PCB_W, 0, c.PCB_L, -4, 9).val()


def label(s):
    b = bbox(s)
    return f"x {b.xmin:.1f}..{b.xmax:.1f} y {b.ymin:.1f}..{b.ymax:.1f} z {b.zmin:.1f}..{b.zmax:.1f}"


if __name__ == "__main__":
    parts = {"base": c.make_base().val(), "lid": c.make_lid().val()}
    only = sys.argv[2] if len(sys.argv) > 2 else None
    fx = {k: v.val() for k, v in fixtures().items()}
    solids = board_solids(sys.argv[1])
    bad = 0
    for s in solids:
        b, e = bbox(s), bbox(ENVELOPE)
        assert (b.xmin > e.xmin - .01 and b.xmax < e.xmax + .01 and b.ymin > e.ymin - .01 and b.ymax < e.ymax + .01
                and b.zmin > e.zmin and b.zmax < e.zmax), "PCB 외곽 밖의 부품: " + label(s)

    def hit(a, b):
        p, q = bbox(a), bbox(b)
        if (p.xmin > q.xmax or q.xmin > p.xmax or p.ymin > q.ymax or q.ymin > p.ymax
                or p.zmin > q.zmax or q.zmin > p.zmax):
            return 0.0
        return a.intersect(b).Volume()

    v = hit(parts["base"], parts["lid"])
    print(f"base/lid overlap {v:.3f} mm3"); bad += v > 0.01
    for pn, p in parts.items():
        if only and pn != only:
            continue
        for n, f in fx.items():
            v = hit(p, f)
            print(f"{pn} / {n}: overlap {v:.3f} mm3, gap {p.distance(f):.2f} mm", flush=True); bad += v > 0.01
        # 보드 부품은 모두 PCB 외곽 안에 있으므로, 그 영역의 케이스 조각만 비교해도 결과가 같음
        pieces = p.intersect(ENVELOPE).Solids()
        hits = [(v, s) for s in solids for q in pieces if (v := hit(q, s)) > 0.001]
        bad += len(hits)
        print(f"{pn} / board parts: {len(solids)} solids x {len(pieces)} pieces, {len(hits)} overlap", flush=True)
        for v, s in hits:
            print("   ", f"{v:.3f}", label(s))
    for n in ("ANT hex", "ANT boot", "ANT thread"):
        hits = [(v, s) for s in solids if (v := hit(fx[n], s)) > 0.001]
        bad += len(hits)
        print(f"{n} / board parts: {len(hits)} overlap", [label(s) for _, s in hits])
    print(f"ANT knurl / USB plug gap {fx['ANT knurl'].distance(fx['USB plug']):.2f} mm")
    print("OK" if not bad else f"FAIL: {bad}")
    sys.exit(bool(bad))

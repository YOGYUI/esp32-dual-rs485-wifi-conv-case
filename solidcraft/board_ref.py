"""보드 STEP을 케이스 좌표로 옮긴 확인용 모델(board_ref.step)을 만듭니다.

사용: python board_ref.py <Mainboard.step>   (CadQuery 필요)
STEP의 기판은 두께 0.41 mm에 홀이 없으므로 1.6 mm 기판으로 바꾸고, 안테나를 더합니다.
"""
import sys
from pathlib import Path
import cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import case as c
import check

COLORS = {"CON": (0.15, 0.5, 0.25), "J": (0.75, 0.76, 0.78), "U": (0.2, 0.2, 0.22), "SW": (0.3, 0.3, 0.32),
          "D": (0.25, 0.25, 0.28), "R": (0.12, 0.12, 0.14), "C": (0.72, 0.6, 0.42), "L": (0.4, 0.4, 0.42)}


def components(path):
    """최상위 부품의 이름과 형상"""
    doc = TDocStd_Document(TCollection_ExtendedString("board"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.ReadFile(path)
    reader.Transfer(doc)
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots, parts = TDF_LabelSequence(), TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    tool.GetComponents_s(roots.Value(1), parts)
    for i in range(1, parts.Length() + 1):
        label, ref, name = parts.Value(i), TDF_Label(), TDataStd_Name()
        tool.GetReferredShape_s(label, ref)
        ref.FindAttribute(TDataStd_Name.GetID_s(), name)
        yield name.Get().ToExtString(), cq.Shape.cast(tool.GetShape_s(label))


asm = cq.Assembly(name="Board")
count = 0
for name, shape in components(sys.argv[1]):
    if name == "Board":
        continue
    # 형상은 복사하지 않고 위치만 바꿔, 같은 부품이 파일에 한 번만 저장되게 함
    loc = cq.Location(cq.Vector(-3, -5, 0)) * shape.location()
    color = COLORS.get(name.rstrip("0123456789"), (0.5, 0.5, 0.5))
    asm.add(shape.located(cq.Location()), loc=loc, name=name, color=cq.Color(*color))
    count += 1
fx = check.fixtures()
asm.add(fx["PCB 1.6"], name="PCB", color=cq.Color(0.08, 0.35, 0.2))
connector = fx["ANT thread"].union(fx["ANT hex"])
asm.add(connector, name="ANT_connector", color=cq.Color(0.85, 0.65, 0.25))


def along_y(d0, d1, y0, y1):
    w = cq.Workplane("XZ", origin=(c.ANT_X, y0, c.ANT_Z)).circle(d0 / 2)
    return w.workplane(offset=-(y1 - y0)).circle(d1 / 2).loft()


y = c.PCB_L + c.GAP + c.WALL + 3      # 벽 바깥 와셔와 너트 두께 약 3 mm
antenna = along_y(10, 10, y, y + 21).union(along_y(9.2, 7.9, y + 21, y + 60)).union(along_y(7.9, 7.9, y + 60, y + 109))
antenna = antenna.cut(cq.Workplane("XZ", origin=(c.ANT_X, y - 1, c.ANT_Z)).circle(3.3).extrude(-9))
asm.add(antenna, name="ANT_antenna", color=cq.Color(0.1, 0.1, 0.11))
asm.export(str(HERE / "board_ref.step"), write_pcurves=False)
print(count, "board components")

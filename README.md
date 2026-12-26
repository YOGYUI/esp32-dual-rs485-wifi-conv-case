# esp32-dual-rs485-wifi-conv-case

[ESP32-C5 듀얼 RS485-WiFi 컨버터](https://github.com/YOGYUI/esp32-dual-rs485-wifi-conv) 보드(37 × 68 mm, 두께 1.6 mm)의 3D 프린터용 케이스입니다.
외형은 42 × 73 × 21.1 mm이고 상판과 하판으로 나뉩니다.

![케이스](solidcraft/preview.png)

> 초안입니다. 실제 출력과 조립은 아직 확인하지 않았습니다.

## 출력

| 파일 | 부품 |
|---|---|
| `print/base.stl` | 하판 |
| `print/lid.stl` | 상판 (윗면이 바닥을 향하게 놓여 있음) |

- 단위는 mm이고, 출력 방향으로 놓여 있으니 돌리지 않습니다.
- 권장: PETG, 노즐 0.4 mm, 레이어 0.2 mm, 벽 4줄, 채움 20~30 %
- 상판의 단자 구멍(폭 약 25 mm)에는 서포트가 필요할 수 있습니다.

조립에는 M3×12 플라스틱용 태핑 나사 4개와 안테나(Waveshare ORD-CM4-ANTENNA)가 필요합니다.

## 수정

원본은 `solidcraft/case.sc`이며 [SolidCraft](https://solidcraft.io) 0.73.0으로 만들었습니다. 치수는 변수로 되어 있습니다.

| 변수 | 의미 |
|---|---|
| `gap` | PCB와 벽 사이 틈 |
| `fit` | 상판과 하판 턱 사이 공차 |
| `post_pilot` | 나사 밑구멍 지름 |
| `usb_x`, `usb_z`, `usb_w`, `usb_h` | USB-C 구멍 |
| `term_z0`, `term_z1` | 단자 구멍의 아래, 위 끝 |
| `ant_x`, `ant_z` | 안테나 구멍 위치 |

`inner_h`는 12 mm, `under`는 2.3 mm보다 작게 하지 않습니다. 고친 뒤에는 `print/`의 STL과 `case.step`, `case.3mf`도 다시 내보냅니다.

## 파일

- `solidcraft/case.sc`: 원본 / `case.step`: 다른 CAD용 / `case.3mf`: 두 부품을 한 파일에 담은 출력용
- `solidcraft/build_case.py`: `case.sc`를 처음부터 만드는 스크립트. 직접 고친 내용은 덮어씁니다.
- `solidcraft/board_ref.py`, `assembly_build.json`: 보드 STEP으로 조립 확인용 파일을 만듭니다.
- `case.py`, `check.py`: 같은 형상의 CadQuery 모델과 간섭 검사

보드 STEP과, 보드가 들어간 조립 파일은 이 저장소에 없습니다.

## .sc 파일의 변경 내용 보기

```shell
git config diff.solidcraft.textconv "solidcraft-cli textconv"
```

한 번 설정하면 `git diff`에서 바뀐 치수를 글자로 볼 수 있습니다.

## 라이선스

[Apache License 2.0](LICENSE)

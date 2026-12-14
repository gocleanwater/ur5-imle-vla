# 실험 장비

## 로봇팔과 그리퍼

| 장비 | 모델 및 버전 | 확인 근거 |
| --- | --- | --- |
| 로봇팔 | Universal Robots UR5 | 프로젝트 장비 명칭. 로봇 본체와 제어함의 명판상 세부 모델은 확인 필요 |
| 로봇 컨트롤러 소프트웨어 | PolyScope / URSoftware `3.15.8.106339` | 2026-12-07 업데이트 직후 Dashboard Server에서 확인 |
| 안전 프로세서 | URSafetyA `3.5.2`, URSafetyB `3.5.4` | 업데이트 전 티치 펜던트에 표시된 버전. 업데이트 후 버전은 확인 필요 |
| 그리퍼 | Robotiq 2F Adaptive Gripper | 제품 라벨로 시리즈 확인. 세부 모델(2F-85 또는 2F-140), 그리퍼 펌웨어, Robotiq URCap 버전은 확인 필요 |

2026-12-14에 컨트롤러를 다시 조회했으나 응답을 받지 못했다. 위 소프트웨어 버전은 마지막으로 확인한 값이다. [Universal Robots PolyScope 3.15 릴리스 노트](https://www.universal-robots.com/articles/ur/release-notes/release-note-software-version-315xx/) · [Robotiq 2F 매뉴얼](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_UR_PDF_20210623.pdf)

## 카메라와 마운트

- **카메라 모델** · Arducam **B044601**. 마운트 설계에 사용한 모델이며, 설치된 카메라의 펌웨어 버전은 확인이 필요하다.
- **제조사 사양** · 8 MP 컬러 USB UVC 카메라 모듈, 3264 × 2448, 광각 M12 렌즈, HDR 지원. [Arducam 제품 사양](https://www.arducam.com/8mp-imx179-usb-camera-module-with-wide-angle-115h-m12-lens-for-windows-linux-android-and-mac-os.html)
- **출력용 마운트** · 앞 클램프, 하단 클램프, 뒤쪽 프레임. [STL 파일 3개](camera-mount/stl/)

## 시뮬레이션 서버

2026-12-14에 서버에서 확인한 사양이다.

| 항목 | 사양 |
| --- | --- |
| 운영체제 | Ubuntu 24.04.5 LTS, x86_64 |
| Linux 커널 | `7.0.0-44-generic` |
| CPU | AMD Ryzen 7 PRO 4750G, 8코어 16스레드 |
| 메모리 | OS 인식 기준 약 31 GiB |
| GPU | NVIDIA TITAN RTX 24 GiB, NVIDIA TITAN X (Pascal) 12 GiB |
| NVIDIA 드라이버 | `580.196.07` |
| 스토리지 | NVMe 디스크 931.5 GiB |

Franka의 LIBERO 평가에는 TITAN RTX를 사용했다. [시뮬레이션 영상](../simulation/franka/videos/)

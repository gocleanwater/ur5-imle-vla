# 실험 장비

## 로봇팔과 그리퍼

| 장비 | 모델 및 버전 |
| --- | --- |
| 로봇팔 | Universal Robots UR5. 명판상 세부 모델 확인 필요 |
| 로봇 컨트롤러 소프트웨어 | PolyScope / URSoftware `3.15.8.106339` |
| 안전 프로세서 | URSafetyA `3.5.2`, URSafetyB `3.5.4` |
| 그리퍼 | Robotiq 2F Adaptive Gripper. 세부 모델(2F-85 또는 2F-140) 확인 필요 |
| 그리퍼 펌웨어 | `GC3-1.6.9` (2026-12-14 조회) |
| 그리퍼 드라이버 | `DCU-2.0.0` (2026-12-14 조회). PolyScope에 설치된 Robotiq URCap 패키지 버전은 별도 확인 필요 |

[Universal Robots PolyScope 3.15 릴리스 노트](https://www.universal-robots.com/articles/ur/release-notes/release-note-software-version-315xx/) · [Robotiq 2F 매뉴얼](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_UR_PDF_20210623.pdf)

## 카메라와 마운트

- **카메라 모델** · Arducam **B044601**. 마운트 설계에 사용한 모델이며, 설치된 카메라의 펌웨어 버전은 확인이 필요하다.
- **제조사 사양** · 8 MP 컬러 USB UVC 카메라 모듈, 3264 × 2448, 광각 M12 렌즈, HDR 지원. [Arducam 제품 사양](https://www.arducam.com/8mp-imx179-usb-camera-module-with-wide-angle-115h-m12-lens-for-windows-linux-android-and-mac-os.html)
- **출력용 마운트** · 앞 클램프, 하단 클램프, 뒤쪽 프레임. [STL 파일 3개](camera-mount/stl/)

## 시뮬레이션 서버

IMLE-VLA 시뮬레이션 및 추론에 사용하는 서버 구성이다.

| 항목 | 사양 |
| --- | --- |
| 운영체제 | Ubuntu 24.04.5 LTS, x86_64 |
| Linux 커널 | `7.0.0-44-generic` |
| CPU | AMD Ryzen 7 PRO 4750G, 8코어 16스레드 |
| 메모리 | 32 GB (8 GB 모듈 4개) |
| 추론용 GPU | NVIDIA TITAN RTX 24 GB |
| NVIDIA 드라이버 | `580.196.07` |
| 스토리지 | NVMe 디스크 931.5 GiB |

Franka의 LIBERO 평가에는 TITAN RTX를 사용했다. [시뮬레이션 영상](../simulation/franka/videos/)

# 실험 장비

[← 처음으로](../README.md)

- [로봇팔과 그리퍼](#로봇팔과-그리퍼)
- [카메라와 마운트](#카메라와-마운트)
- [추론 서버](#추론-서버)
- [학습 서버](#학습-서버)
- [연구실 사진](#연구실-사진)

## 로봇팔과 그리퍼

| 장비 | 모델 및 버전 |
| --- | --- |
| 로봇팔 | Universal Robots UR5 (CB-Series) |
| 로봇팔 명판 | 제조일 2021-05-07, 본체 18.4 kg, IP54, 최대 가반하중 5 kg, 최대 도달 거리 850 mm |
| 로봇 컨트롤러 소프트웨어 | PolyScope / URSoftware `3.15.8.106339` |
| 안전 프로세서 | URSafetyA `3.5.2`, URSafetyB `3.5.4` |
| 그리퍼 | Robotiq 2F-85 Adaptive Gripper |
| 그리퍼 펌웨어 | `GC3-1.6.9` |
| 그리퍼 드라이버 | `DCU-2.0.0` |

본체 명판에서 모델명 `UR5`와 제원을 확인했습니다. CB-Series 구분은 티치 펜던트에 표시된 PolyScope 3.x 버전을 근거로 적었습니다.

**참고 문서** · [PolyScope 3.15 릴리스 노트](https://www.universal-robots.com/articles/ur/release-notes/release-note-software-version-315xx/) · [Robotiq 2F 매뉴얼](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_UR_PDF_20210623.pdf)

## 카메라와 마운트

### 카메라

[손목·외부 카메라 배치와 IMLE-VLA 관측 구성](camera-observations.md)

| 항목 | 제조사 사양 |
| --- | --- |
| 모델 | Arducam **B044601** |
| 방식 | 8 MP 컬러 USB UVC 카메라 모듈 |
| 최대 해상도 | 3264 × 2448 |
| 렌즈 | 광각 M12 (수평 85°, 수직 65°) |
| HDR | 지원 |

**참고 문서** · [Arducam 제품 사양](https://www.arducam.com/8mp-imx179-usb-camera-module-with-wide-angle-115h-m12-lens-for-windows-linux-android-and-mac-os.html)

### 출력용 부품

| 미리보기 | 부품 | 크기 (mm) |
| :-: | --- | --- |
| <img src="../assets/mount-front-clamp-35mm.png" width="200" alt="20° 기울인 앞 클램프 3D 모델"> | **앞 클램프 (20°)**<br>[`front_clamp_35mm_tilt20_inward_flat.stl`](camera-mount/stl/front_clamp_35mm_tilt20_inward_flat.stl) | 111.2 × 95.3 × 25.5 |
| <img src="../assets/mount-lower-clamp.png" width="200" alt="하단 클램프 3D 모델"> | **하단 클램프**<br>[`lower_clamp.stl`](camera-mount/stl/lower_clamp.stl) | 111.2 × 44.3 × 18.0 |
| <img src="../assets/mount-rear-frame-35mm.png" width="200" alt="뒤쪽 프레임 3D 모델"> | **뒤쪽 프레임**<br>[`rear_frame_35mm.stl`](camera-mount/stl/rear_frame_35mm.stl) | 62.9 × 46.9 × 6.0 |

STL에는 단위 정보가 없으므로 슬라이서에서 **mm**로 불러오세요. 크기는 STL 파일의 외곽 치수입니다.

## 추론 서버

IMLE-VLA 추론에 사용하는 서버입니다.

| 항목 | 사양 |
| --- | --- |
| 추론용 GPU | NVIDIA TITAN RTX 24 GB |
| NVIDIA 드라이버 | `580.196.07` |
| CPU | AMD Ryzen 7 PRO 4750G, 8코어 16스레드 |
| 메모리 | 32 GB (8 GB × 4) |
| 스토리지 | NVMe 931.5 GiB |
| 운영체제 | Ubuntu 24.04.5 LTS, x86_64 |
| Linux 커널 | `7.0.0-44-generic` |

## 학습 서버

시뮬레이션 시연으로 IMLE-VLA를 학습하고 시험하는 연구실 공용 서버입니다. GPU마다 Docker 컨테이너를 하나씩 두고 학습과 시험을 나눠 돌립니다.

| 항목 | 사양 |
| --- | --- |
| 학습용 GPU | NVIDIA GeForce RTX 5090 32 GB × 2 (공용 서버라 다른 사용자가 쓰면 비켜 줌) |
| NVIDIA 드라이버 | `570.211.01` (CUDA 12.8) |
| CPU | AMD Ryzen 9 9950X, 16코어 32스레드 |
| 메모리 | 64 GB |
| 스토리지 | NVMe 3.6 TB, 홈 폴더는 연구실 NAS |
| 운영체제 | Ubuntu 24.04.2 LTS, x86_64 |
| Linux 커널 | `6.17.0-35-generic` |
| 학습 환경 | Docker, `pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel` (PyTorch 2.7.1 + CUDA 12.8) |

RTX 5090(Blackwell, `sm_120`)은 CUDA 12.8 이상으로 빌드된 PyTorch가 필요합니다.

## 연구실 사진

실물 UR5와 Push-T 작업대의 현재 배치입니다. 사진을 누르면 전체 크기 사진이 열립니다. 위치 정보는 제거했습니다.
시뮬레이션의 연구실 배경에는 이전 배치 사진에서 잘라낸 탁자·바닥·벽 무늬를 사용했습니다.

<table>
  <tbody>
  <tr>
    <td align="center"><strong>외부 카메라 설치 쪽</strong><br /><a href="photos/robot_front_scene_camera.jpeg"><img src="../assets/lab/robot_front_scene_camera.jpg" width="240" alt="외부 카메라 설치 쪽에서 본 연구실 배치" /></a></td>
    <td align="center"><strong>왼쪽 앞 대각선</strong><br /><a href="photos/robot_front_left_diagonal.jpeg"><img src="../assets/lab/robot_front_left_diagonal.jpg" width="240" alt="왼쪽 앞 대각선에서 본 연구실 배치" /></a></td>
    <td align="center"><strong>오른쪽 앞 대각선</strong><br /><a href="photos/robot_front_right_diagonal.jpeg"><img src="../assets/lab/robot_front_right_diagonal.jpg" width="240" alt="오른쪽 앞 대각선에서 본 연구실 배치" /></a></td>
  </tr>
  <tr>
    <td align="center"><strong>뒤</strong><br /><a href="photos/robot_back.jpeg"><img src="../assets/lab/robot_back.jpg" width="240" alt="뒤에서 본 연구실 배치" /></a></td>
    <td align="center"><strong>왼쪽</strong><br /><a href="photos/robot_left.jpeg"><img src="../assets/lab/robot_left.jpg" width="240" alt="왼쪽에서 본 연구실 배치" /></a></td>
    <td align="center"><strong>오른쪽</strong><br /><a href="photos/robot_right.jpeg"><img src="../assets/lab/robot_right.jpg" width="240" alt="오른쪽에서 본 연구실 배치" /></a></td>
  </tr>
  <tr>
    <td align="center"><strong>왼쪽 뒤 대각선</strong><br /><a href="photos/robot_back_left_diagonal.jpeg"><img src="../assets/lab/robot_back_left_diagonal.jpg" width="240" alt="왼쪽 뒤 대각선에서 본 연구실 배치" /></a></td>
    <td align="center"><strong>오른쪽 뒤 대각선</strong><br /><a href="photos/robot_back_right_diagonal.jpeg"><img src="../assets/lab/robot_back_right_diagonal.jpg" width="240" alt="오른쪽 뒤 대각선에서 본 연구실 배치" /></a></td>
    <td align="center"><strong>작업대 바닥 뷰</strong><br /><a href="photos/workspace_top_view.jpeg"><img src="../assets/lab/workspace_top_view.jpg" width="240" alt="위에서 본 작업대와 초록색 T 목표 영역" /></a></td>
  </tr>
  </tbody>
</table>

탁자 표면: [1](photos/table_0.jpeg) · [2](photos/table_1.jpeg) · [3](photos/table_3.jpeg) · [4](photos/table_4.jpeg)

## 확인이 필요한 항목

- [ ] **Robotiq URCap 패키지 버전** · 티치 펜던트의 **로봇 설정 → URCaps** 목록에서 Robotiq 항목의 버전 확인. 위 그리퍼 펌웨어와 드라이버 버전은 장치에서 별도로 조회한 값입니다. [Universal Robots CB3 URCaps 안내](https://docs.universal-robots.com/Universal_Robots_ROS2_Documentation/doc/ur_client_library/doc/setup/robot_setup.html)
- [ ] **Arducam B044601 펌웨어 버전** · 2026-12-16 손목 카메라에서 읽은 `bcdDevice 1.00`은 USB 장치 릴리스 번호입니다. Arducam이 공개한 USB 2.0 UVC 설정 도구는 장치 이름과 일련번호를 다룹니다. 설치된 펌웨어 빌드 버전은 B044601용 조회 절차를 제조사에 확인해야 합니다. [Arducam UVC 설정 도구 안내](https://docs.arducam.com/UVC-Camera/UVC-Camera-Configuration-Guide/) · [USB 장치 디스크립터 설명](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-device-descriptors)

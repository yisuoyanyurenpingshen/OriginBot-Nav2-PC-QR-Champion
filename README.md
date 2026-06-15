# OriginBot-Nav2-PC-QR-Champion

> 基于 **OriginBot / RDK X5 / ROS2 Humble / Nav2** 的智能机器人比赛冠军方案。  
> 本项目采用 **Nav2 自主导航 + 上位机二维码识别 + waypoint 任务状态机**，最终在比赛中取得 **第一名**。

---

## 1. 项目简介

本项目面向 OriginBot 智慧医疗 / 智能机器人赛项。机器人需要在已知地图中完成自主导航、二维码识别、方向判断、任务区域绕行和最终返回。

比赛二维码内容为四位数字，方向规则如下：

```text
最后一位为奇数 -> 顺时针 clockwise
最后一位为偶数 -> 逆时针 anticlockwise
```

示例：

```text
9697 -> 7 是奇数 -> 顺时针
7638 -> 8 是偶数 -> 逆时针
```

在实际调试中，我们发现二维码识别是整套系统中最不稳定的一环。它会受到相机曝光、对焦、运动模糊、二维码距离、二维码白边、图像压缩、ROS2 图像话题类型混乱等因素影响。  
因此，最终方案没有把所有视觉解码逻辑都塞进小车主程序，而是采用了 **上位机二维码识别方案**。

---

## 2. 最终方案

本项目最终采用两个核心程序：

```text
小车任务代码：nav2_mission_node_pc_photo_20s.py
电脑上位机代码：pc_qr_http_server.py
```

整体流程如下：

```text
小车启动
  ↓
Nav2 导航到 QR_POINT
  ↓
小车原地转动搜索 20 秒
  ↓
小车持续把摄像头 JPEG 图像上传给电脑
  ↓
电脑端使用 ZBar / OpenCV 解码二维码
  ↓
电脑返回二维码内容，例如 7638
  ↓
小车根据最后一位奇偶判断顺/逆时针
  ↓
执行对应 waypoint 路线
  ↓
完成任务并返回
```

该方案的核心思想是：

```text
小车端：负责导航、状态机、路线执行
电脑端：负责二维码解码和图像调试
```

这样可以避免二维码解码阻塞小车主循环，提高整车运行稳定性。

---

## 3. 系统架构

```text
OriginBot 小车
├── ROS2 Humble / TROS
├── Nav2 / AMCL / 地图导航
├── nav2_mission_node.py
├── 到达 QR_POINT 后原地搜索 20 秒
├── 持续上传摄像头 JPEG 图像到电脑
└── 根据电脑返回的二维码结果选择路线

电脑上位机
├── pc_qr_http_server.py
├── 接收小车上传的 JPEG 图像
├── 优先使用 pyzbar / ZBar 解码
├── 失败后使用 OpenCV QRCodeDetector 兜底
└── 返回 JSON 结果给小车
```

---

## 4. 仓库结构

```text
OriginBot-Nav2-PC-QR-Champion/
├── README.md
├── .gitignore
├── pc_tools/
│   └── pc_qr_http_server.py
├── docs/
│   ├── images/
│   │   ├── robot.jpg
│   │   ├── pc_qr_server.png
│   │   ├── route_map.png
│   │   └── first_place.jpg
│   └── debug_history.md
├── maps/
│   ├── originbot_competition_map.yaml
│   └── originbot_competition_map.pgm
└── ros2_ws/
    └── src/
        └── originbot_nav2_competition/
            ├── config/
            │   └── originbot_nav2_competition.yaml
            ├── launch/
            │   └── nav2_competition.launch.py
            ├── originbot_nav2_competition/
            │   ├── __init__.py
            │   ├── nav2_mission_node.py
            │   └── publish_initial_pose.py
            ├── resource/
            ├── scripts/
            ├── sounds/
            ├── tools/
            ├── package.xml
            ├── setup.cfg
            └── setup.py
```

### 文件夹说明

| 路径 | 说明 |
|---|---|
| `README.md` | 项目介绍、环境配置、启动流程、调试方法和方案总结 |
| `.gitignore` | 忽略 ROS2 编译产物、缓存文件和调试图片 |
| `pc_tools/` | 电脑上位机工具代码 |
| `pc_tools/pc_qr_http_server.py` | 电脑端二维码 HTTP 解码服务 |
| `docs/` | 项目文档、演示图片、调试记录和比赛截图 |
| `docs/images/` | 机器人照片、路线图、上位机截图、获奖截图 |
| `maps/` | 比赛地图文件 |
| `ros2_ws/src/originbot_nav2_competition/` | 自定义 ROS2 比赛任务功能包 |
| `config/` | Nav2 参数配置 |
| `launch/` | Nav2 启动文件 |
| `originbot_nav2_competition/nav2_mission_node.py` | 主任务状态机与比赛逻辑 |
| `originbot_nav2_competition/publish_initial_pose.py` | 发布 AMCL 初始位姿 |
| `sounds/` | 顺时针、逆时针、任务完成等语音文件 |
| `tools/` | 辅助调试工具脚本 |

---

## 5. 运行环境

### 5.1 小车端环境

| 项目 | 说明 |
|---|---|
| 机器人平台 | OriginBot / OriginCar |
| 主控平台 | RDK X5 |
| 系统环境 | TROS / Ubuntu 系统 |
| ROS 版本 | ROS2 Humble |
| 导航框架 | Nav2 |
| 定位方式 | AMCL |
| 编程语言 | Python 3 |
| 传感器 | Camera、LiDAR、IMU |
| 控制话题 | `/cmd_vel` |
| 图像话题 | `/image` |
| 二维码结果话题 | `/qr_code_result` |

### 5.2 电脑端环境

| 项目 | 说明 |
|---|---|
| 系统 | Windows / Linux |
| 编程语言 | Python 3 |
| 二维码解码 | pyzbar / ZBar |
| 兜底解码 | OpenCV QRCodeDetector |
| 通信方式 | HTTP |
| 默认端口 | `8899` |

电脑端安装依赖：

```bash
pip install opencv-python numpy pyzbar
```

如果 Windows 上 `pyzbar` 报 ZBar DLL 相关错误，可以安装对应的 ZBar 运行库；如果暂时无法安装，也可以先依赖 OpenCV 兜底解码。

---

## 6. 核心文件说明

### 6.1 小车任务节点

```text
ros2_ws/src/originbot_nav2_competition/originbot_nav2_competition/nav2_mission_node.py
```

主要功能：

- 等待 Nav2 action server；
- 等待终端手动回车启动；
- 导航到 QR_POINT；
- 进入 QR_SEARCH 状态；
- 原地搜索 / 转动 20 秒；
- 后台线程持续上传最新 JPEG 图像到电脑；
- 接收电脑端二维码识别结果；
- 根据二维码最后一位判断顺/逆时针；
- 构建并执行 waypoint 路线；
- 处理导航超时、失败跳点和返回逻辑。

关键参数：

```python
USER_DEFAULT_DIRECTION = 'anticlockwise'

USER_PC_QR_ENABLE = True
USER_PC_QR_URL = 'http://PC_IP:8899/qr'

USER_PC_QR_UPLOAD_INTERVAL_SEC = 0.30
USER_PC_QR_HTTP_TIMEOUT_SEC = 0.55
USER_PC_QR_DECIDE_AFTER_FULL_SEARCH = True
USER_QR_SEARCH_TIMEOUT_SEC = 20.0
```

### 6.2 电脑二维码 HTTP 服务

```text
pc_tools/pc_qr_http_server.py
```

主要功能：

- 在电脑端启动 HTTP 服务；
- 接收小车发送的 JPEG 图像；
- 优先使用 ZBar / pyzbar 解码；
- 失败时使用 OpenCV QRCodeDetector 兜底；
- 保存最近一帧图像用于调试；
- 将解码结果以 JSON 格式返回给小车。

返回示例：

```json
{
  "decoded": true,
  "text": "7638",
  "method": "zbar:center_85",
  "cost_ms": 12.3
}
```

---

## 7. 编译与部署

### 7.1 小车端放置功能包

将功能包放到小车工作空间：

```text
/root/ros2_ws/src/originbot_nav2_competition
```

### 7.2 编译 ROS2 包

```bash
cd /root/ros2_ws
source /opt/tros/humble/setup.bash
source /root/ros2_ws/install/setup.bash

python3 -m py_compile /root/ros2_ws/src/originbot_nav2_competition/originbot_nav2_competition/nav2_mission_node.py
colcon build --packages-select originbot_nav2_competition --symlink-install
source install/setup.bash
```

### 7.3 配置电脑 IP

编辑小车任务节点：

```bash
nano /root/ros2_ws/src/originbot_nav2_competition/originbot_nav2_competition/nav2_mission_node.py
```

修改：

```python
USER_PC_QR_URL = 'http://YOUR_PC_IP:8899/qr'
```

示例：

```python
USER_PC_QR_URL = 'http://192.168.108.123:8899/qr'
```

---

## 8. 启动流程

### 8.1 电脑端启动二维码服务

在电脑端：

```bash
cd pc_tools
python pc_qr_http_server.py
```

正常输出：

```text
PC QR HTTP server listening: http://0.0.0.0:8899/qr
```

### 8.2 小车端启动底盘、雷达、IMU、相机

小车终端 1：

```bash
source /opt/tros/humble/setup.bash
source /root/ros2_ws/install/setup.bash

ros2 launch originbot_bringup originbot.launch.py use_lidar:=true use_imu:=true use_camera:=true
```

### 8.3 启动 Nav2

小车终端 2：

```bash
source /opt/tros/humble/setup.bash
source /root/ros2_ws/install/setup.bash

ros2 launch originbot_nav2_competition nav2_competition.launch.py \
  map:=/root/ros2_ws/maps/originbot_competition_map.yaml
```

### 8.4 发布初始位姿

小车终端 3：

```bash
source /opt/tros/humble/setup.bash
source /root/ros2_ws/install/setup.bash

ros2 run originbot_nav2_competition publish_initial_pose
```

### 8.5 启动任务节点

小车终端 4：

```bash
source /opt/tros/humble/setup.bash
source /root/ros2_ws/install/setup.bash

ros2 run originbot_nav2_competition nav2_mission_node
```

终端出现启动提示后，按 **Enter** 开始任务。

---

## 9. 运行日志示例

小车到达二维码点：

```text
Goal reached: QR_POINT
Enter QR_SEARCH reason=QR_POINT reached but no QR yet.
Robot will rotate/search for 20.0s and upload photos to PC.
```

电脑识别成功：

```text
[PC_QR] DECODED text=[7638] method=zbar:center_85 cost=12.3ms
```

小车收到电脑结果：

```text
PC_QR HTTP decoded text=[7638] method=zbar:center_85
PC_QR pending result saved: text=[7638]
```

小车开始执行路线：

```text
decoded=YES source=PC_HTTP_QR_READER
qr_text=[7638]
direction=anticlockwise(逆时针)
Start Nav2 mission route: direction=anticlockwise
```

---

## 10. 方向判断规则

```python
digits = [c for c in raw if c.isdigit()]
last_digit = int(digits[-1])
direction = 'clockwise' if last_digit % 2 == 1 else 'anticlockwise'
```

| 二维码 | 最后一位 | 方向 |
|---|---:|---|
| 7638 | 8 | 逆时针 |
| 9697 | 7 | 顺时针 |
| 1234 | 4 | 逆时针 |
| 1235 | 5 | 顺时针 |

---

## 11. 调试方法

### 11.1 检查小车是否能连接电脑

```bash
curl http://YOUR_PC_IP:8899/status
```

如果小车端出现：

```text
PC_QR HTTP send failed: timed out
```

可能原因：

- 电脑 IP 写错；
- 电脑防火墙拦截 `8899` 端口；
- 小车和电脑不在同一局域网；
- 电脑上位机服务没有运行；
- Wi-Fi 延迟过高。

### 11.2 查看电脑端最近一帧图像

电脑端会保存小车最近上传的图片：

```text
pc_qr_debug/last_frame.jpg
```

如果识别失败，先打开这张图检查：

- 二维码是否在画面内；
- 二维码是否太近或太远；
- 图像是否模糊；
- 二维码四周白边是否完整；
- 是否存在反光；
- 是否误拍到其他二维码。

### 11.3 检查 ROS2 话题

小车端：

```bash
ros2 topic list
ros2 topic info /image
ros2 topic echo /qr_code_result
```

---

## 12. 关键设计选择

### 12.1 导航与二维码解码解耦

小车主任务节点保持轻量，只负责：

```text
导航
状态机
路线执行
失败恢复
```

二维码图像解码交给电脑端：

```text
图像接收
二维码解码
调试图保存
结果返回
```

### 12.2 使用 20 秒二维码搜索窗口

小车不是单帧识别失败就直接默认，而是在 QR_POINT：

```text
原地搜索 20 秒
持续上传多帧图像
电脑多次尝试解码
最后统一采用识别结果
```

这样显著提升了实际比赛中的稳定性。

### 12.3 默认方向兜底

如果 20 秒内没有有效二维码结果，小车使用默认方向：

```python
USER_DEFAULT_DIRECTION = 'anticlockwise'
```

这样即使二维码识别失败，机器人也不会停在扫码点。

---

## 13. 项目经验总结

1. 人眼看到二维码，不代表算法一定能解码。
2. 二维码识别非常依赖清晰边缘、完整白边、合适距离和低反光。
3. ROS2 图像话题可能出现同名不同类型的问题，需要谨慎排查。
4. 比赛现场更重视稳定性，而不是理论上最“纯粹”的架构。
5. 将重型视觉任务转移到电脑端，是一个实用且可靠的工程选择。
6. 小车主控逻辑应尽量轻量化、模块化，避免被图像处理阻塞。

---

## 14. 比赛结果

本方案最终稳定完成比赛任务，并取得 **第一名**。

最终系统融合了：

- ROS2 Humble / TROS；
- Nav2 waypoint 自主导航；
- AMCL 定位；
- 上位机二维码解码；
- HTTP 小车-电脑通信；
- 容错方向决策；
- 稳定任务状态机控制。

---

## 15. License

本项目主要用于学习、机器人竞赛实践和技术交流。

如参考或使用本项目，建议注明来源。

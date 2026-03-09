# NodeHost

## 项目概述

本项目为个人使用的轻量级 Node 配置文件托管与在线管理服务，支持通过网页上传配置文件并生成访问链接或扫码导入到 Clash Meta / Clash for Android / V2rayNG 等客户端。

### 核心功能

- **文件上传**：支持 `.yaml`, `.yml`, `.txt` 格式的 Node 配置文件上传
- **二维码生成**：利用 `QRCode`将配置文件内容或下载链接转换为二维码，方便移动端快速访问。
- **Docker 化部署**：提供 `Dockerfile` 与 `docker‑compose.yml`，支持一键构建与运行。

---

## 截图演示

![演示1](docs/1.png)

![演示2](docs/2.png)

---

## 文件结构说明

```md
node-host/
├── data/ # 存储上传的配置文件（宿主机路径: /app/data）
├── templates/ # 前端模板（HTML 文件）
│ ├── index.html # 主页模板
│ └── edit.html # 编辑页面模板
├── static/ # 静态资源目录
│ └── style.css # 通用样式表
├── Dockerfile # Docker 镜像构建配置
├── docker-compose.yml # Docker Compose 部署配置
├── requirements.txt # Python 依赖清单
└── app.py # Flask 主程序入口
```

---

## 环境要求

### 必备工具

- Python
- Flask Web 框架
- qrcode[pil] 二维码生成库

> ⚠️ 环境依赖可通过以下命令一次性安装：

```bash
pip install --no-cache-dir -r requirements.txt
```

---

## 部署方案

### Docker 快速部署

- **构建镜像**

```bash
docker build -t node-host .
```

- **运行容器**

```bash
docker run -d \
  --restart always \
  --name node-host-server \
  -p 5000:5000 \
  -v ./data:/app/data \
  -e TZ=$(cat /etc/timezone) \
  node-host
```

> `$(cat /etc/timezone)`<-- 替换成自己想要的时区

- **访问地址**

```bash
http://<服务器IP>:5000
```

### Docker Compose 部署

- **构建并启动服务**

```bash
docker compose up --build -d
```

- **访问地址**

```bash
http://<服务器IP>:5000
```

---

## 客户端使用指南

### 支持软件

- Clash
- V2rayNG

### 配置导入方式

#### 方式一：Raw 链接导入

```bash
http://<服务器IP>:8000/raw/<文件名>.<后缀>
```

#### 方式二：二维码扫码导入

![二维码示例](docs/qr.png)

> ⚠️ 请确保客户端支持扫码导入功能

---

## 使用流程

1. 访问主页 → 2. 上传配置文件（自动同步至列表）
2. 点击「链接」获取 Raw 地址 → 4. 扫码导入客户端
3. 配置更新时点击「编辑」覆盖文件 → 6. 客户端刷新订阅获取最新内容

---

## 推荐使用场景

- 🏠 局域网环境
- 🔗 ZeroTier / Tailscale 等私网访问

> ❌ 不建议直接暴露公网（需后续添加 Token 验证体系）

---

## 常见问题排查

| 问题描述       | 解决方案                              |
| -------------- | ------------------------------------- |
| 导入链接无效   | 确认使用 Raw 地址，且客户端已刷新订阅 |
| 配置更新未生效 | 客户端存在缓存，请手动刷新或重启软件  |
| 内网访问异常   | 检查服务器 IP 可达性，关闭防火墙限制  |
| 二维码无法识别 | 确认客户端支持扫码导入功能            |

---

## 项目 roadmap

详见 `ROADMAP.md` 文件（包含未来功能规划与开发路线）

## 贡献指南

- **提交 PR**
  - 由于本人技术低，无法有效进行代码审查，请将项目 Fork 到自己的 GitHub 仓库后再做修改

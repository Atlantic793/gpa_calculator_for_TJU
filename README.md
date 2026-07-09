# 同济大学绩点计算器

面向同济大学学生的桌面绩点预估工具。支持五分制绩点计算，可选开启百分制成绩并列预估；可按学期独立保存数据。

## 功能

- **五分制绩点**：优 / 良 / 中 / 及格 / 不及格 → 100% / 80% / 60% / 40% / 0%
- **百分制（可选）**：优 95、良 85、中 75、及格 65、不及格 30
- **单一预估 / 区间预估**：区间模式下同时显示最好打算与最坏打算
- **学期管理**：最多 10 个学期，可新建、重命名、切换；数据本地持久化
- **3.5 预警**：五分制绩点低于 3.5 时红色提示
- **打包为 exe**：可用 `build.bat` 生成单文件可执行程序

## 环境要求

- Windows
- Python 3.8+（需自带 Tkinter，官方安装包一般已包含）

运行程序本身**不需要**安装第三方库。仅在打包 exe 时需要 PyInstaller（见 `requirements.txt`）。

## 快速开始

```bash
python main.py
```

## 打包为 exe

双击运行 `build.bat`，或在项目目录执行：

```bash
python -m pip install -r requirements.txt
python -m PyInstaller --onefile --windowed --name "同济绩点计算器" main.py
```

成功后会在 `dist/` 生成 `同济绩点计算器.exe`，并尝试复制到桌面。

也可将 exe 放到 GitHub Release，方便同学直接下载，无需安装 Python。

## 计算公式

### 五分制绩点

```
加权和 = 实修学分 × 当前绩点 / 5 + Σ(新课学分 × 成绩比例)
预估绩点 = 加权和 / 总学分 × 5
```

### 百分制成绩（开启后）

```
加权和 = 实修学分 × 当前百分制 / 100 + Σ(新课学分 × 对应百分制 / 100)
预估百分制 = 加权和 / 总学分 × 100
```

## 数据存储

学期与预估数据保存在用户目录：

```
%USERPROFILE%\.tongji_gpa_calculator\semesters.json
```

不会写入本仓库。

## 项目结构

```
├── main.py            # Tkinter 界面
├── gpa_core.py        # 计算与学期持久化
├── build.bat          # Windows 一键打包
├── requirements.txt   # 打包依赖（PyInstaller）
├── LICENSE            # MIT
└── README.md
```

## 许可证

本项目采用 [MIT License](LICENSE)。

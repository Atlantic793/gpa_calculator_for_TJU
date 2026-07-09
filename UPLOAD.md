# 上传到 GitHub（自助清单）

本地已准备好开源文件。请按下面步骤自己完成上传。

## 上传前确认

应提交的文件：

- `main.py`
- `gpa_core.py`
- `build.bat`
- `requirements.txt`
- `README.md`
- `LICENSE`
- `.gitignore`

**不要提交**（已被 `.gitignore` 忽略）：

- `build/`、`dist/`、`*.spec`
- `Lib/`、`Scripts/`、`Include/`（本地 Python 环境）
- 个人成绩数据、`*.exe`

## 推荐步骤

### 1. 在 GitHub 新建仓库

1. 打开 https://github.com/new
2. 仓库名建议用英文，例如：`tongji-gpa-calculator`
3. 选 **Public**
4. **不要**勾选 “Add a README / .gitignore / license”（本地已有）
5. 创建仓库

### 2. 本地初始化并推送

在 PowerShell 中：

```powershell
cd "d:\绩点计算器"

git init
git add .gitignore LICENSE README.md main.py gpa_core.py requirements.txt build.bat
git status
# 确认没有 Lib/、build/、dist/

git commit -m "Initial commit: Tongji GPA calculator"

git branch -M main
git remote add origin https://github.com/你的用户名/tongji-gpa-calculator.git
git push -u origin main
```

把 `你的用户名` 和仓库名换成你自己的。

### 3.（可选）发布 exe

1. 运行 `build.bat` 生成 exe  
2. 仓库页 → **Releases** → **Create a new release**  
3. 上传 `同济绩点计算器.exe`  
4. 在 README 的 Releases 链接处补充下载说明  

### 4. LICENSE 署名

打开 `LICENSE`，把 `Copyright (c) 2026` 改成你的名字，例如：

```text
Copyright (c) 2026 YourName
```

然后重新 commit 一次即可。

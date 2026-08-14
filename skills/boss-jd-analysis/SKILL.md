# BOSS 职位详情提取与分析 (Skill)

用于从 BOSS 直聘职位链接提取详情、分析岗位稳定性，并生成手机 UI 风格报告提交到 Git 仓库。

## 适用场景

用户提供 m.zhipin.com 职位链接，要求：提取详情、判断是否外包/稳定性、对比多个意向、生成 md 报告并提交到 GitHub/Gitee。

## 重要限制

BOSS 直聘详情接口存在风控（`code:37 您的环境存在异常`），无法在服务器侧直接抓取。
必须由用户在已登录 BOSS 直聘的浏览器中提供数据，方式二选一：

1. 打开职位链接，浏览器「另存为」保存完整页面为 `.html`，放入 `data/` 目录
2. 打开职位链接，复制页面中的职位描述文本为 `.txt`，放入 `data/` 目录

## 执行流程

### 1. 提取

```bash
python3 main.py extract --source data/意向1.html data/意向2.txt ...
```

### 2. 分析并生成报告

```bash
python3 main.py analyze --source data/意向1.html ...
```

产出：
- `output/raw/意向N_职位名.md`：原始详情（手机 UI 卡片 + 全字段表 + 描述）
- `output/analysis/analysis_compare.md`：多意向对比（稳定性排序 + 分类 + 逐条分析）
- `output/raw/jobs.json`：结构化数据

### 3. 提交到 GitHub

```bash
export BOSS_JD_GIT_TOKEN=<token>
python3 main.py publish --platform github --repo owner/repo --user-name xxx --user-email xxx
```

Token 只通过环境变量传入，禁止写入仓库文件。

## 输出样例（手机 UI 卡片）

```
┌─────────────────────────────────────┐
│  大模型部署工程师                    │
│  25-40K·14薪                        │
│  苏州 / 经验5-10年 / 本科            │
├─────────────────────────────────────┤
│  XX科技有限公司                      │
│  民营 · 计算机软件                  │
├─────────────────────────────────────┤
│  #Python #大模型 #部署               │
└─────────────────────────────────────┘
```

## 判断框架

稳定信号：自动化、设备、视觉/AOI、MES、PLC、智能制造、产线测试、上位机、SCADA、工业 AI、边缘计算、电池/笔记本/硬件测试。
外包信号：驻场、外派、外包、派遣、项目制、交付工程师、实施工程师、人力外包、第三方。
核对项：劳动合同主体、社保基数、实际工作地点、薪资发放方。

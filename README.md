# boss-jd-extractor

BOSS 直聘职位详情提取与稳定性分析工具。从职位链接/详情文件提取完整信息，按稳定性与外包风险分析对比，生成手机 UI 风格 Markdown 报告，并一键提交到 GitHub/Gitee。

## 流程

```
提取 → 分析 → 生成报告 → 提交 GitHub/Gitee
```

1. **提取**：解析职位数据源（JSON / HTML / 文本）
2. **分析**：规则引擎识别外包信号与稳定信号，输出稳定性评分
3. **报告**：生成 `output/raw/` 原始详情 md + `output/analysis/analysis_compare.md` 对比报告
4. **提交**：`main.py publish` 推送报告到 Git 仓库

## 重要限制

BOSS 直聘详情接口存在风控（`code:37`），无法在服务器侧直接抓取链接。
需在已登录 BOSS 直聘的浏览器中打开链接，将职位详情页保存为 `.html` 或复制职位描述为 `.txt`，作为数据源输入。

## 快速开始

```bash
# 1. 提取并分析，生成报告
python3 main.py analyze --source data/sample_jobs.json

# 2. 提交到 GitHub
export BOSS_JD_GIT_TOKEN=your_token
python3 main.py publish --platform github --repo owner/repo \
  --user-name yourname --user-email you@example.com

# 3. 提交到 Gitee
python3 main.py publish --platform gitee --repo owner/分析 \
  --user-name yourname --user-email you@example.com
```

## 输出结构

```
output/
├── raw/                          # 原始详情
│   ├── jobs.json                 # 结构化数据
│   └── 意向N_职位名.md            # 单职位详情（手机 UI 卡片）
└── analysis/
    └── analysis_compare.md       # 多意向对比报告
```

## MCP Server

供 Claude Desktop / Claude Code 使用，暴露三个工具：

- `extract_jobs`：从数据源文件提取职位详情
- `analyze_jobs`：分析职位稳定性/外包风险
- `run_pipeline`：一键执行提取→分析→生成报告

Claude Desktop 配置：

```json
{
  "mcpServers": {
    "boss-jd": {
      "command": "python3",
      "args": ["/workspace/mcp/server.py"]
    }
  }
}
```

## 判断框架

| 信号 | 关键词 |
| --- | --- |
| 稳定 | 自动化、设备、视觉/AOI、MES、PLC、智能制造、产线测试、上位机、SCADA、工业 AI、边缘计算、电池/笔记本/硬件测试 |
| 外包 | 驻场、外派、外包、派遣、项目制、交付工程师、实施工程师、人力外包、第三方 |

核对项：劳动合同主体、社保基数、实际工作地点、薪资发放方。

## 安全说明

- Token 仅通过环境变量 `BOSS_JD_GIT_TOKEN` 传入，绝不写入仓库文件
- 凭据文件建议使用 `chmod 600` 保护

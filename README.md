# Video experiment workspace

视频服务的本地配置检查与离线任务规划。使用 Python 3.11 及以上版本，仅依赖标准库。当前版本不会上传图片、访问视频服务或产生模型费用。

## 初始化

在项目根目录打开 PowerShell。仅在首次使用且本地文件不存在时复制模板。

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path config/plan.local.json)) { Copy-Item config/plan.example.json config/plan.local.json }
```

在本机编辑 `.env`，每行一个未经引号包裹的 `KEY=value`。同名系统环境变量优先。配置检查针对阿里云导出文件中的工作空间域名和接口格式。

| 配置项 | 填写内容 |
| --- | --- |
| `DASHSCOPE_API_KEY` | 导出文件的 apiKey |
| `API_HOST` | apiHost 域名 |
| `DASHSCOPE_BASE_URL` | dashScope 地址 |
| `OPENAI_COMPATIBLE_BASE_URL` | openAiCompatible 地址 |
| `VIDEO_MODEL` | 待选模型的标识，可先留空 |

```powershell
python study.py check
python -m unittest discover -s tests -v
```

检查只验证本地格式和域名一致性。它不会核实密钥权限、额度、模型可用性，也不会打印配置值。

## 离线预览

`config/plan.local.json` 中按组列出样本 ID，再用 `repeats` 指定独立重复次数。样本 ID 全局唯一，只用小写字母、数字和短横线。缺少本地清单时，脚本使用公共示例。

```powershell
python study.py plan
python study.py plan --phase single
python study.py plan --phase paired --json
```

| 阶段 | 累计任务范围 |
| --- | --- |
| `smoke` | 每组的首个样本，主动作一次 |
| `single` | 全部样本，主动作，按计划重复 |
| `paired` | 全部样本，主动作和互补动作，分别重复 |

不同阶段的相同任务使用同一个逻辑 ID。配置、素材或模型变化时应使用新的运行目录，不能仅凭逻辑 ID 复用旧输出。脚本只列计划，不会执行任务。

## 本地文件

将原始素材放在 `data/`，运行结果放在 `runs/`，内部文档放在 `local/`。这些目录、`.env`、本地配置和服务导出的 CSV 都已从 Git 中排除。提交前检查暂存区，避免将密钥或带签名的链接写入代码和日志。
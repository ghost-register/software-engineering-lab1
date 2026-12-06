# 校园二手交易系统：分析、测试与修复

这一部分继续使用实验三的 Flask 和 SQLite 代码。重点是预约、取消、重复请求和并发状态变化。实验三原目录保持原样；`project` 是修复后的版本，`test/baseline` 保存修复前的代码。

## 本地复现

在本目录打开终端，Python 3.12：

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r test/requirements-tools.txt -e ./project
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest test/unit --cov=campus_market.trading --cov-branch --cov-report=json:test/results/unit_coverage.json -q
.venv\Scripts\python.exe test/check_unit_coverage.py
.venv\Scripts\python.exe analyze/run_analysis.py
.venv\Scripts\python.exe test/fuzz/discover.py --phase baseline
.venv\Scripts\python.exe test/fuzz/discover.py --phase fixed
.venv\Scripts\python.exe test/fuzz/replay.py
```

`replay.py --baseline` 用于确认旧版本的未处理异常，预期退出码为 1；不是正常测试套件的一部分。它不会修改正在运行的应用数据库。修复后同一样本变为校验错误，退出码为 0。

## 文件位置

- `project`：修复后的应用及原有测试，启动方法见里面的 README。
- `analyze`：Pylint、Bandit、当前 Codex 会话分析，以及隔离的植入缺陷样本。
- `test/unit`：只针对 `TradingService.reserve()` 的协作者隔离测试。
- `test/integration`：真实 HTTP 完整流程，以及真实 SQLite 并发测试。
- `test/regression`：原生缺陷、数据库迁移及参数绑定的回归。
- `test/fuzz`：Hypothesis 生成、缩减、保存与重放。
- `test/results`：修复前后原始执行结果，覆盖率及模块调用记录。
- `process`：用户选择、修复依据与提交记录。

CI 配置在仓库根目录 `.github/workflows/ci.yml`。分析采用第二静态工具作为任务书允许的形式化分析替代，不声称对整个 Flask 应用完成形式化证明。工具抽样告警的误报比例只针对所选报告，不能推广为项目总体缺陷率。

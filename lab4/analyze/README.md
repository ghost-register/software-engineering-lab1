# 分析方法与口径

Pylint 4.1.5 对完整应用做一般静态检查；启用 --ignore-none=no，避免默认忽略 None 而漏掉 I-03。配置沿用 project/pyproject.toml，所有命令与退出码见 commands.json。Bandit 1.9.4 对完整应用与隔离样本做安全 AST 扫描。当前 Codex 会话补充业务语义检查。

任务书允许语言或工具不适配时使用另一静态分析工具替代形式化工具。本项目包含 Flask 路由、SQLite 事务、文件系统和 Pillow 解码。本次没有建立能覆盖这些依赖的真实形式化模型，因此采用 Bandit 作为允许的替代；没有声称 ESBMC 不支持 Python，也没有用玩具模型证明整个系统。

每工具最多详细复核五项。Pylint 三项均来自植入样本；Bandit 选择三项植入调用告警、两项应用告警，避免 import 与调用重复计数；LLM 选五项。其余原始告警继续保留，未全部判定。true_positive.json / false_positive.json 都是数组，空数组表示本次抽样没有该类结论。

误报比例使用 FP/(TP+FP)，仅限所审报告，不能当作包含真阴性的统计学 FPR。Bandit 演示口令项按显式本机 demo 场景判定；一旦用于真实部署，判断必须改变。修复后的样本仍有 B404、B607、B603 三条低危提醒，分别涉及 subprocess 导入、PATH 查找与进程调用，不声称修复后一概零告警；尤其 B607 的 PATH 信任仍是限制。

植入问题共五种：I-01 CWE-95；I-02 CWE-78；I-03 CWE-476（Python None 属性异常，不是 C 的内存解引用）；I-04 CWE-775；I-05 CWE-502。仅在 analyze/injected 中存在，不向正常应用引入故障或危险接口。前后样本的功能能力有所收紧，见其文档字符串。

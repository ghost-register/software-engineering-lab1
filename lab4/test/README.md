# 测试材料说明

从上一级目录运行 `python -m pytest -q`。依赖安装方法见上一级 README。

## 单元与集成

`unit/test_reserve.py`：22项参数展开后的用例，单元仅为reserve方法。使用内存Repository和事务入口替身，不声称检查实际并发。

`integration/test_connected_workflow.py`：一组真实HTTP完整流程，强制检查web、auth、products、trading、queries、repository、database七模块都发生调用，总模块数至少五。具体调用计数写入results/integration_trace.json。

`integration/test_concurrent_retries.py`：真实SQLite连接，8个相同请求同步开始；另测取消与确认竞争。project/tests/test_market.py继续执行旧20项测试及19个子测试，包含20人10轮竞争和故障回滚。

## 模糊测试

`python test/fuzz/discover.py --phase baseline`重现生成与缩减；`--phase fixed`对修复版本搜索。`python test/run_fuzz_replays.py`在独立进程内重放两版并检查退出码。直接运行`replay.py --baseline`预期会因未处理ValueError退出1，这是保留的失败目标，不属于正常pytest用例。

Hypothesis混合整数输入实际生成500例，请求键生成300例。它们在pytest中各计1项属性测试，不把800次生成重复计成800条独立手写用例。长度策略缩减得到4301位数字；只在本次配置输入域内称为最小样本，不宣称全局最小。

## 结果

`regression_before.*`是修改前的5失败/5通过，故意保留。`all_after.*`为59项及19子测试通过。JUnit记录78个节点，包含19个子测试，和pytest摘要的计数口径不同。

`results/ci`为真实远程运行截图及公开API结果。04是同一运行的Summary与Job原图的标注拼版；未改写页面内容。仓库根目录的ci.yml另复制在本目录，作为配置证据；其working-directory使用monorepo中的lab4。

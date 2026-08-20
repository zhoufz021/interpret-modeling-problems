# 脱敏端到端示例：城市遮阴设施配置

这是一个完全合成的数学建模赛题示例，不对应任何真实竞赛、学校、城市、队伍或公开数据。它用于演示从原始题面与附件到赛题解读和验收的完整链路。

## 文件

- `problem_statement.md`：合成原题摘要，包含三个编号小问和交付要求。
- `attachments/observations.csv`：分区观测记录，粒度为“区域-日期-时段”。
- `attachments/zones.csv`：区域属性、权重和可部署容量。
- `attachments/result_template.csv`：合成结果模板，固定输出列和小数精度。
- `interpretation_report.md`：按 skill 模板完成的完整解读。
- `attachment_audit.json`：附件审计结果。
- `acceptance_report.md`：按 `references/acceptance-rubric.md` 的十项量表完成的人工验收。

## 运行链路

从 skill 根目录运行：

```bash
python scripts/inventory_problem.py examples/anonymized-problem --out /tmp/anonymized-inventory.md
python scripts/validate_interpretation.py \
  examples/anonymized-problem/interpretation_report.md \
  --expected-subproblems 3 \
  --json-out /tmp/anonymized-validation.json
python -m unittest discover -s tests -v
```

第一步只读清点题面和附件；第二步检查报告结构、证据标签和三道小问覆盖；第三步运行 skill 的回归测试。示例报告故意停留在“建模规格”层，所有尚未运行模型的数值都标为 `[待计算]`。

## 验收结论

`acceptance_report.md` 对十项标准逐项给出证据位置和得分。示例应达到 20/20，且所有 P0 项通过；这证明的是解读规格完整，不代表已经完成实际优化求解或数值验证。

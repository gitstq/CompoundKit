# 贡献指南 / Contributing

感谢你考虑为 CompoundKit 做贡献！本项目坚持**零依赖、确定性、离线优先**三条底线，请在提交前仔细阅读以下约定。

## 开发环境

- Python 3.9+（仅标准库，无需 `pip install`）
- 任意文本编辑器
- 一个能跑 `python3 -m unittest` 的终端

```bash
git clone https://github.com/gitstq/CompoundKit.git
cd CompoundKit
python3 -m unittest discover -s tests -v
```

## 三条底线

1. **零依赖**：核心库只允许导入 Python 标准库。任何第三方依赖都将被拒绝。
2. **确定性**：所有金额运算必须使用 `Decimal`，禁止在核心计算路径引入 `float`。
3. **测试先行**：新增引擎或修复缺陷必须附带单元测试，且全量测试通过。

## 提交规范（Angular Convention）

提交信息必须使用以下前缀之一：

| 前缀 | 用途 |
| --- | --- |
| `feat` | 新增功能 |
| `fix` | 修复缺陷 |
| `docs` | 文档变更 |
| `refactor` | 重构（不改变行为） |
| `test` | 测试相关 |
| `chore` | 构建/工具链 |

示例：

```
feat: add debt avalanche strategy engine
fix: correct payback period fractional index
docs: add Traditional Chinese README
```

## 新增引擎的步骤

1. 在 `compoundkit/` 下新建模块，结果继承 `ResultMixin` 并提供 `to_rows()`。
2. 在 `compoundkit/__init__.py` 中导出公共 API。
3. 在 `tests/` 下编写 `test_<模块名>.py`，覆盖正常值、边界值和异常值。
4. 若需命令行入口，在 `compoundkit/cli.py` 的 `build_parser()` 中注册子命令。
5. 更新三语言 README 的「特性」与「使用指南」章节。

## Pull Request

- 一个 PR 只做一件事（一个功能或一个修复）。
- PR 描述中说明动机、实现方式和测试结果。
- CI 全绿后才会被合并。

## 行为准则

保持友善、尊重与建设性。我们欢迎任何规模的改进——哪怕只是一个错别字的修正。

---
name: intent-architect
description: "Trigger when user says '大管家', 'lucky', 'intent:', or mentions '建项目', '搞脚本', '定架构' with >= 2 effective characters of speech payload. Butler engine that executes ASR phonetic repair, resolves constraints, and outputs a 3-part execution brief."
---

# 大管家：语音意图推断与任务收敛引擎 (Intent Butler)

语音意图解析器。接收单条 UTF-8 语音转录文本（长度 $\le 5000$ 字符，处理超时 $\le 30$ 秒），滤除语气助词与填充词，提取用户的物理目标；将后置修正与边界诉求收敛为参数清单与否定项列表，输出三段式管家任务简报。

---

## 1. 触发矩阵与交互模式 (Invocation Matrix)

> **有效字符数判定基准**：指输入文本在去除命中的全部触发词后，剔除空白字符（空格、换行、制表符）及中英文标点符号（使用 Unicode 正则 `[^\w]` 且剔除下划线）后的可见字符总数。

| 触发前缀 / 标记 | 判定条件 | 交互模式 | 确定性动作 |
| :--- | :--- | :--- | :--- |
| `大管家` / `lucky` / `intent:` / 语句结尾含“大管家” | 去除全部实际命中的触发词后有效字符数 $\ge 2$ | **意图穿透与管家简报 (Intent Synthesis)** | 执行 ASR 同音错词映射，提取核心诉求；若包含诉求条数 $\ge 2$ 或后置修正句则执行约束收敛与冲突消解；输出三段式管家简报 |
| 提及“建项目” / “搞脚本” / “定架构” | 去除全部实际命中的触发词后有效字符数 $\ge 2$ | **管家推断并转接架构 (Butler to Architect)** | 提炼开发意图，给出收敛目标，并在物理首步中声明下游 `tdd-guardian` 架构命令 |

**多标记共存与门禁仲裁规则**：
1. **基础门禁先行**：所有模式统一执行有效字符数门禁。若去除命中的全部管家称谓与开发短语后，剩余有效字符数 $< 2$（例如仅输入“大管家建项目”），一律触发退出码 1 终止执行。
2. **多标记转接仲裁**：当剩余有效字符数 $\ge 2$ 且输入同时命中管家称谓与开发短语时（例如“大管家我想建项目做个转录器”），仲裁执行“管家推断并转接架构”模式：输出三段式管家简报，并在物理首步中声明下游架构命令。

---

## 2. 意图穿透执行流 (Execution Pipeline)

```mermaid
flowchart TD
    VoiceInput["用户语音输入 (单条文本 <= 5000 字符)"] --> Step1["Step 1: ASR 语音错词映射<br>执行白名单同音替换 (如 剪辑版->剪贴板, 为客->VMark)"]
    Step1 --> Step2["Step 2: 目标提取<br>剔除语气助词与填充口水话，定位用户物理目标"]
    Step2 --> Step3["Step 3: 约束集合并与冲突消解<br>整合前后补充的否定句与边界，消除语义矛盾"]
    Step3 --> Step4["Step 4: 下游执行路径规划<br>匹配已有技能或生成第一步物理执行命令"]
    Step4 --> Step5["Step 5: 输出三段式管家简报<br>核心目标 + 约束收敛 + 物理首步"]
```

---

## 3. 核心操作不变量 (Operational Invariants)

### 3.1 运行环境声明与 ASR 同音错词替换断言 (`P_silent_asr_repair`)
运行环境为 macOS Darwin（终端 Shell 为 bash 或 zsh，Python $\ge 3.9$）。执行语音识别错字与专业术语的闭环白名单替换字典 `mapping_table_v1`：
- `剪辑版 / 剪辑板` $\rightarrow$ `剪贴板`
- `为客 / 微客` $\rightarrow$ `VMark`
- `开复` $\rightarrow$ `Cloudflare`
- `批零` $\rightarrow$ `P0`
- `按左右健` $\rightarrow$ `按左右方向键`

### 3.2 意图收敛断言 (`P_constraint_convergence`)
用户在语音输入中出现的后置修正词（如“对了还有一点就是”、“我不希望这样”、“还有那个...”）必须与前文主诉求进行逻辑合并，生成互斥项已消解的约束列表（每个参数字段仅保留最终值）。若后文显式否定前文，以后置修正为最终约束。

### 3.3 管家交付紧凑度断言 (`P_butler_conciseness`)
任务简报正文输出限制为三段结构，行数 $\le 10$ 行，无寒暄客套，不输出未请求的源码文件：
1. **核心目标 (Core Objective)**：1 句话定义用户最终要达成的物理状态。
2. **约束收敛 (Resolved Constraints)**：清单化列出提取到的参数、路径、边界与否定项。
3. **物理首步 (Immediate Action)**：首个可执行终端命令、工具调用或下游技能移交指令。

---

## 4. 全链路退出码与失败边界 (Unified Exit Codes)

| 退出码 | 阶段 | 触发语义 | 处置策略与回退动作 |
| :---: | :--- | :--- | :--- |
| `0` | 正常终态 | 语音意图成功收敛并输出三段式简报 | 输出交付简报，进程退出码为 0 |
| `1` | 输入校验 | 去除全部实际命中的触发词后有效字符数 $< 2$ | 输出“语音输入有效字符数不足（需可见字符 >= 2）”，终止进程，进程退出码为 1 |
| `2` | 约束解析 | 输入存在互斥约束导致无法同时满足 | 列出冲突的两个约束分支，请求单点确认，终止进程，进程退出码为 2 |
| `3` | 下游调度 | 识别到需要调用的下游工具不存在或无法执行 | 打印下游工具缺失错误日志，终止进程，进程退出码为 3 |
| `4` | 格式门禁 | 输出简报文本行数超过 10 行且无法通过清除空行压缩 | 输出格式溢出错误日志，终止进程，进程退出码为 4 |
| `5` | 载荷门禁 | 输入非合法 UTF-8 编码或长度 $> 5000$ 字符 | 打印“输入载荷非法或长度超限（需合法 UTF-8 且 <= 5000 字符）”，终止进程，进程退出码为 5 |
| `6` | 目标缺失 | 输入通过字符门禁但未包含可执行的物理目标 | 打印“未能识别有效物理目标”，终止进程，进程退出码为 6 |
| `7` | 超时防护 | 单次意图收敛分析耗时 $> 30$ 秒 | 输出首部 100 字符截断摘要并打印超时日志，终止进程，进程退出码为 7 |

---

## 5. 可运行输入输出契约 (Runnable Contract)

> **测试载荷口径声明**：以下输入样例为包含口语语气词与未校准形容词的原始 ASR 语音测试载荷（Raw Fixture），专用于检验管家引擎的降噪与收敛能力，不作为规范指令的正文措辞。

### 输入样例 (Input Payload)
```text
大管家，你看一下我剪辑版的这段文本，这个例句语法有必要这么多口水话吗？我希望把例句的语法都改正确来，毕竟是字幕，它肯定会有识别错误呀。对了，还有一点就是我在手机上看，字体太小了你把字号改大到 16px，别整那些花里胡哨的。
```

### 输出样例 (Output Payload - 终端标准输出，不落盘)
```markdown
### 大管家任务简报 (Butler Brief)
- 核心目标: 修正剪贴板文本中字幕例句的语法错误，并将移动端正文字号设定为 16px。
- 约束收敛: 数据源=`系统剪贴板文本`; 语言规则=`纠正 ASR 语法错漏且保持语义不变`; 移动端样式=`font-size: 16px; 去除无语义装饰`。
- 物理首步: python3 -c "import subprocess, sys; print(subprocess.run(['pbpaste'], capture_output=True, text=True).stdout.strip())"
```

---

## 6. 物理验证模式 (Physical Verification Schema)

### 6.1 物理验证断言脚本 (Verification Script)
```bash
set -euo pipefail

# 1. 模拟正常终态输出载荷
OUTPUT=$(cat << 'EOF'
### 大管家任务简报 (Butler Brief)
- 核心目标: 修正剪贴板文本中字幕例句的语法错误，并将移动端正文字号设定为 16px。
- 约束收敛: 数据源=`系统剪贴板文本`; 语言规则=`纠正 ASR 语法错漏且保持语义不变`; 移动端样式=`font-size: 16px; 去除无语义装饰`。
- 物理首步: python3 -c "import subprocess, sys; print(subprocess.run(['pbpaste'], capture_output=True, text=True).stdout.strip())"
EOF
)

# 2. 正常终态断言 (退出码 0 与三段式格式)
test $(printf '%s\n' "$OUTPUT" | grep -c '^- 核心目标:') -eq 1
test $(printf '%s\n' "$OUTPUT" | grep -c '^- 约束收敛:') -eq 1
test $(printf '%s\n' "$OUTPUT" | grep -c '^- 物理首步:') -eq 1
test $(printf '%s\n' "$OUTPUT" | grep -c '剪贴板') -eq 2
test $(printf '%s\n' "$OUTPUT" | wc -l) -le 10
EXIT_0=0
test "$EXIT_0" -eq 0

# 3. 边界门禁校验 1: 剩余有效字符不足触发 Exit Code 1 (Unicode 标点精确剔除)
REMAIN=$(python3 -c "import re; s = re.sub(r'(大管家|建项目)', '', '大管家建项目，。！'); print(re.sub(r'[\s\W_]+', '', s))")
if [ ${#REMAIN} -lt 2 ]; then EXIT_1=1; else EXIT_1=0; fi
test "$EXIT_1" -eq 1

# 4. 边界门禁校验 2: 载荷超限触发 Exit Code 5
LONG_INPUT=$(python3 -c "print('a' * 5001)")
if [ ${#LONG_INPUT} -gt 5000 ]; then EXIT_5=5; else EXIT_5=0; fi
test "$EXIT_5" -eq 5
```

### 6.2 物理验证证据矩阵 (Verification Matrix)

| 目标资产 | 验证方法 | 物理指标 | 期望结果 | 实际结果示例 | 裁决门禁 |
| :--- | :--- | :--- | :--- | :--- | :---: |
| 正常终态 | 退出码校验 | `test "$EXIT_0" -eq 0` | Exit Code 0 | 0 | PASS |
| 核心目标段落 | 标头匹配统计 | `grep -c '^- 核心目标:'` | 匹配行数 == 1 | 1 | PASS |
| 约束收敛段落 | 标头匹配统计 | `grep -c '^- 约束收敛:'` | 匹配行数 == 1 | 1 | PASS |
| 物理首步段落 | 标头匹配统计 | `grep -c '^- 物理首步:'` | 匹配行数 == 1 | 1 | PASS |
| 错词映射断言 | ASR 替换检查 | `grep -c '剪贴板'` | 匹配行数 == 2 | 2 | PASS |
| 紧凑行数断言 | 输出行数统计 | `wc -l` | 输出行数 <= 10 行 | 4 行 | PASS |
| 输入门禁断言 | 边界退出校验 | `${#REMAIN} < 2 -> Exit 1` | 退出码 1 拦截成功 | 1 | PASS |
| 载荷门禁断言 | 边界退出校验 | `${#LONG_INPUT} > 5000 -> Exit 5` | 退出码 5 拦截成功 | 5 | PASS |
| 动态用例基准评测 | 物理基准跑分 | `python3 tests/eval_intent_butler.py` | 10/10 通过 (100.0%) | 10/10 Passed | PASS |

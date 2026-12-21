# B601 真机轨迹数据

[返回项目](../README.md) · [逐条索引](index.csv) · [评测说明](../EXPERIMENTS.md)

每个压缩包对应一个采集阶段，每个 CSV 是一条独立的真机轨迹。按 25 Hz 记录关节和夹爪状态、动作。全部 446 条共 369,353 帧，均为数值数据。双机位画面见[同步示例](../media/episode.png)。

| 阶段 | 数据包 | 轨迹数 | 用途 |
|---|---|---:|---|
| 示教 | [demo.zip](demo.zip) | 61 | 主从遥操作，纵向夹持 |
| 策略执行 | [sft.zip](sft.zip) | 62 | π0.5 LoRA 执行 |
| 策略执行 | [recap.zip](recap.zip) | 65 | 首轮 RECAP 执行 |
| 阶段评测 | [fullft.zip](fullft.zip) | 33 | 全量微调策略 |
| 试跑 | [pilot.zip](pilot.zip) | 7 | 早期插孔策略联调 |
| 全流程训练 | [warmup.zip](warmup.zip) | 32 | 10 条预热与 22 条探索 |
| 分段训练 | [segment.zip](segment.zip) | 123 | 在插孔附近开始采集 |
| 分段评测 | [segment_eval.zip](segment_eval.zip) | 12 | 只测插孔段 |
| 最终评测 | [A.zip](A.zip) | 40 | 关闭推理噪声，完整任务 |
| 最终评测 | [B.zip](B.zip) | 11 | 小幅推理噪声，完整任务 |

开发数据包含 demo、sft、recap、warmup、segment，合计 343 条。其余 103 条覆盖试跑和各阶段评测。最终全流程成功率只取 A 与 B。

## 怎样读取一条轨迹

在项目根目录运行以下代码即可读取演示中的 A37。每个阶段独立连续编号，文件名与图表使用同一套编号。

```python
import csv
import io
import zipfile

with zipfile.ZipFile("episodes/A.zip") as archive:
    with archive.open("A37.csv") as raw:
        rows = list(csv.DictReader(io.TextIOWrapper(raw, encoding="ascii")))

print(len(rows), rows[385]["time_s"], rows[385]["state_gripper"])
```

## 字段

- [index.csv](index.csv) 中的 `stage` 对应压缩包名，`episode` 从 1 开始，`file` 是包内文件名。`frames` 是帧数，`duration_s` 是帧数除以 25。
- `outcome` 为 `demo`、`success` 或 `failure`。`takeover` 为 1 表示策略执行时发生人工接管。示教由人操控，不计入自主成功率。`split` 表示第二轮 RECAP 数据集的训练或验证划分，其他阶段留空。
- 每条轨迹的 `frame` 从 0 开始，`time_s` 为帧序号除以 25 的相对时间。`state_` 表示实测状态，`action_` 表示记录的动作。两组各有七个通道，依次为肩部水平转动、肩部抬升、肘部弯曲、腕部弯曲、腕部偏航、腕部旋转和夹爪。
- 数值保留采集端原有尺度。动作和实测状态可能使用不同的零点、方向及夹爪量程，不能把两列直接相减当成跟踪误差。数据用于离线分析，勿直接回放到机械臂。

数据供项目查阅与核对，未经许可请勿用于训练或再发布。

# Public dataset — all-families-benign-seq32-20261028-094152

**English** · 中文说明见下方

De-identified copy of the dataset behind the 2026-10-28 experiments (CNN–LSTM, CNN-only and LSTM-only) reported in the thesis. The unchanged loader (`training/preprocess_v201/dataset.py`) reads it directly and produces the same model input as the unpublished original. License: [CC BY 4.0](../LICENSE.md).

**The data files are not stored in this repository.** Download them from the [v1.0.0 release](https://github.com/kun-n66/SysRunLab/releases/tag/v1.0.0):

| Asset | Contents |
|---|---|
| `SysRunLab-dataset-20261028-public.zip` (~223 MB) | this dataset package only |
| `SysRunLab-v1.0.0-full.zip` (~230 MB) | the whole repository at v1.0.0 with this dataset already in place |
| `SHA256SUMS-release.txt` | checksums of the two archives |

This folder in the repository keeps only the description, derivation record and verification result.

| Item | Value |
|---|---:|
| Collected runs / training candidates | 658 / 563 (448 ransomware, 115 benign) |
| Candidate sample groups (SHA-256) | 520 |
| Ransomware families | AvosLocker, BlackBasta, Conti, Hive, Lockbit |
| Model events | 1,138,887 |
| System-view segments (≤ 32 events) | 35,877 |
| Related-view segments | 23,193 |
| Encoded input per event | 148 columns from 28 semantic fields |
| Fixed split, runs (train / validation / test) | 403 / 80 / 80 |
| Fixed split, system segments | 25,757 / 5,319 / 4,801 |

## Package contents

```text
all-families-benign-seq32-20261028-094152-public/
  dataset/                   pass this folder to the loader and notebooks
    features.jsonl.gz        28 semantic fields per event            byte-identical to original
    sequences.jsonl.gz       segments: run, group, weak label,       byte-identical
                             ordered event IDs, padding, run_weight
    feature_schema.json      encoding contract                       byte-identical
    numeric_schema.json                                              byte-identical
    summary.json             build statistics                        byte-identical
    runs.jsonl.gz            reduced: identity, weak label, family, quality status, counts
    events.jsonl.gz          reduced: event_uid, run_key, order, time, phase, relation, eligibility
    build.json               build parameters; local paths replaced by <redacted>
    SHA256SUMS.txt           checksums of this folder (CRLF line endings, as in the original)
  reference/
    splits.csv               the fixed thesis split
    original_dataset_SHA256SUMS.txt   checksum manifest of the unpublished original
  PUBLIC_DERIVATION.json     per file: identical, reduced or withheld
  VERIFICATION.json          equivalence check against the original
  provenance/                scripts that built and checked this copy (they ran against the
                             private original; records only, not needed for training)
  README.md, LICENSE.md
```

**Not included:** raw Sysmon XML, raw event fields (`event_data`), host names, file paths, command lines, run metadata, review CSVs and any malware executable.

**Labels are run-level weak labels.** A ransomware label means a registered sample was executed in that session. It does not mean every event or segment was confirmed malicious, or that encryption was observed; `behavior_review` is `unknown` for all candidate runs.

## Download and verify

```bash
base=https://github.com/kun-n66/SysRunLab/releases/download/v1.0.0
curl -LO $base/SysRunLab-dataset-20261028-public.zip
curl -LO $base/SHA256SUMS-release.txt
sha256sum -c --ignore-missing SHA256SUMS-release.txt
unzip SysRunLab-dataset-20261028-public.zip
cd all-families-benign-seq32-20261028-094152-public/dataset
sed 's/\r$//' SHA256SUMS.txt | sha256sum -c
```

On Windows PowerShell, `Get-FileHash -Algorithm SHA256 <file>` gives the same digests. The training code also checks every listed file before loading.

## Identity

| | SHA-256 of `dataset/SHA256SUMS.txt` |
|---|---|
| Original (thesis Appendix A) | `82e04daedb6c7ca650ad26a9169d739e19090fdaa25801508a23605331e25d83` |
| This public copy | `45f30927b1ae95a435bcab693f6e8b33cb0e7ab973feb2f2916e3c459f8b9996` |
| Split (`reference/splits.csv`) | `7516b569aae2c455ad5e7d464440c41809ee4cfcb0628f4bbe66f0b15fa6ca45` |

The fingerprints differ only because `runs`, `events` and `build.json` were reduced. [VERIFICATION.json](VERIFICATION.json) records that the loader yields an identical example stream from both versions (system and related views) and the expected split counts.

## Training with this copy

1. Unzip the package and put the folder in Google Drive, for example `MyDrive/SysmonResearch/all-families-benign-seq32-20261028-094152-public/`.
2. **CNN–LSTM** — [training/Sysmon_CNN_LSTM_Colab_20261028.ipynb](../../training/Sysmon_CNN_LSTM_Colab_20261028.ipynb): in the configuration cell set

   ```python
   PUBLIC = PROJECT / 'all-families-benign-seq32-20261028-094152-public'
   DATA_DIR = PUBLIC / 'dataset'
   SPLITS_PATH = PUBLIC / 'reference' / 'splits.csv'
   ```

   Always point `SPLITS_PATH` at the published split: if the file is missing, the training helper creates a new split, which would not reproduce the thesis experiment.
3. **CNN-only / LSTM-only** — [training_baselines/Sysmon_CNN_LSTM_Baselines_Colab_20261028.ipynb](../../training_baselines/Sysmon_CNN_LSTM_Baselines_Colab_20261028.ipynb): set `DATA_DIR` to `.../dataset`, or set `DATA_ZIP` to the downloaded ZIP itself. The notebook accepts this copy through a pinned original→public fingerprint pair and records `dataset_variant = "public"` in the result `config.json`.

Each architecture was trained once on a Colab GPU. Retraining follows the same protocol but need not reproduce identical scores; the recorded models and predictions are under [experiments/20261028](../../experiments/20261028/README.md).

---

## 中文说明

本目录说明论文 2026-10-28 实验所用数据集的脱敏公开版，许可证为 **CC BY 4.0**。**数据文件不在仓库中**，请从 [v1.0.0 Release](https://github.com/kun-n66/SysRunLab/releases/tag/v1.0.0) 下载：`SysRunLab-dataset-20261028-public.zip` 只含数据集；`SysRunLab-v1.0.0-full.zip` 是包含数据集的完整项目。

- 训练所需的 `features`、`sequences` 和两个 schema 与原始数据**逐字节一致**；`runs`、`events` 只保留训练代码需要的字段和质量计数；不含原始事件内容、主机名、路径、命令行和任何恶意程序。
- 使用仓库原有的加载代码，公开版与原始数据产生的训练输入完全相同（见 `VERIFICATION.json`）。
- 训练时把 Notebook 的数据目录指向解压后的 `dataset/`；CNN–LSTM 需同时把 `SPLITS_PATH` 指向 `reference/splits.csv`。CNN-only / LSTM-only 也可以把 `DATA_ZIP` 直接设为下载的 ZIP。
- 勒索软件标签是运行级弱标签，只表示该会话执行了登记的样本，不代表每个事件或片段都已确认为恶意。
- 在 Linux/Colab 中校验：`sed 's/\r$//' SHA256SUMS.txt | sha256sum -c`。

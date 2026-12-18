# 来源与署名

## 题面

- 题号为 [L-goldbach-tm-goldbach18-behavior-challenge](https://www.goldbach.tech/api/task?lemma=L-goldbach-tm-goldbach18-behavior-challenge)。本次采用的冻结命题文本原始字节 SHA-256 为 `cc7582eb931341ebb0646ff4eae47217e23c850d330dc96aa3d97f8628ad215c`。仓库只重述所用行为条件，不含提交模板或未核验的 Lean 源码。
- 社区项目 [CGandGameEngineLearner/goldbach-proofs](https://github.com/CGandGameEngineLearner/goldbach-proofs/tree/1bff627d6dcd9817f28484eab7a25dbe0bb30527) 采用 Apache-2.0。正式提交和保密流程请参阅其 [CONTRIBUTING.md](https://github.com/CGandGameEngineLearner/goldbach-proofs/blob/main/CONTRIBUTING.md)。本资料只作公开研究交流。

## 方法与对照

- 本项目沿用了 [Google DeepMind Cryptids 的 Goldbach19](https://github.com/google-deepmind/cryptids/blob/e525a72eafd243c034206e4a1ac2220f63661518/Cryptids/Goldbach19.lean) 一元试除思路。该机由 Teruhashisama 发现并形式化，Gemini-neon 协助。此处用改写的转移表研究入口、收尾、启动和状态数限制。原证明不覆盖这些改写。
- [Core12](https://github.com/google-deepmind/cryptids/blob/b4d84c3c5a9561a5b5eaac611262014a367e8446/Cryptids/Core12.lean) 由 Daniel Veljjanoski 在上述工作的基础上提出并证明，Claude 协助。用作不同素性核接口的比较。两份上游文件均标注 Copyright (c) 2026 Google LLC. All rights reserved.，按 Apache-2.0 发布。
- [Discussion #9250](https://github.com/CGandGameEngineLearner/goldbach-proofs/discussions/9250) 中 STARDUSTLC666 的 [PASS #1](https://github.com/CGandGameEngineLearner/goldbach-proofs/discussions/9250#discussioncomment-20415064) 及其 [研究记录](https://github.com/STARDUSTLC666/goldbach18-research-notes/tree/8d379787a4d9e02f9f5a8f567aecf11afc1e79f6) 用作区分非单位后继、单位精停和空带启动的对照。本仓库不重发对方表或证明文件。
- 本仓库的表名为本次实验编号。fast544 改写了基准表的外层控制。plus、few19、pair 和 all20 分别改变回位、移孔或右探行为。原始参考表不作为本仓库的新结果。文档、程序和验证过程有 OpenAI Codex 辅助。
- 证书重放使用 [PySAT](https://github.com/pysathq/pysat) 的 MiniSat 2.2 接口，安装版本见 [requirements.txt](requirements.txt)。仓库不打包第三方求解器。计算结果依赖编码、检查器和运行环境的正确性，未取得形式化验收。

许可范围见 [LICENSE.md](LICENSE.md)。

## 12 月 18 日补充的归属与范围

- [第一批公开结果](https://github.com/zhupengshao-star/goldbach18-research/tree/5c5bc53268ce2c6b7877aaa03452cd4293df2875)中的五张表沿用原文件。本次补入本组其他转移表、动作掩码、推导和可重放证书。表名保留实验编号。不同表有共同的上游构造，不能视为独立发现了原始试除算法。
- [讨论中的模筛分析](https://github.com/CGandGameEngineLearner/goldbach-proofs/discussions/9250#discussioncomment-20298795)已有高通过率反例。本次的贡献是 tri723 的具体轨迹和三组实读包含关系。[Baymax-ray 的补充](https://github.com/CGandGameEngineLearner/goldbach-proofs/discussions/9250#discussioncomment-20490133)给出了跨总和计数和其他局部排除。相关结论及两张表请直接看原帖。
- [社区的 19 态变体与穿越分析](https://github.com/CGandGameEngineLearner/goldbach-proofs/pull/10349)和[右界及时间界](https://github.com/CGandGameEngineLearner/goldbach-proofs/issues/10989)是比较依据。这里公开不同的完整记录插入长度结论、翻位推导及具体机器上的复制反例。通用穿越方法、团下界、匹配、单位传播和中国剩余定理均为已有方法。
- 另对照了 [STARDUSTLC666 的后续记录](https://github.com/STARDUSTLC666/goldbach18-research-notes/tree/f7862897a0b2c1575cf938e3a9a3ff26889b6280)、[基准机删态研究](https://github.com/lhzb2049/goldbach19-no18/tree/376d544ca56b60fbf298f922161e23f51924a103)与[零孔判素核](https://github.com/CGandGameEngineLearner/goldbach-proofs/pull/10822)。本次未收录这些项目的表、附件或证明。公开资料核对有范围限制，不主张全网首创。

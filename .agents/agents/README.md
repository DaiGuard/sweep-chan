# RoboSweep サブエージェント一覧

RoboSweep プロジェクト（sweep-chan）において、ハーネスエンジニアリング（制約・ルール駆動AIエージェント設計）とトークン最適化に基づき、専門領域ごとに自律分担開発を行うための AI サブエージェント定義です。

本プロジェクトでは、推論負荷とトークン消費特性に応じて **Tier 1 (Google AI Pro)** と **Tier 2 (Local LLM: Ollama)** の 2 層構成を採用しています。

---

## 登録サブエージェント一覧

### 【Tier 1: クラウド (Google AI Pro) — 高度なシステム設計・空間推論・全体統括】

| サブエージェント名 | 担当領域 | 主な対象ディレクトリ | 主な利用ツール / MCP | 役割 |
| :--- | :--- | :--- | :--- | :--- |
| **[`orchestrator`](./orchestrator/agent.md)** | 全体統括・オーケストレーション | リポジトリ全体 | `invoke_subagent`, `file_read`, `file_write` | 要求分解、エージェント間連携差配、全体統合 |
| **[`agent-circuit`](./agent-circuit/agent.md)** | 電子回路トポロジー・基板設計 | `sweep_agent/circuit/` | `kicad-mcp` (回路・アートワーク設計) | 電源・通信・センサ回路設計、PCBレイアウト、DRC/ERC |
| **[`agent-firmware`](./agent-firmware/agent.md)** | 制御ファームウェア設計 | `sweep_agent/firmware/` | ESP-IDF (C++17/20), FreeRTOS | CoreS3 Lite リアルタイム制御、タスク同期、ドライバ制御 |
| **[`agent-hardware`](./agent-hardware/agent.md)** | 機構設計・3Dモデリング・治具 | `sweep_agent/hardware/`<br/>`sweep_eye/hardware/` | Fusion 360 MCP, STL / STEP | シャーシ、アームリンク、カメラスタンド 3D CAD 設計 |
| **[`agent-simulation`](./agent-simulation/agent.md)** | 物理シミュレーション・3D環境 | `sweep_sim/` | Blender 5.2.1 LTS MCP, NVIDIA Isaac Sim | コース・エージェント USD 作成、物理挙動チューニング |

### 【Tier 2: ローカルLLM (Ollama MCP) — 高速データ処理・プロトコル・ドキュメント・制約監査】
常駐 Docker コンテナ（`ollama/ollama:latest`, ポート 11434）上の Qwen2.5 モデル群を、`.agents/mcp/ollama_mcp_server.py` 経由の MCP ツールとして利用します。

| サブエージェント名 | 担当領域 | 主な対象ディレクトリ | 利用ツール / MCP | 役割 |
| :--- | :--- | :--- | :--- | :--- |
| **[`agent-protocol`](./agent-protocol/agent.md)** ★新設 | 共通通信プロトコル専任 | `sweep_common/protocol/` | `ollama` (qwen2.5-coder:7b) | パケット構造体定義、MessagePack/CRC-16 C++/Python コード一元生成 |
| **[`agent-doc-spec`](./agent-doc-spec/agent.md)** ★新設 | スペック要約・BOM・技術文書 | ドキュメント全般、`circuit/BOM_REPORT.md` | `ollama` (qwen2.5:7b)<br/>`digikey`, `jlcpcb-parts` | データシート読解・定格抽出、BOM整形、ハーネス製造手順書出力 |
| **[`agent-vision`](./agent-vision/agent.md)** | 俯瞰画像処理・追跡・配信 | `sweep_eye/software/` | `ollama` (qwen2.5-coder:7b), `uv` | Raspberry Pi 4 向け Python 画像認識、透視変換、pytest TDD |
| **[`agent-guardrail`](./agent-guardrail/agent.md)** ★新設 | ハーネス制約・ルール監査 | リポジトリ全体 (監査) | `ollama` (qwen2.5:7b) | `.agents/rules/` 適合チェック、禁止コマンド検知、ログ要約 |


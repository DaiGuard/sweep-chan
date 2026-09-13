# RoboSweep サブエージェント一覧

RoboSweep プロジェクト（sweep-chan）において、専門領域ごとに自律分担開発を行うための AI サブエージェント定義です。

---

## 登録サブエージェント

| サブエージェント名 | 担当領域 | 主な対象ディレクトリ | 利用ツール / MCP |
| :--- | :--- | :--- | :--- |
| **[`orchestrator`](./orchestrator/agent.md)** | 全体統括・オーケストレーション | リポジトリ全体 | `invoke_subagent`, `file_read`, `file_write` |
| **[`agent-firmware`](./agent-firmware/agent.md)** | M5Stack CoreS3 Lite 制御ファームウェア | `sweep_agent/firmware/`<br/>`sweep_common/protocol/` | ESP-IDF (C++17/20), FreeRTOS |
| **[`agent-vision`](./agent-vision/agent.md)** | Raspberry Pi 4 俯瞰画像処理・追跡 | `sweep_eye/software/`<br/>`sweep_common/protocol/` | Python 3.10+, OpenCV, `uv` |
| **[`agent-circuit`](./agent-circuit/agent.md)** | 電子回路・基板設計・部品選定 | `sweep_agent/circuit/` | `kicad-mcp` (回路設計), `jlcpcb-parts-mcp` (パーツリスト), `digikey-mcp` (スペックシート) |
| **[`agent-hardware`](./agent-hardware/agent.md)** | 機構設計・3Dモデリング・治具 | `sweep_agent/hardware/`<br/>`sweep_eye/hardware/` | Fusion 360 MCP, STL / STEP |
| **[`agent-simulation`](./agent-simulation/agent.md)** | 物理シミュレーション・3Dアセット | `sweep_sim/` | Blender 5.2.1 LTS MCP, NVIDIA Isaac Sim |

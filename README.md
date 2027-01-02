<div align="center">
  <a href="https://samli46267.github.io/HoopAtlas/">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="frontend/src/assets/hoopatlas.png">
      <img src="frontend/src/assets/hoopatlas.webp" width="96" height="96" alt="Open HoopAtlas — gold basketball with a blue network">
    </picture>
  </a>
  <h1>HoopAtlas</h1>
  <h3>Map the game. Predict the future.</h3>
  <p><strong>Forecast player development. Discover historical comps. Read the floor.</strong></p>
  <p>React · TypeScript · FastAPI · SQLite · scikit-learn</p>
  <p>
    <a href="https://samli46267.github.io/HoopAtlas/"><strong>Open Public Website</strong></a> ·
    <a href="#features">Features</a> ·
    <a href="#screenshots">Screenshots</a> ·
    <a href="#run-hoopatlas-locally">Local Installation</a> ·
    <a href="#hoopatlas-omni-research-models">Models</a> ·
    <a href="#career-replay">Career Replay</a> ·
    <a href="#ai-agent-local-edition">AI Agent</a>
  </p>
</div>

## Choose Your Edition

| **Public Web Edition · GitHub Pages** | **Full Local Edition · Self-hosted** |
| --- | --- |
| **[Open HoopAtlas now](https://samli46267.github.io/HoopAtlas/)** | **[Follow the local installation guide](#run-hoopatlas-locally)** |
| Anyone can open it online. No installation or local servers required. | Runs on your own computer after installation and server startup. |
| All available NBA player records from 1990–91 onward, including rookies, built-in forecasts and What-If presets, comparisons, career replay, editable prospects and the 100-question playbook. | Full player database, all installed ML models, live inference, advanced What-If controls, data refresh and AI Agent integration. |

> [!IMPORTANT]
> `http://127.0.0.1:5173` and `http://127.0.0.1:8000/docs` are **local-only addresses, not public websites**. They do not open unless the corresponding servers are running on your device. If you just want to try HoopAtlas, use the public GitHub Pages link above.

**[公开网页版](https://samli46267.github.io/HoopAtlas/)**：无需安装，任何人均可在线访问。**[完整本地版](#run-hoopatlas-locally)**：需安装并启动前后端服务；`127.0.0.1` 仅指你自己的设备，不是公开网址。

Click the gold basketball in the header to return to Explorer. The logo stays still when your device requests reduced motion. 点击顶部的金色篮球即可返回球员探索；开启系统的“减少动态效果”后，标志将保持静止。

![HoopAtlas showing Josh Giddey's ten-year scoring forecast and What-If Lab](docs/screenshots/median-projection.jpg)

<p align="center"><em>Josh Giddey · Five prior NBA seasons · 10.5 PPG, 6.8 RPG, 9.0 APG. His Impact of −0.141 ranks 106th of 212 current-season veterans with at least three prior seasons and 350 minutes (cohort median −0.134). GitHub Pages edition, Legacy Hybrid with a shooting-improvement preset; not a guaranteed outcome.</em></p>

## Introduction

HoopAtlas is a local-first NBA player development and scouting workspace. It brings historical basketball statistics, machine-learning forecasts, similarity-based career comparisons, interactive development scenarios, and on-court basketball decision-making into one bilingual web application.

Rather than presenting a single predicted stat line, HoopAtlas lets you explore a range of potential outcomes, understand shooting and movement profiles, test hypothetical skill improvements, and compare forecasts against what actually happened in a player's career.

**中文简介：** HoopAtlas 是一款本地运行的篮球球探与球员发展分析平台，集成历史数据、机器学习预测、球员对比、投篮区域分析和 100 道互动战术题，支持中英文切换。

### Full local edition at a glance

| 17,478 | 3,275 | 686 | 100 | 24 |
| :---: | :---: | :---: | :---: | :---: |
| Player-seasons | NBA players | Stable starters in the matching pool | Bilingual questions | Branching court scenarios |

The figures and screenshots reflect the installed dataset on **December 31, 2026**: 1990–91 through 2026–27 season-to-date. Individual research features have different historical coverage.

## Features

| Workspace | What you can do |
| --- | --- |
| **Explorer** | Browse Current, Historical or Prime rosters. Sort season statistics and select players for a cross-era comparison. |
| **Projection** | Generate ten-year floor, median and ceiling estimates; overlay historical career comps; inspect an individual player's 10D Playstyle DNA radar; experiment with seven What-If Lab skill sliders, including blocks independently of steals. |
| **Compare Arena** | Compare up to three players’ prime seasons side by side, or switch to projected trajectories, Playstyle DNA and career-tier odds. |
| **Custom Prospect** | Enter a high-school, NCAA or international prospect's physical measurements and production; translate the profile into NBA development estimates. |
| **100-Q Playbook** | Choose Express (30), Balanced (50) or Full (100) questions; study animated 10-player tactical scenarios, rank decisions, match your Playstyle DNA to NBA players from the 1990s onward and export a 1200 × 675 PNG scouting card. |
| **Model Lab** | Inspect model weights, out-of-time benchmarks, feature importance and historical career replays; refresh the current-season box-score data. |
| **AI Agent (local only)** | Review exact forecast snapshots using your own AI agent, customize questions, export the evidence and optionally obtain independent feedback from a local Ollama model. |

### Designed for long scouting sessions

- English / 中文 language toggle and comfortable or compact density. **Settings → Theme** switches between Dark War-Room (default), Soft Slate, Courtside Pine, Pacific Blue, After Hours, Red Rock and Daylight (white and gray). The palette is saved in your browser; forecast and comparison colors keep their meanings.
- Keyboard-friendly quick search (`Ctrl+K` / `Cmd+K`), responsive tables, loading skeletons, and clickable circled question marks that reveal bilingual explanations beside the relevant controls. Settings → Guide also offers inline explanations.
- Quiz focus mode, optional auto-advance, question navigation, saved answers, playback controls, draggable order rankings, and keyboard shortcuts for choices and navigation.
- The three Playstyle DNA lengths share the original bilingual question bank and saved answers. Balanced 50 adds 20 questions to Express 30 across tactical reads, scoring habits, defense, playmaking and physicality. Only answers in the selected length are scored; results use that length's denominator.

## Screenshots

All screenshots show the live [GitHub Pages edition](https://samli46267.github.io/HoopAtlas/) with the new animated HoopAtlas logo. The local edition includes the full player database and additional development controls.

### Three veterans near median Impact

Open **Compare → Median Impact** to see Josh Giddey, Isaiah Stewart and Brandon Miller together. They are the three closest to the **−0.134 median Impact Score** among 212 players with at least three prior NBA seasons and 350 minutes in 2026–27. This is the full local cohort, not just the web roster. Similar overall scores can come from very different roles.

| Player | Prior seasons | Impact | PPG | RPG | APG |
| --- | ---: | ---: | ---: | ---: | ---: |
| Josh Giddey | 5 | −0.141 | 10.5 | 6.8 | 9.0 |
| Isaiah Stewart | 6 | −0.127 | 10.5 | 4.4 | 0.6 |
| Brandon Miller | 3 | −0.155 | 19.9 | 4.7 | 3.2 |

![The three veterans’ projected trajectories in Compare](docs/screenshots/median-veterans.jpg)

<details>
<summary>See Stewart and Miller in two different color themes</summary>

![Isaiah Stewart’s ten-year forecast in Courtside Pine](docs/screenshots/stewart.jpg)

![Brandon Miller’s ten-year forecast in After Hours](docs/screenshots/miller.jpg)

</details>

### Player Explorer

Search the NBA database, examine player portraits and compare season statistics.

![Player Explorer with player portraits and sortable season statistics](docs/screenshots/explorer.jpg)

### Prime comparisons · 巅峰对比

In [HoopAtlas](https://samli46267.github.io/HoopAtlas/), open **Explorer → Prime**. Check up to three current or historical players, then select **Compare primes**. Picks stay selected across searches and pages. You can also add players in **Compare → Prime**. Switching to **Projections** brings back your separate forecast lineup.

Each column shows 13 stats from **one recorded season**, not a mix of career highs. HoopAtlas picks the highest Impact Score among seasons with at least 350 minutes. If none qualify, it uses all available seasons. Ties go to more games played, then the more recent season. For active players, this is their best season **so far**, not a prediction. The former Mixed view is still available under **Prime → Current + historical primes** in the season menu.

在**球员探索 → 巅峰**中勾选最多三位现役或历史球员，点击**巅峰对比**。搜索和翻页时保留选择，也可在**横向对比 → 巅峰**中添加球员。切换至**预测**可返回原来的预测阵容。

每列的 13 项数据均来自**同一个真实赛季**，不拼接各项生涯最高值。优先选取出场至少 350 分钟、综合影响力最高的赛季；若无符合条件的赛季，则从全部可用赛季中选择。同分时优先选择出场场次更多、年份较近的赛季。现役球员展示的是迄今为止的最佳赛季，并非预测。原混合视图仍可在巅峰模式的赛季菜单中选择**现役本季 + 历史巅峰**。

<details>
<summary>Preview Settings → Theme</summary>

![Theme swatches with Red Rock selected](docs/screenshots/themes.jpg)

</details>

### Scoring Profile & Movement

Inspect both scoring efficiency and shot-location preference alongside recorded post-ups, drives, offensive and defensive speed, activity and more.

![Interactive shot-location breakdown showing five zones and player tracking statistics](docs/screenshots/shot-profile.jpg)

### 100-Question Playbook

Learn through branching ten-player SVG court animations. Preview different decisions, pause or replay a scenario, and rank read priorities.

![Animated basketball playbook paused with ranked tactical answers](docs/screenshots/playbook.jpg)

## Getting Started

### Open the public website (no installation)

**[Open the public GitHub Pages edition](https://samli46267.github.io/HoopAtlas/).** The roster covers every available player-season in the 1990–91 through current-season database, including first-year players with recorded games. Both Legacy and Adaptive ten-year forecasts and four What-If presets (including +1 BPG) are precomputed for each player, including confirmed rookie baselines. Historical forecasts describe the outlook from the selected recorded season, not a retired player's future today. Adaptive comparisons require earlier observable seasons; use Legacy Hybrid for retrospective comparisons when no earlier peers exist. Missing archive years, unconfirmed rookie seasons and unavailable photos are not invented. Player portraits use available verified sources and labeled initials where a real photograph cannot be loaded.

The roster loads by season, and losslessly compressed forecast bundles load only when a player is opened. The [live data summary](https://samli46267.github.io/HoopAtlas/data/summary.json) reports actual coverage. Quiz scoring and matching run on your device. Custom prospects use the same rookie translation formulas and an approximate career forecast based on 144 synthetic reference profiles per model; the four original prospect presets retain their exact precomputed results. Run the local edition for full ML inference. Estimates and interpolated ranges are not independently calibrated.

**Verified public snapshot (January 2, 2027):** 3,275 players, 17,479 player-seasons, 507 current-season players and 67 confirmed current-season rookies. The public portrait lookup includes 622 verified archival identities with NBA and historical-source fallbacks; individual photo availability depends on the source.

### Career charts · 生涯图表

In **Projection**, **Compare**, and **Prospect**, switch **Forecast / Full career** to see all available NBA season statistics alongside the forecast. Full career aligns each player's first available season with season 1, second with season 2, and so on. Solid lines identify observed seasons; dashed lines identify predicted values. Hover to see original calendar seasons and ages. Forecast mode retains matched-season overlays; Compare also supports age and anchor-season alignment. Custom prospects have a translated rookie baseline, not invented NBA history. Seasons before 1990 or missing from the dataset are not fabricated.

Choose **Settings → Measurement units** (also available in Prospect) to switch between feet/inches and pounds or centimeters and kilograms. Movement statistics also change units. Prospect inputs retain their underlying inches when switching, so a unit change does not alter the forecast.

In **Prospect**, editing stats or scouting traits automatically refreshes rookie estimates, the career forecast, tier odds and historical comps after a brief pause (350 ms). The previous result stays visible until the update completes. The manual **Translate & Project** button remains available; invalid inputs do not trigger inference. The public web edition uses reference-based estimates, while the local edition uses the selected installed model.

在 **预测**、**对比** 和 **新秀** 页面切换 **预测 / 完整生涯**，可同时查看已有 NBA 赛季数据与未来预测。完整生涯按每位球员首个可用赛季为第 1 季、第二个为第 2 季逐季对齐；实线代表实际赛季，虚线代表预测。悬停查看实际年份和年龄。预测模式仍保留匹配赛季对齐，对比页也可按年龄或基准赛季对齐。自定义新秀仅有换算的新秀基准，不虚构 NBA 历史或缺失赛季。

在 **设置 → 计量单位**（新秀页也可切换）选择英制或公制：英尺/英寸与磅，或厘米与千克。跑动数据同步切换单位；切换不改变模型的原始输入与预测结果。

在 **新秀** 页面修改数据或球探评分后，停顿 350 毫秒即自动更新新秀数据、预测曲线、层级概率与历史相似球员。更新期间保留上次结果，也可手动点击预测按钮；无效输入不会触发计算。网页版使用参考样本近似预测，本地版使用所选已安装模型。

### Daily data updates · 每日数据更新

**Public website.** GitHub Actions checks ESPN box scores for the current regular season every day at **08:17 UTC (16:17 Beijing time)**, even when your computer is off. GitHub can queue the job, and new games appear only after the source reports them. The job includes newly appearing players, refreshes forecasts whose inputs changed, reuses unchanged model outputs, checks full roster coverage and forecast ranges, and publishes changed data to GitHub Pages. It checks the live player list and [data summary](https://samli46267.github.io/HoopAtlas/data/summary.json) against the published files. The summary's `last_sync_utc` marks the data snapshot, not every scheduled check. Unchanged data or failed validation leaves the previous snapshot in place. Tracking and archival research data have independent coverage limitations.

**Local edition.** Your local database is separate. Use **Model Lab → Sync Live 2026–27 Stats** or the current-season command in step 2 below to update it. Neither daily updates nor Live Sync retrain the models or refresh the separate tracking and replay archives.

**公开网页版：** GitHub Actions 每天北京时间 **16:17** 检查 ESPN 当季常规赛数据，无需开机。任务可能排队，比赛数据以来源更新为准。系统用现有模型重新计算预测，核对球员名单、统计数据和预测区间后，仅发布有变化的数据，并与线上文件比对。若数据未变或校验失败，网站保留上一版。[数据摘要](https://samli46267.github.io/HoopAtlas/data/summary.json) 中的 `last_sync_utc` 是数据快照时间，并非每次检查的时间。

**本地版：** 本地数据库不会自动跟随网站更新。请在模型实验室中手动同步，或使用下方第 2 步的当季更新命令。两种更新均不会重新训练模型，也不会更新独立的追踪数据和历史回测档案。

### Run HoopAtlas locally

Run the full React and FastAPI app locally for the entire player database, every forecast model, custom inputs and live sync. Complete the setup steps below, then keep both servers running. These addresses are shown for reference; they are not hosted on GitHub Pages.

| Local service | Address | Available after |
| --- | --- | --- |
| Web application | `http://127.0.0.1:5173` | Steps 4 and 5 (both servers running) |
| FastAPI interactive docs | `http://127.0.0.1:8000/docs` | Step 4 (backend running) |

### Prerequisites

- Git.
- Python 3.13 (the development environment uses Python 3.13.7).
- Node.js 24 and npm (the development environment uses Node 24.22.2).
- Internet access for the initial data ingestion and optional research snapshots.

The repository includes the original question bank and portrait lookup catalog. Generated SQLite databases, trained models and reports, downloaded portrait caches, virtual environments and installed packages are kept local. The commands below reconstruct the baseline data and models; see [HoopAtlas Omni research models](#hoopatlas-omni-research-models) for the optional research archive and earlier seasons.

### 1. Clone & Set Up the Backend (Windows PowerShell)
```powershell
git clone https://github.com/SamLi46267/HoopAtlas.git
cd HoopAtlas
py -3.13 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 2. Ingest Historical & Live NBA Stats (2000–01 to 2026–27)
```powershell
backend\.venv\Scripts\python.exe backend\data\ingest.py
# Fast refresh of live 2026-27 season only:
backend\.venv\Scripts\python.exe backend\data\ingest.py --current-only
```

### 3. Train the Baseline ML Models
```powershell
backend\.venv\Scripts\python.exe backend\ml\train.py
```

The tracked `backend/data/questions_100.json` already contains the full bilingual question bank. It does not need to be regenerated.

### 4. Run Backend API (`localhost:8000`)
```powershell
backend\.venv\Scripts\python.exe -m uvicorn api.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### 5. Run Frontend (`localhost:5173`)

Open a second PowerShell terminal in the cloned repository:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev -- --port 5173 --host 127.0.0.1
```

**Only after both local servers have started:** open [your local HoopAtlas instance](http://127.0.0.1:5173). If the browser shows a connection error, check that the frontend and backend terminals are still running. For instant online access instead, [open the public website](https://samli46267.github.io/HoopAtlas/).

### 6. Run Tests & Production Build

From the repository root:

```powershell
backend\.venv\Scripts\pytest.exe backend\tests -v
cd frontend
npm.cmd run build
```

The full research test suite requires the optional research data and models described below.

## AI Agent (local edition)

The full local app includes an **AI Agent** tab for independent scouting and forecast review. It is not included in the GitHub Pages edition.

1. Open **Projection**, **Compare**, **Custom Prospect**, or a **Career Replay** in Model Lab. Generate the forecast you want to investigate, including any What-If scenario.
2. Click **Review with AI**. HoopAtlas captures the displayed result, its model and relevant inputs and evidence. A new capture starts a new review; switching tabs preserves the current review.
3. Edit the review task. Use **Copy agent brief** or **Download JSON** and give it to Codex, Antigravity, Claude Code, DeepSeek, or another agent of your choice. An agent with access to your local machine can inspect the [local API documentation](http://127.0.0.1:8000/docs) and fetch additional read-only forecast evidence.
4. Paste its findings into **Agent analysis** and save the review as JSON.

**Optional direct connection:** If you already have [Ollama](https://ollama.com/) running on the same machine, enter the exact tag of an installed local chat model (for example, `deepseek-r1:8b`) and click **Run locally**. The backend sends the task and captured evidence to the fixed loopback endpoint `http://127.0.0.1:11434/api/chat`. No shared API key, automatic model downloads, shell execution, or cloud AI service is built in. Choose a non-cloud model with sufficient context for the snapshot; this feature does not control the privacy settings of external agents or the local model service.

AI feedback is commentary, not a calibrated model prediction. It never changes HoopAtlas model weights, forecasts, or the database. Verify its claims against the underlying statistics and out-of-time benchmarks. Sharing with external agents is opt-in and subject to their own privacy policies.

## Architecture

```mermaid
flowchart LR
    A["ESPN box scores<br/>NBA tracking & historical sources"] --> B["SQLite data & research archive"]
    B --> C["Feature engineering"]
    C --> D["Legacy Hybrid / HoopAtlas Omni / Adaptive Ensemble"]
    B --> E["FastAPI"]
    D --> E
    E --> F["React + TypeScript"]
    F --> G["Explorer · Projections · Compare<br/>Prospect · Playbook · Model Lab<br/>AI Agent (local only)"]
```

| Layer | Implementation |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, Recharts, Lucide |
| API | FastAPI, Pydantic, Uvicorn |
| Storage | SQLite, JSON question bank, joblib model artifacts |
| Machine learning | scikit-learn gradient boosting, Ridge, historical peers and age curves |
| Research ingestion | HTTPX, pandas, DuckDB |

```text
hoopatlas/
├── frontend/
│   └── src/
│       ├── pages/        # Seven lazy-loaded workspaces (six on the web)
│       ├── components/   # Charts, court, settings, search and cards
│       ├── i18n/         # English / 中文 translations
│       └── api/          # Typed API client
├── backend/
│   ├── api/              # FastAPI routes and request schemas
│   ├── data/             # Ingestion, research archive, quiz and SQL
│   ├── ml/               # Training, forecasts, comparisons and replays
│   └── tests/            # System and research tests
└── docs/screenshots/     # Captured application previews
```

## HoopAtlas Omni research models

The original database, ingestion, questions and projection bundle remain in place. The additional `backend/data/omnicourt.sqlite` archive is joined through read-only views. The research engine has its own `omnicourt-v1.joblib` and benchmark report. Combined · Adaptive Ensemble is the default for new browser sessions without a saved model preference; Legacy Hybrid remains available and is the fallback when the research artifact is not installed.

Select **Combined · Adaptive Ensemble** from Projection, Settings, Compare, Custom Prospect or Model Lab. The selection applies to Projection, Compare, What-If and Custom Prospect. Adaptive Ensemble blends five installed components: HoopAtlas Omni, base-stat gradient boosting, Ridge, historical peers and age curves. It estimates nonnegative weights from earlier validation seasons for each target, forecast horizon and input-coverage level; unavailable or weak components can receive zero weight. Expand **Model weights & calibration** under the projection chart to inspect the actual contributions. Individual models and Legacy Hybrid remain selectable; the combined model does not guarantee the lowest error for every statistic and does not execute the external proprietary models listed in the research references.

### NBA tiers and rookie ladder

Use **Explorer → Rookie ladder** to see one season's first-year players, ordered by grade and then Impact. The ladder uses actual season appearances, not the sometimes missing or inconsistent experience field. The first archive season requires supporting draft evidence. Grades are statistical estimates, not awards or draft rankings.

| Rookie grade | First qualifying rule, in order | Starting age-curve share |
| --- | --- | ---: |
| R1 · Elite | 600+ minutes and either Impact ≥4.2 or 19+ PPG in 24+ MPG | 55% |
| R2 · Standout | 350+ minutes and either Impact ≥1 or 15+ PPG | 25% |
| R3 · Starter | 24+ MPG or Impact ≥−0.5 in 350+ minutes | 10% |
| R4 · Rotation | 14+ MPG | 2.5% |
| R5 · Developing | Other first-year players | 0% |

The separate NBA ladder uses **Superstar** (Impact ≥6.5), **Star** (≥5.2), **All-Star** (≥4.2), **Starter** (≥1.8 or 24+ MPG) and **Bench**. Their starting age-curve shares are 60%, 35%, 20%, 5% and 0%. **High upside** adds 35 percentage points through age 23 for players with 600+ minutes, 24+ MPG and either Impact ≥4.2 or standout scoring (19 PPG through age 20, then 21, 23 and 25 PPG at ages 21–23).

For Impact and PPG only, the higher of the NBA and rookie shares shifts the baseline toward the player's production plus historical age changes. The share ramps from zero at 350 minutes to full strength at 900 and tapers after age 24. Below 350 minutes the grade is provisional. Legacy uses its existing position-specific aging deltas; Adaptive blends its calibrated forecasts with the age component, including the bands. The rule is heuristic, not a probability or a guarantee of annual improvement. The adjusted intervals have not been separately calibrated.

**Peak** describes the best median Impact season over the next ten years. The existing five-year outcome classifier and quiz starter pool remain separate. What-If holds the observed tier fixed. Standalone components, survival and Custom Prospect keep their original predictions.

### Elite rim protection and What-If Lab

Legacy Hybrid and Adaptive Ensemble now preserve demonstrated elite blocking rates for young NBA players. Eligibility requires age 26 or younger and at least three of the last four seasons (including the latest) with 500+ minutes, 2.8+ BPG and 3.4+ blocks per 36 minutes. The forecast blends toward the observed minutes-weighted block rate at projected playing time, with up to 95% weight that tapers after age 27. The BPG range shifts with the median; the intervals have not been independently recalibrated.

In the installed snapshot, Victor Wembanyama recorded a weighted 4.12 blocks per 36 minutes. His next-season median rises from 2.07 to 3.83 BPG in Legacy and from 3.06 to 3.69 in Adaptive. The +1 BPG What-If preset selects the blocks chart automatically and projects 4.92 BPG next season in Legacy (4.69 in Adaptive). These are conditional estimates; historic records are not guaranteed, and aging or reduced minutes can still lower production.

The full local Lab allows independent blocks and steals adjustments. The public edition includes the four precomputed presets. Observed eligibility stays fixed when applying scenarios. Existing historical replay benchmarks do not validate the new rim-protection rule.

![Victor Wembanyama's connected historical, baseline and What-If blocks curves](docs/screenshots/projection.jpg)

Open a rookie in Explorer, or check **Rookie seasons** in Compare, to project from first-year stats. The rookie preset compares Dybantsa, Durant and Edwards at their own debuts. These are retrospective scenarios using today's models and the radar still shows career DNA. For a test trained only on earlier outcomes, use **Model Lab → Career Replay**.

### Data and provenance

| Verified research coverage | First season | Linked player-seasons |
| --- | --- | ---: |
| Advanced efficiency/usage | 1996–97 | 15,034 |
| Shot locations and recorded shot types | 1996–97 | 14,971 |
| Speed/distance and drives | 2013–14 | 7,414 each |
| Post-up play type | 2015–16 | 1,744 |
| Hustle/activity | 2016–17 | 5,926 |

The installed combined dataset has 17,478 player-seasons and 3,275 players. No seasons before 1990–91 are included. The original ESPN statistics cover 2000–01 onward. The earlier archive is [www.databaseBasketball.com](https://www.databasebasketball.com/stats_download.htm) via [Persistfolio NBA Careers & Eras](https://www.persistfolio.com/datasets/nba-careers-eras); the supplemental NBA.com statistics are supplied through [SportsDataverse](https://github.com/sportsdataverse/sportsdataverse-data/blob/main/DATA-USE.md), attributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Exact source URLs, snapshot dates and row counts are recorded in the research database. Player identifiers are reconciled with the [NBA player ID crosswalk](https://github.com/djblechn-su/nba-player-team-ids).

Shot attempts are partitioned into rim, other paint, mid-range, corner three and other three; frequencies and accuracies are kept separately. Recorded fadeaways, pull-ups, step-backs, hooks, post-ups and drive fouls are modeled where present. No unavailable pump-fake, acceleration or physiological stamina measures are invented. Speed, distance and hustle are workload observations, not measures of defensive desire. Dated interview notes are qualitative evidence only, not a personality score. Missing features remain missing; historical coverage is uneven. Early archive seasons lack double-/triple-double bonuses.

The linked portrait inventory currently has 3,096 locally cached players; 179 historical players lack confirmed local images and retain the labeled fallback. Photos are never synthesized as real players. Portraits can be sourced at runtime from the catalog; the optional local research portrait cache can be refreshed from the backend directory using `.\.venv\Scripts\python.exe -m data.omni_portraits` with the project virtual environment.

### Validation

Completed outcomes through 2025–26 are used for training and scoring; 2026–27 season-to-date is an input only. Each horizon has a separate time-ordered holdout ending in 2025–26. Lower MAE is better; this is an error measurement, not an accuracy percentage.

| Horizon | No-change Impact MAE | HoopAtlas Omni Impact MAE | Adaptive Impact MAE | Adaptive PPG MAE | Adaptive Impact range coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| +1 | 1.51286 | 1.37263 | 1.36747 | 2.64678 | 69.17% |
| +5 | 2.19285 | 1.68458 | 1.65208 | 3.66995 | 80.51% |
| +10 | 3.24169 | 1.92342 | 2.04143 | 4.37248 | 77.94% |

The nominal 80% range is not a guarantee: coverage varies by horizon and model. No model wins every target. Stats are scored conditional on playing at least ten NBA games; survival is the probability of reaching that threshold in the specified future season.

### Career Replay

Open **Model Lab → Career Replay**. The default case is Kevin Durant at the end of 2007–08. Select 2008–09 to include his sophomore season as well. The 2014–15 and 2015–16 cohorts provide additional held-out cases across players. Each cohort includes all first-/second-year players meeting 15 games and 250 minutes, not just players who later become stars.

![Career Replay comparing Kevin Durant's actual scoring against a ten-year prediction using only data available through his rookie season](docs/screenshots/career-replay.jpg)

Models are refitted for the selected season and horizon, using training labels ending at or before the cutoff. Calibration folds also end before or at that cutoff. Era-local inputs exclude later physical measurements and use season-derived roles; the archive itself was compiled retrospectively. Earlier long horizons without enough independent calibration history borrow shorter-horizon weights and widen their ranges. Observed future statistics are revealed after forecasting. A missed season is not zero production and does not mean permanent retirement. Cohort errors pool the evaluated player-seasons.

The installed replay covers **339 player-cutoff cases (271 distinct players)**. Across all four cohorts and ten horizons, base Adaptive's pooled Impact MAE was 1.81732 vs. 2.17004 for no-change; PPG MAE was 3.67405 vs. 4.20702, and survival Brier score was 0.17295 vs. 0.42006. The PPG error was nearly tied with Ridge (3.67476).

Choose **Adaptive · tier-adjusted** to compare the tier rule against **Adaptive · base**. Both use the same cutoff forecasts. On 1,966 scored player-seasons the adjusted Impact MAE was 1.810 and PPG MAE was 3.657. Only two rookie cases qualified for R1, so this comparison cannot establish general accuracy for future superstars. The original base forecast metrics are shown below.

| Durant cutoff | Next-season PPG: predicted / actual | 10-year Adaptive PPG MAE | No-change MAE | Age-curve MAE |
| --- | ---: | ---: | ---: | ---: |
| 2007–08 (rookie) | 20.90 / 25.30 | 6.72 | 7.33 | 3.22 |
| 2008–09 (sophomore) | 24.87 / 30.10 | 4.46 | 2.44 | 1.41 |

Durant substantially outperformed the ensemble's median. The nominal 80% PPG range contained four of ten future seasons from his rookie cutoff and eight of ten from his sophomore cutoff. The simple age curve performed best on both Durant cases for PPG; the cohort result favors the learned ensemble overall. These are held-out observations, not reasons to retroactively change the forecast weights.

### Reproduce the research artifacts (optional)

Run only when intentionally refreshing or rebuilding the research snapshot. These commands create/rebuild the separate research artifacts; neither training command overwrites the legacy model.

```powershell
cd backend
& .\.venv\Scripts\python.exe -m pip install -r requirements-research.txt
& .\.venv\Scripts\python.exe -B -m data.omni_history
& .\.venv\Scripts\python.exe -B -m data.omni_sources
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& .\.venv\Scripts\python.exe -B -m ml.train_omni
& .\.venv\Scripts\python.exe -B -m ml.replay_omni
```

Regular Live Sync continues updating the original box score source; it does not refresh the separate tracking archive or retrain models. Replay results are cached in `omnicourt-replay.json`; API requests never fit models or download data.

## Scope & Limitations

- HoopAtlas is a basketball analytics and educational research tool, not an official NBA scouting service. Forecast distributions are estimates, not promises about future careers.
- Historical observations and tracking data are uneven across eras. Missing or unverified attributes are not silently presented as measured facts.
- Third-party datasets and player photography remain subject to their respective source terms and rights. The captured previews show the full local and Pages editions at a fixed point in time.
- The Pages edition uses selected outputs, not hosted Python inference. The database, trained model files and downloaded portraits are excluded. Shot and tracking summaries are derived from [SportsDataverse / NBA.com](https://github.com/sportsdataverse/sportsdataverse-data) (CC BY 4.0); box-score inputs include ESPN. See the data scripts for provenance.

### Rebuild the Pages edition

With the full research installation prepared, run from the project root. Use a fresh output directory. Review the generated files before publishing only the `site` directory to the `gh-pages` branch.

```powershell
& backend\.venv\Scripts\python.exe -B backend\export_pages.py site\data
cd frontend
npm.cmd run build -- --mode pages --outDir ../site
```

---

<div align="center">
  <strong>HoopAtlas</strong> · Built for the next generation of basketball scouting.
  <br/>
  <a href="#getting-started">Run HoopAtlas locally</a> · <a href="#features">Explore features</a>
</div>

## Schematic layout revision (2026-12-07)

Open `Receiver_Moving_Core.asc` or `Receiver_Static.asc` in LTspice and click Run. Keep `models/` and `symbols/` beside the schematics. No scripts or extra configuration are required for the default transient run.

- Main signal path, filter feedback, FDA cross-feedback and input/output shunt networks now use continuous wires. Power rails, ground and named probe nodes are retained.
- Both ASC files preserve their original electrical topology, device values, parameters and simulation directives. Five non-polar resistor/capacitor pin orientations are reversed for readability; electrical connectivity is unchanged. The THS4551 symbol VOCM lead was repositioned without changing its SPICE pin order.
- The uploaded Moving Core ASC contains a `CM` 1G resistor at the secondary centre tap; the Static ASC and historical CIR decks ground that tap directly. This pre-existing difference is deliberately retained. Historical CIR/results and preview PNG/SVG files are not regenerated and must not be treated as results of the revised ASC.
- Static connectivity check: Moving Core 96 pins / 25 nets; Static 94 pins / 24 nets. Each schematic has 60 flags rather than 94, including ground flags. A separate layout preview was visually inspected; native LTspice rendering/execution was not performed.
- Generated root-level RAW files removed; previous LTspice log retained under verification as historical evidence. Existing analysis scripts/results are otherwise retained.

---

# LVDT 接收鏈：移動鐵芯 → INA821 → 二階濾波 → 差分 ADC driver

呢個 project 已按你板上嘅 **1.5 V reference** 同 **3.0 V ADC reference** 設定。接收鏈保留雙電源、雙極性訊號，最後先用 THS4551 衰減、加 1.5 V 共模，再送去 STM32G4 嘅差分 ADC 輸入。

**實際執行：ngspice 42，PSpice compatibility，KLU solver。** 本環境無法執行 Windows LTspice；所以附上嘅 `.asc`、`.asy`、`.cir` 已做接線、模型接腳及檔案相依檢查，但未經原生 LTspice 執行。圖表係已完成嘅 SPICE 模擬結果。`.asc` 係可編輯原理圖；SVG/PNG 係同一份元件／接線資料產生嘅預覽。

## 開檔

1. 解壓成一個完整資料夾，保留 `models/` 同 `symbols/`。
2. LTspice 開 `Receiver_Moving_Core.asc`，Run。先睇 `V(XCORE)`、`V(SA)`、`V(SB)`、`V(INA_OUT)`、`V(FILT_OUT)`、`V(ADC_P)`、`V(ADC_N)` 同 `V(ADC_P,ADC_N)`。
3. `Receiver_Static.asc` 用固定 +5 mm；可修改 `.param Xpos`。兩個 ASC 都有同名 `.plt` 波形設定。
4. `.cir` 可以直接用 LTspice 開啟及執行，唔需要再畫元件。
5. 模型符號嘅腳號係 **SPICE 模型順序，唔係 PCB package 腳號**。實板 THS4551 嘅 **PD 接 VS+** 才會正常開啟；廠方七腳 macro 無模擬 PD。

| 檔案 | 模擬範圍 | 已完成嘅運算 |
|---|---|---|
| `Receiver_Moving_Core.asc / .cir` | 完整接收鏈；鐵芯 ±4 mm、100 Hz；10 kHz、10 Vpk primary 激勵 | 12 ms transient，最大步長 100 ns |
| `Receiver_Static.asc / .cir` | 完整接收鏈；+5 mm | 1 ms transient，最大步長 50 ns |
| `Receiver_Static_Negative.cir` | 完整接收鏈；−5 mm | 同上 |
| `Receiver_Null.cir` | 完整接收鏈；0 mm | 同上 |
| `Receiver_AC.cir` | 完整接收鏈；固定 +5 mm | 100 Hz–10 MHz AC sweep |
| `ADC_Driver_Load.cir` | **獨立 THS4551 + 取樣負載測試**；filter output 用 4.54 Vpk、10 kHz 低阻源代替 | 120 µs transient，最大步長 5 ns |
| `ADC_Driver_Unloaded.cir` | 同一個獨立 driver，移除開關取樣負載 | 比較基準 |

完整鏈嘅 transient 包括 ADC 腳上嘅 reservoir 同固定 5 pF／腳負載。**開關取樣測試係另一個獨立 driver fixture**；並無完成「三線圈＋全部接收 IC＋開關 ADC」同時運算嘅穩態測試。嗰個合併測試超出執行時限，無用未完成數據作結果。

## 電路數值

| 級數 | 本版設定 | 用途 |
|---|---|---|
| 線圈 | primary：50 Ω、5 mH；secondary：各 75 Ω、5 mH；假設五線制、secondary CT 接地 | 包括三組繞線、互感、線損、電容及 primary core-loss 電阻 |
| INA821 | ±12 V；REF=0 V；G=1，**兩隻 RG 腳開路** | 高阻差分接收；輸出保留正負電壓 |
| 輸入網絡 | 每邊 100 Ω、1 MΩ DC return；差分 100 pF | 有限輸入阻抗及濾波 |
| OPA192 filter | ±12 V；unity-gain Sallen–Key；R1=R2=2.26 kΩ；C1=2 nF、C2=1 nF | 理想 f0=49.80 kHz、Q=0.7071；C1 由第一個 R/C 節點接 filter output |
| THS4551 | 3.3 V；VOCM=**1.5 V**；兩隻 RG=2 kΩ、兩隻 RF=1.1 kΩ | 差分訊號增益 0.55；feedback 要交叉接對面輸出 |
| ADC 腳網絡 | 每腳串 22 Ω；兩腳間 1 nF；每腳對地 5 pF | 隔離 FDA 與容性負載，提供局部充電 reservoir |
| ADC reference | VREF+=**3.0 V**，VREF−=0 V；VDDA 假設 3.3 V | 每腳 0–3 V；差分範圍 −3…+3 V |

理想訊號關係：

\[
V_{ADC+}=1.5+\frac{0.55\,V_{filter}}2,\qquad
V_{ADC-}=1.5-\frac{0.55\,V_{filter}}2.
\]

所以放大器嘅差分輸出可以係正負，每隻 ADC 腳就圍住 1.5 V 擺動。3.3 V 係 driver 供電，唔係今次 ADC 嘅 full-scale reference。`REF3` 理想源用作標示及範圍核對；本 project 無完整 ADC 轉換模型。

## 已算出嘅結果

以下係假設線圈、理想供電／reference、25°C。靜態數字取 0.5–1 ms；移動數字取 2–12 ms。

| 條件／節點 | 結果 |
|---|---|
| +5 mm：secondary 1 / 2 | 約 6.88 / 2.34 Vpk |
| +5 mm：INA821 output | −4.546…+4.544 V |
| +5 mm：filter output | −4.542…+4.540 V |
| +5 mm：ADC_P | 0.2501…2.7491 V |
| +5 mm：ADC_N | 0.2521…2.7482 V |
| +5 mm：ADC 差分 | −2.4982…+2.4971 V |
| +5 mm：實際輸出共模 | 1.49869…1.50104 V |
| −5 mm | secondary 幅度互換；差分反相；每腳仍約 0.25…2.75 V |
| ±4 mm、100 Hz 移動 | ADC 差分約 ±1.982 V；每腳約 0.508…2.492 V |
| filter @10 kHz | 增益 0.99922；相位 −16.66° |
| FDA＋輸出 RC @10 kHz | 差分增益 0.55000；相位 −0.166° |

0 mm 時宏模型仍有細小 offset／有限 CMRR 殘餘；差分波形約 9.9–137.5 µV。**呢個係確定性殘餘，唔係 noise 測量。** 各級數值、共模範圍同運算筆數見 `results/metrics.json`。

`results/receiver_results.png` 有各級波形；`moving_core.gif` 將一個 10 ms 物理週期放慢到 4 秒。動畫嘅鐵芯形狀係示意；位置、互感數值同電壓波形取自 SPICE。灰色虛線係縮放後嘅 primary excitation，方便觀察相位翻轉。

同步解調係對已存波形做嘅 Python 後處理示範：320 kS/s、每個 carrier 32 點、sine/cosine 投影，以固定 +5 mm 嘅相位校正。保留 signed in-phase 分量才能辨認方向；直接用 `sqrt(I²+Q²)` 會失去正負。未加入 ADC 量化，亦唔係已跑過嘅 STM32 firmware。

## 「移動鐵芯」模擬咗乜

`models/Moving_LVDT.lib` 係一個**互易三繞組磁性等效模型**。定義 u=limit(x/5 mm,−1,+1)：

\[
L_p=5\text{ mH}(1-0.05u^2),\quad
L_{s1}=5\text{ mH}(1+0.10u),\quad L_{s2}=5\text{ mH}(1-0.10u)
\]
\[
k_{p1}=0.45+0.20u,\quad k_{p2}=0.45-0.20u,\quad k_{12}=0.15,
\qquad M_{ij}=k_{ij}\sqrt{L_iL_j}.
\]

用三個 flux-linkage 狀態實現 `λ=L(x)i`、`v=dλ/dt`，因此包括負載反映返 primary、`M di/dt` 同鐵芯移動嘅 `(dM/dt)i`。`FLUXSCALE=5u` 只係內部數值狀態單位轉換；積分用電容唔係真實線圈電容。

三組繞線有串聯電阻；primary 並聯 core-loss 5 kΩ；另有 primary／secondary、繞組間及 cable 電容。L(x) 矩陣喺 ±5 mm、1001 點檢查均為正定，最小 eigenvalue 1.729 mH。

**以上 R/L/k、行程、電容及 core-loss 都係假設，未用你隻 LVDT 量度值校準。** 佢係線性磁性等效模型；無指定合金嘅 B–H 曲線、飽和、磁滯、頻變渦流模型或力學慣性。位置由電壓源指定（1 V=1 mm），唔係有限元素模擬。要預測實際 sensor 嘅 µm 精度，須用不同位置、頻率嘅阻抗及 secondary ratio 量度結果校準。

## ADC 取樣負載及 14-bit

獨立 driver fixture 用 ST datasheet 嘅典型 **5 pF／腳** 作參考。`Rsw=1 kΩ` 係假設；轉換時將 sampling capacitor reset 到 1.5 V 係清楚標明嘅 stress approximation，唔係 ST 內部 SAR 電路。sample rate=320 kS/s；acquisition=294.12 ns，相當於假設 42.5 MHz ADC clock 嘅 12.5 cycles。結果及誤差定義見 `results/ADC_driver_loading.png`、`ADC_driver_end_acquisition.csv` 同 metrics。

啟動後量度 36 個 sample，喺 acquisition pulse 開始下降前 2 ns，比較有／無 sampling load 嘅 ADC 腳差分電壓，最大差值約 **19.4 µV**。呢個結果只驗證所假設負載下嘅 driver 充電擾動，唔包括 ADC 轉換誤差。

開關電阻與 5 pF 造成約 5 ns 追蹤延遲。10 kHz 斜率下，held voltage 同「同一刻」輸入有約 0.78 mV 差值；呢個主要係確定性時間延遲，唔應當作 RMS noise。比較充電擾動時，用有／無 sampling load 嘅 driver 在相同時刻比較。

3 V reference、差分 ±3 V 嘅 14-bit 範圍係 **6 V span**：1 LSB=366.2 µV；半 LSB=183.1 µV。呢個只係誤差比較尺度，**本次無證明 14-bit ENOB／14-bit 絕對精度**。完整鏈 noise analysis 未成功完成：ngspice 42 嘅 KLU 未支援 `.noise`；換用 SPARSE 時廠方 macro 未收斂。因此無將任何 noise／ENOB 數字當成模擬結果。

以 STM32G474 作 G4 代表，其 ADC 係原生 12-bit，硬件 oversampling 可增加輸出解析度。理想、無相關 noise 下，16 次 oversampling 可以增加 2 bits；唔代表 INL、reference noise、激勵漂移、失真同實際 ENOB 一齊變成 14-bit。LVDT 應先保留 carrier 相位做同步解調，再按位置頻寬平均；直接跨不同相位平均 carrier 會改變訊號。

實際 1.5 V／3 V reference IC、輸出阻抗、供電 ripple、ADC noise／DNL／INL、clock jitter、元件誤差及 PCB 寄生未加入。THS4551 用作衰減器時需按 datasheet §10.1.6 留意補償；本版已驗證閉環 AC 及所列暫態，未做迴路 phase margin／PCB 寄生分析。可預留兩隻 RF 並聯 CF 同輸入差分 CS 嘅補償位，再按實際版圖測試決定。

## 調參及重現

激勵改 `.param Fexc / ExcPk`；靜態位置改 `Xpos`；移動改 `Xamp / Fmove`。線圈改 `Moving_LVDT.lib` 嘅參數及 L(x) 函數；secondary 最大電壓有變，就重算 FDA 衰減比例：`RFFDA/RGIN ≤ 2×(1.5−每腳餘量)/Vfilter_pk`。本例每腳預留約 0.25 V，所以 4.54 Vpk 對應增益約 0.55。

本次 primary 用**理想 10 Vpk source**，並未合併上一份 Class AB excitation project。接收 IC 使用廠方 macro，唔係理想 op-amp；reference／供電暫用理想源。

已存 CSV 有標明重採樣間距，唔係全部 solver 時間點。實際運算 netlist 同 log 喺 `verification/executed_ngspice/`；只有 ngspice 語法／路徑轉換及數值收斂設定，三份廠方模型原檔不改，SHA-256 見 `MODEL_SOURCES.json`。

如裝有支援 KLU／XSPICE 嘅 ngspice，可用 `python tools/simulate_ngspice.py Receiver_Static` 重跑；若需指定 XSPICE 模組，增加 `--cm-dir /path/to/ngspice/modules`。全部七個 case 跑完後，`python tools/plot_results.py` 同 `python tools/plot_adc.py` 可重建圖表，需 numpy、matplotlib、Pillow。

## 主要資料來源

- [TI INA821 datasheet](https://www.ti.com/lit/ds/symlink/ina821.pdf)；[官方模型 SBOMAQ6B](https://www.ti.com/lit/zip/sbomaq6)，Final 1.1，07DEC2022。
- [TI OPA192 datasheet](https://www.ti.com/lit/ds/symlink/opa192.pdf)；[官方模型 SBOM862F](https://www.ti.com/lit/zip/sbom862)，Final 1.7，26AUG2022。
- [TI THS4551 datasheet](https://www.ti.com/lit/ds/symlink/ths4551.pdf)，§10.1.5 PD、§10.1.6 衰減器補償；[官方模型 SBOMB92B](https://www.ti.com/lit/zip/sbomb92)，Rev A，06-10-2021。
- [ST STM32G474 datasheet](https://www.st.com/resource/en/datasheet/stm32g474re.pdf)，ADC operating conditions：輸入範圍、共模及典型 sampling capacitance。未指定你塊板嘅確實 G4 型號，故以 G474 為例。
- [TE LVDT tutorial](https://www.te.com/en/products/sensors/position-sensors/resources/lvdt-tutorial.html)；[ADI LVDT 原理](https://www.analog.com/en/resources/analog-dialogue/articles/linear-variable-differential-transformers.html)。只用作物理結構參考，並無提供本模型嘅 sensor 參數。
- [ADI LTspice netlist reference](https://analogdevicesinc.github.io/ltspice-reference/ai_ref/SPICE-SYNTAX-REFERENCE.html)；[ngspice 42 manual](https://ngspice.sourceforge.io/docs/ngspice-42-manual.pdf)。

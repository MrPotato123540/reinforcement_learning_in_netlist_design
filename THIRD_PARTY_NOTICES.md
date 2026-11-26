# Third-Party Notices / Üçüncü Taraf Bildirimleri

Bu depodaki **kaynak kodun tamamı** proje ekibi tarafından sıfırdan yazılmıştır ve MIT lisansı ile
dağıtılır (`LICENSE`). Aşağıdaki yazılım ve veri kümeleri **depoya kopyalanmaz**; çalışma
zamanında bağımlılık olarak kullanılır veya kullanıcının kendi kopyasından yerel olarak üretilir.

## Çalışma zamanı araçları (depoda yok, kullanıcı kurar)

| Bileşen | Kullanım | Lisans | Kaynak |
|---|---|---|---|
| ABC (Berkeley) | Mantık sentezi komutları (b, rw, rf, rs …), `strash`, `comb` | ABC lisansı (BSD benzeri, UC Berkeley) | https://github.com/berkeley-abc/abc |
| abc_py | ABC'yi Python içinden çağırma (yerelde derlenir, `scripts/build_abc_py.sh`) | MIT | https://github.com/krzhu/abc_py |
| Yosys | RTL → AIG dönüşümü (`synth -noabc`, `aigmap`) | ISC | https://github.com/YosysHQ/yosys |
| YoWASP Yosys | Yosys'in pip ile kurulan WebAssembly sürümü (isteğe bağlı) | ISC | https://github.com/YoWASP/yosys |
| sv2v | SystemVerilog → Verilog | BSD-3-Clause | https://github.com/zachjs/sv2v |

## Python kütüphaneleri

| Paket | Lisans |
|---|---|
| PyTorch | BSD-3-Clause |
| Gymnasium | MIT |
| Stable-Baselines3 | MIT |
| NumPy, SciPy, pandas | BSD-3-Clause |
| Matplotlib | Matplotlib License (PSF tabanlı) |
| PyYAML | MIT |
| rliable | Apache-2.0 |
| pytest | MIT |

## Veri kümeleri (depoda yok, betikle üretilir)

| Veri | Lisans | Not |
|---|---|---|
| EPFL Combinational Benchmark Suite | MIT | `scripts/prepare_data.py` resmi depoyu klonlar ve ABC `strash` ile yeniden yazar. |
| BLogic MCU (BLogic Mikroelektronik) özgün RTL | **GPL-3.0-only** | Üretilen AIG'ler RTL'nin türev eseridir; GPL koşulları gereği bu MIT depoya **konmaz**, kullanıcının kendi checkout'undan yerel olarak üretilir. |
| OpenHW CV32E40P çekirdeği (BLogic içinde) | Solderpad Hardware License 0.51 | Aynı şekilde yalnızca yerel üretim. |
| verilog-uart (Alex Forencich), BLogic UART sarmalayıcısı içinde | MIT | — |

## Yöntemlerin alındığı çalışmalar (kod kopyalanmamıştır)

Aşağıdaki çalışmaların **fikirleri/yöntemleri** makaledeki tanımlarından yola çıkılarak yeniden
gerçeklenmiştir; kaynak kodlarından satır kopyalanmamıştır.

| Çalışma | Kodu / lisansı | Bizdeki karşılığı |
|---|---|---|
| DRiLLS (Hosny vd., 2020) | MIT | `lsrl/features.py` içindeki `drills` durum modu (makaledeki öznitelik listesi) |
| AlphaSyn (Pei vd., 2023) | — | `lsrl/env.py` ödül fonksiyonu (Denklem 3); `lsrl/search.py` içinde max ile geri yayılım fikri (Denklem 6) |
| UCT (Kocsis ve Szepesvári, 2006) | — | `lsrl/search.py` seçim formülü |
| Rethinking RL for LS (Zhu/Kim vd., 2022) | — | Hipotezlerimizin karşı tezi; deney tasarımı |
| ABC-RL (Chowdhury vd., 2024) | GPL-3.0 | **Kod kullanılmadı.** Yalnızca literatürde atıf. |
| abcRL (Zhu vd., 2020) | MIT | 7 eylemlik ABC eylem kümesi tanımı (makaleden) |
| Double DQN, Dueling DQN, DDQL, PPO | — | `lsrl/agents/` (makale denklemlerinden sıfırdan) |
| rliable / IQM (Agarwal vd., 2021) | Apache-2.0 | `analysis/analyze.py` kütüphane olarak çağırır |

Lisans bilgisi olmayan depolar (ör. RL4LS, EDA4SAT) "tüm hakları saklı" sayıldığından bunlardan
hiçbir kod alınmamıştır.

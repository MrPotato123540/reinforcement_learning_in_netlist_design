# LSRL deney özeti

Skor: resyn2'ye göre AND düğümü iyileşmesi (%) = 100·(A_resyn2 − A)/A_resyn2, yüksek daha iyi. IQM ve %95 güven aralıkları (GA): Agarwal ve ark. (2021), tabakalı bootstrap.


## E1 — Permütasyon testi

**E1: resyn2'nin 10 komutunun 200 rastgele permütasyonu (AND düğüm sayısı)**

| Devre | Küme | Başlangıç | resyn2 | Min | Medyan | Maks | Fark | resyn2'den iyi |
|---|---|---|---|---|---|---|---|---|
| blogic_gpio | BLogic MCU | 584 | 517 | 515 | 517 | 535 | 3.9% | 40% |
| cv32e40p_compressed_decoder | BLogic MCU | 916 | 481 | 448 | 481 | 512 | 14.3% | 48% |
| cv32e40p_alu_div | BLogic MCU | 2220 | 2012 | 1991 | 2032 | 2084 | 4.7% | 32% |
| blogic_i2c_master | BLogic MCU | 2232 | 1877 | 1838 | 1885 | 1948 | 6.0% | 32% |
| blogic_uart | BLogic MCU | 2524 | 1911 | 1900 | 1947 | 2016 | 6.1% | 3% |
| cv32e40p_decoder | BLogic MCU | 2579 | 1435 | 1276 | 1424 | 1528 | 19.7% | 63% |
| blogic_timer | BLogic MCU | 3100 | 2751 | 2744 | 2795 | 2877 | 4.8% | 12% |
| cv32e40p_alu | BLogic MCU | 10411 | 9170 | 8805 | 9140 | 9460 | 7.4% | 61% |
| cv32e40p_mult | BLogic MCU | 19964 | 19678 | 19575 | 19659 | 19724 | 0.8% | 76% |
| blogic_ai_accelerator | BLogic MCU | 30611 | 24064 | 23861 | 24380 | 24964 | 4.6% | 10% |
| blogic_qspi_master | BLogic MCU | 93744 | 43370 | 41182 | 43858 | 60234 | 46.3% | 49% |
| epfl_i2c | EPFL ayrılmış | 1342 | 1162 | 1147 | 1175 | 1206 | 5.1% | 8% |
| epfl_max | EPFL ayrılmış | 2865 | 2834 | 2822 | 2835 | 2865 | 1.5% | 6% |
| epfl_sin | EPFL ayrılmış | 5416 | 5039 | 5032 | 5059 | 5110 | 1.6% | 3% |
| epfl_arbiter | EPFL ayrılmış | 11839 | 11839 | 11839 | 11839 | 11839 | 0.0% | 0% |
| epfl_ctrl | EPFL eğitim | 174 | 108 | 102 | 110 | 119 | 16.7% | 14% |
| epfl_router | EPFL eğitim | 257 | 177 | 158 | 184 | 230 | 45.6% | 28% |
| epfl_int2float | EPFL eğitim | 260 | 214 | 208 | 215 | 220 | 5.8% | 30% |
| epfl_dec | EPFL eğitim | 304 | 304 | 304 | 304 | 304 | 0.0% | 0% |
| epfl_cavlc | EPFL eğitim | 693 | 662 | 650 | 660 | 670 | 3.1% | 64% |
| epfl_priority | EPFL eğitim | 978 | 676 | 611 | 674 | 709 | 16.0% | 54% |
| epfl_adder | EPFL eğitim | 1020 | 1019 | 1019 | 1019 | 1019 | 0.0% | 0% |
| epfl_bar | EPFL eğitim | 3336 | 3141 | 3141 | 3141 | 3141 | 0.0% | 0% |

Permütasyon farkı: medyan %4.8, en büyük %46.3 (blogic_qspi_master). 11/23 devrede fark ≥ %5.


## E2/E4 — Devreler arası politika ve durum ablasyonu

**E2/E4 (DQN): tek politika, EPFL eğitim (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | 6.61 [5.91, 7.39] | 8.65 | 8.0/8 |
| full + düzenlileştirme | 4.93 [4.06, 5.72] | 7.15 | 8.0/8 |
| time (sabit dizi) | 3.36 [2.75, 3.84] | 4.20 | 1.0/8 |
| random (gürültü) | 0.94 [0.30, 1.76] | 0.13 | 1.0/8 |
| drills (DRiLLS) | -3.27 [-5.63, -1.43] | -6.09 | 6.8/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark +1.50 puan, p = 0.00596
  - full vs time: ortalama fark +4.45 puan, p = 0.00117
  - full vs random: ortalama fark +8.52 puan, p = 1.94e-05
  - full vs drills: ortalama fark +14.74 puan, p = 8.67e-07
  - full_reg vs time: ortalama fark +2.95 puan, p = 0.004

**E2/E4 (DQN): tek politika, EPFL ayrılmış (4 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -0.35 [-0.61, -0.09] | -0.46 | 4.0/4 |
| full + düzenlileştirme | -0.01 [-0.24, 0.07] | 0.13 | 4.0/4 |
| time (sabit dizi) | -0.20 [-0.32, -0.06] | 0.04 | 1.0/4 |
| random (gürültü) | -0.47 [-0.85, -0.26] | -0.48 | 1.0/4 |
| drills (DRiLLS) | -1.40 [-2.42, -0.78] | -1.91 | 3.2/4 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -0.60 puan, p = 0.0757
  - full vs time: ortalama fark -0.51 puan, p = 0.359
  - full vs random: ortalama fark +0.02 puan, p = 0.465
  - full vs drills: ortalama fark +1.44 puan, p = 0.0377
  - full_reg vs time: ortalama fark +0.09 puan, p = 0.465

**E2/E4 (DQN): tek politika, BLogic MCU (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -1.33 [-2.09, -0.81] | -2.01 | 8.0/8 |
| full + düzenlileştirme | -1.10 [-1.77, -0.27] | -0.50 | 8.0/8 |
| time (sabit dizi) | 1.58 [0.88, 2.30] | 2.92 | 1.0/8 |
| random (gürültü) | -1.09 [-1.82, -0.48] | -0.77 | 1.0/8 |
| drills (DRiLLS) | -7.21 [-8.91, -5.71] | -7.54 | 5.4/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -1.51 puan, p = 0.476
  - full vs time: ortalama fark -4.93 puan, p = 0.000108
  - full vs random: ortalama fark -1.24 puan, p = 0.554
  - full vs drills: ortalama fark +5.53 puan, p = 2.44e-06
  - full_reg vs time: ortalama fark -3.43 puan, p = 1.65e-06

**E2/E4 (Double DQN): tek politika, EPFL eğitim (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | 6.63 [5.59, 7.41] | 8.55 | 8.0/8 |
| full + düzenlileştirme | 4.21 [3.74, 4.63] | 7.27 | 8.0/8 |
| time (sabit dizi) | 3.03 [1.97, 3.87] | 4.07 | 1.0/8 |
| random (gürültü) | 1.54 [0.95, 2.87] | 2.41 | 1.0/8 |
| drills (DRiLLS) | -1.65 [-3.85, 0.17] | -3.82 | 6.8/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark +1.28 puan, p = 0.0476
  - full vs time: ortalama fark +4.48 puan, p = 0.00072
  - full vs random: ortalama fark +6.14 puan, p = 0.000147
  - full vs drills: ortalama fark +12.37 puan, p = 1.36e-06
  - full_reg vs time: ortalama fark +3.21 puan, p = 0.0453

**E2/E4 (Double DQN): tek politika, EPFL ayrılmış (4 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -0.02 [-0.33, 0.10] | -0.01 | 4.0/4 |
| full + düzenlileştirme | -0.14 [-0.47, 0.08] | 0.34 | 4.0/4 |
| time (sabit dizi) | -0.13 [-0.24, -0.05] | 0.39 | 1.0/4 |
| random (gürültü) | -0.03 [-0.07, -0.00] | 0.61 | 1.0/4 |
| drills (DRiLLS) | -1.66 [-2.65, -1.33] | -2.39 | 3.2/4 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -0.34 puan, p = 0.588
  - full vs time: ortalama fark -0.40 puan, p = 0.896
  - full vs random: ortalama fark -0.61 puan, p = 0.466
  - full vs drills: ortalama fark +2.39 puan, p = 0.00261
  - full_reg vs time: ortalama fark -0.05 puan, p = 0.751

**E2/E4 (Double DQN): tek politika, BLogic MCU (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -1.62 [-2.39, -0.97] | -1.76 | 7.6/8 |
| full + düzenlileştirme | -1.13 [-1.63, -0.49] | -0.59 | 7.8/8 |
| time (sabit dizi) | 1.79 [1.25, 2.26] | 3.02 | 1.0/8 |
| random (gürültü) | 1.05 [0.40, 1.68] | 2.11 | 1.0/8 |
| drills (DRiLLS) | -9.17 [-10.02, -8.05] | -8.78 | 5.0/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -1.17 puan, p = 0.717
  - full vs time: ortalama fark -4.78 puan, p = 1.77e-07
  - full vs random: ortalama fark -3.87 puan, p = 3.95e-08
  - full vs drills: ortalama fark +7.02 puan, p = 7.31e-08
  - full_reg vs time: ortalama fark -3.61 puan, p = 7.84e-09

**E2/E4 (Dueling DDQN): tek politika, EPFL eğitim (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | 6.77 [6.04, 7.43] | 8.77 | 8.0/8 |
| full + düzenlileştirme | 6.39 [5.52, 7.24] | 8.85 | 8.0/8 |
| time (sabit dizi) | 3.05 [1.90, 3.81] | 3.91 | 1.0/8 |
| random (gürültü) | 2.81 [1.64, 3.88] | 4.63 | 1.0/8 |
| drills (DRiLLS) | -2.05 [-3.99, -0.23] | -3.96 | 7.6/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -0.08 puan, p = 0.704
  - full vs time: ortalama fark +4.86 puan, p = 0.00135
  - full vs random: ortalama fark +4.14 puan, p = 6.24e-06
  - full vs drills: ortalama fark +12.73 puan, p = 8.67e-07
  - full_reg vs time: ortalama fark +4.94 puan, p = 0.000453

**E2/E4 (Dueling DDQN): tek politika, EPFL ayrılmış (4 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -0.14 [-0.45, 0.03] | -0.02 | 4.0/4 |
| full + düzenlileştirme | -0.03 [-0.20, 0.09] | 0.32 | 4.0/4 |
| time (sabit dizi) | -0.13 [-0.27, -0.04] | 0.24 | 1.0/4 |
| random (gürültü) | -0.16 [-0.42, -0.00] | 0.04 | 1.0/4 |
| drills (DRiLLS) | -2.38 [-3.24, -1.52] | -3.36 | 3.8/4 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -0.34 puan, p = 0.562
  - full vs time: ortalama fark -0.27 puan, p = 0.722
  - full vs random: ortalama fark -0.06 puan, p = 0.97
  - full vs drills: ortalama fark +3.33 puan, p = 0.000622
  - full_reg vs time: ortalama fark +0.07 puan, p = 0.443

**E2/E4 (Dueling DDQN): tek politika, BLogic MCU (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -1.03 [-1.84, -0.13] | -1.35 | 8.0/8 |
| full + düzenlileştirme | 1.05 [0.24, 1.76] | 2.23 | 8.0/8 |
| time (sabit dizi) | 1.75 [1.18, 2.33] | 3.25 | 1.0/8 |
| random (gürültü) | 1.93 [1.30, 2.82] | 3.00 | 1.0/8 |
| drills (DRiLLS) | -8.48 [-9.35, -7.63] | -8.24 | 5.6/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -3.59 puan, p = 0.000357
  - full vs time: ortalama fark -4.60 puan, p = 3.49e-06
  - full vs random: ortalama fark -4.35 puan, p = 2.27e-05
  - full vs drills: ortalama fark +6.89 puan, p = 1.65e-07
  - full_reg vs time: ortalama fark -1.01 puan, p = 0.154

**E2/E4 (DDQL): tek politika, EPFL eğitim (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | 6.91 [6.33, 7.47] | 8.74 | 8.0/8 |
| full + düzenlileştirme | 5.61 [4.72, 6.52] | 7.96 | 8.0/8 |
| time (sabit dizi) | 2.26 [1.54, 2.84] | 3.42 | 1.0/8 |
| random (gürültü) | 1.11 [0.54, 2.16] | 2.29 | 1.0/8 |
| drills (DRiLLS) | -1.15 [-2.92, 0.37] | -3.54 | 7.6/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark +0.77 puan, p = 0.406
  - full vs time: ortalama fark +5.32 puan, p = 0.00279
  - full vs random: ortalama fark +6.45 puan, p = 7.27e-06
  - full vs drills: ortalama fark +12.27 puan, p = 2.19e-06
  - full_reg vs time: ortalama fark +4.55 puan, p = 0.00303

**E2/E4 (DDQL): tek politika, EPFL ayrılmış (4 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -0.24 [-0.50, -0.04] | -0.14 | 4.0/4 |
| full + düzenlileştirme | 0.04 [-0.21, 0.18] | 0.13 | 4.0/4 |
| time (sabit dizi) | 0.00 [-0.04, 0.05] | 0.82 | 1.0/4 |
| random (gürültü) | -0.04 [-0.34, -0.00] | -0.12 | 1.0/4 |
| drills (DRiLLS) | -1.70 [-3.04, -1.19] | -2.49 | 3.0/4 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -0.27 puan, p = 0.161
  - full vs time: ortalama fark -0.96 puan, p = 0.00136
  - full vs random: ortalama fark -0.01 puan, p = 0.537
  - full vs drills: ortalama fark +2.35 puan, p = 0.00269
  - full_reg vs time: ortalama fark -0.69 puan, p = 0.421

**E2/E4 (DDQL): tek politika, BLogic MCU (8 devre x 5 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -1.88 [-2.52, -1.14] | -2.10 | 7.8/8 |
| full + düzenlileştirme | -0.82 [-1.33, -0.25] | -0.59 | 7.8/8 |
| time (sabit dizi) | 2.41 [1.64, 3.11] | 3.63 | 1.0/8 |
| random (gürültü) | 0.69 [0.14, 1.06] | 1.68 | 1.0/8 |
| drills (DRiLLS) | -9.95 [-10.52, -9.22] | -10.07 | 4.8/8 |

Wilcoxon (eşleştirilmiş):
  - full vs full_reg: ortalama fark -1.50 puan, p = 0.206
  - full vs time: ortalama fark -5.73 puan, p = 4.03e-07
  - full vs random: ortalama fark -3.78 puan, p = 0.00361
  - full vs drills: ortalama fark +7.97 puan, p = 2.23e-06
  - full_reg vs time: ortalama fark -4.22 puan, p = 8.2e-08

**E2/E4 özet: EPFL eğitim, IQM iyileşme % (ajan x durum temsili)**

| Ajan | full (bu çalışma) | full + düzenlileştirme | time (sabit dizi) | random (gürültü) | drills (DRiLLS) |
|---|---|---|---|---|---|
| DQN | 6.61 | 4.93 | 3.36 | 0.94 | -3.27 |
| Double DQN | 6.63 | 4.21 | 3.03 | 1.54 | -1.65 |
| Dueling DDQN | 6.77 | 6.39 | 3.05 | 2.81 | -2.05 |
| DDQL | 6.91 | 5.61 | 2.26 | 1.11 | -1.15 |

**E2/E4 özet: EPFL ayrılmış, IQM iyileşme % (ajan x durum temsili)**

| Ajan | full (bu çalışma) | full + düzenlileştirme | time (sabit dizi) | random (gürültü) | drills (DRiLLS) |
|---|---|---|---|---|---|
| DQN | -0.35 | -0.01 | -0.20 | -0.47 | -1.40 |
| Double DQN | -0.02 | -0.14 | -0.13 | -0.03 | -1.66 |
| Dueling DDQN | -0.14 | -0.03 | -0.13 | -0.16 | -2.38 |
| DDQL | -0.24 | 0.04 | 0.00 | -0.04 | -1.70 |

**E2/E4 özet: BLogic MCU, IQM iyileşme % (ajan x durum temsili)**

| Ajan | full (bu çalışma) | full + düzenlileştirme | time (sabit dizi) | random (gürültü) | drills (DRiLLS) |
|---|---|---|---|---|---|
| DQN | -1.33 | -1.10 | 1.58 | -1.09 | -7.21 |
| Double DQN | -1.62 | -1.13 | 1.79 | 1.05 | -9.17 |
| Dueling DDQN | -1.03 | 1.05 | 1.75 | 1.93 | -8.48 |
| DDQL | -1.88 | -0.82 | 2.41 | 0.69 | -9.95 |



## E3 — Devre başına arama

**E3: Devre başına arama, eşit bütçe (500 reçete değerlendirmesi), resyn2'ye göre iyileşme (8 BLogic devresi x 5 tohum)**

| Yöntem | IQM iyileşme % [%95 GA] | Ortalama % |
|---|---|---|
| DQN | 6.16 [6.07, 6.23] | 8.16 |
| Double DQN | 6.12 [6.02, 6.20] | 8.27 |
| Dueling DDQN | 6.17 [6.08, 6.27] | 8.22 |
| DDQL | 6.21 [6.14, 6.27] | 8.26 |
| PPO | 6.04 [5.94, 6.13] | 8.29 |
| Rastgele arama | 5.63 [5.52, 5.74] | 7.61 |
| MCTS (UCT) | 5.92 [5.77, 6.06] | 8.12 |
| Açgözlü | 5.26 [5.26, 5.26] | 6.59 |
| resyn2 | 0.00 [0.00, 0.00] | 0.00 |

**E3: Eğitim sonundaki açgözlü politikanın tek seferlik sonucu**

| Yöntem | IQM iyileşme % [%95 GA] | Ortalama % |
|---|---|---|
| DQN | 4.41 [3.96, 4.87] | 5.53 |
| Double DQN | 3.85 [3.47, 4.18] | 5.51 |
| Dueling DDQN | 3.98 [3.63, 4.32] | 5.37 |
| DDQL | 4.34 [3.98, 4.68] | 5.82 |
| PPO | 4.65 [4.30, 4.92] | 6.04 |
| Açgözlü | 5.26 [5.26, 5.26] | 6.59 |
| resyn2 | 0.00 [0.00, 0.00] | 0.00 |

**E3: Devre başına bulunan en iyi AND sayısı (tohum ortalaması)**

| Devre | Başlangıç | resyn2 | DQN | Double DQN | Dueling DDQN | DDQL | PPO | Rastgele arama | MCTS (UCT) | Açgözlü |
|---|---|---|---|---|---|---|---|---|---|---|
| blogic_gpio | 584 | 517 | 482 | 482 | 482 | 482 | 482 | 483 | 483 | 483 |
| cv32e40p_compressed_decoder | 916 | 481 | 411 | 412 | 412 | 412 | 412 | 418 | 415 | 439 |
| cv32e40p_alu_div | 2220 | 2012 | 1967 | 1967 | 1967 | 1964 | 1968 | 1974 | 1968 | 1980 |
| blogic_i2c_master | 2232 | 1877 | 1770 | 1769 | 1767 | 1767 | 1771 | 1775 | 1770 | 1796 |
| blogic_uart | 2524 | 1911 | 1801 | 1801 | 1800 | 1800 | 1802 | 1825 | 1820 | 1843 |
| cv32e40p_decoder | 2579 | 1435 | 1136 | 1125 | 1132 | 1129 | 1128 | 1145 | 1122 | 1163 |
| blogic_timer | 3100 | 2751 | 2666 | 2655 | 2655 | 2664 | 2634 | 2666 | 2656 | 2684 |
| cv32e40p_alu | 10411 | 9170 | 8581 | 8603 | 8594 | 8581 | 8614 | 8633 | 8568 | 8566 |

Wilcoxon (eşleştirilmiş, tohum x devre) - yöntem vs. rastgele arama, en iyi bulunan:
  - DQN: ortalama fark +0.55 puan, p = 1.65e-05
  - Double DQN: ortalama fark +0.66 puan, p = 1.05e-07
  - Dueling DDQN: ortalama fark +0.62 puan, p = 6.55e-07
  - DDQL: ortalama fark +0.66 puan, p = 7.03e-07
  - PPO: ortalama fark +0.69 puan, p = 8.64e-07
  - MCTS (UCT): ortalama fark +0.51 puan, p = 1.04e-05
Wilcoxon - yöntem vs. MCTS (UCT), en iyi bulunan:
  - DQN: ortalama fark +0.04 puan, p = 0.609
  - Double DQN: ortalama fark +0.15 puan, p = 0.0645
  - Dueling DDQN: ortalama fark +0.10 puan, p = 0.194
  - DDQL: ortalama fark +0.14 puan, p = 0.154
  - PPO: ortalama fark +0.17 puan, p = 0.108
  - Rastgele arama: ortalama fark -0.51 puan, p = 1.04e-05


## E5 — Açık döngü farkı

**E5: Açık döngü farkı - duruma bakan bir politikanın sabit bir diziye karşı kazanabileceğinin üst sınır tahmini (8 devre x 5 tohum)**

| Devre | Başlangıç | resyn2 | Devreye özel en iyi % | Ortak dizi % | Ortak dizi (LOO) % | Açık döngü farkı |
|---|---|---|---|---|---|---|
| blogic_gpio | 584 | 517 | 6.69 | 6.62 | 4.51 | 0.08 |
| cv32e40p_compressed_decoder | 916 | 481 | 15.97 | 7.98 | 8.04 | 7.98 |
| cv32e40p_alu_div | 2220 | 2012 | 2.41 | 0.47 | -0.53 | 1.94 |
| blogic_i2c_master | 2232 | 1877 | 5.95 | 5.19 | 2.27 | 0.76 |
| blogic_uart | 2524 | 1911 | 5.79 | 4.02 | 2.13 | 1.77 |
| cv32e40p_decoder | 2579 | 1435 | 23.69 | 16.66 | 13.19 | 7.04 |
| blogic_timer | 3100 | 2751 | 3.61 | 0.90 | -1.01 | 2.71 |
| cv32e40p_alu | 10411 | 9170 | 6.90 | 4.96 | 4.38 | 1.94 |
| Ortalama |  |  | 8.88 | 5.85 | 4.12 | 3.03 |

Açık döngü farkı (IQM, devre x tohum): 2.10 [1.80, 2.42] puan; ortalama 3.03.
Ortak dizinin görmediği devreye aktarım kaybı (ortak - LOO): ortalama 1.72 puan.
En iyi ortak dizi: rf rfz rwz rsz rwz rfz rsz b rwz rf


## E6 — Arama yöntemleri için bütçe eğrisi

**E6: Bütçe eğrisi - RL ajanları 500 değerlendirmeyle, rastgele arama ve MCTS daha büyük bütçelerle (8 BLogic devresi x 5 tohum)**

| Yöntem | Bütçe | IQM iyileşme % [%95 GA] | Ortalama % |
|---|---|---|---|
| DQN | 500 | 6.16 [6.07, 6.23] | 8.16 |
| Double DQN | 500 | 6.12 [6.02, 6.20] | 8.27 |
| Dueling DDQN | 500 | 6.17 [6.08, 6.26] | 8.22 |
| DDQL | 500 | 6.21 [6.14, 6.27] | 8.26 |
| PPO | 500 | 6.04 [5.95, 6.14] | 8.29 |
| Rastgele arama | 500 | 5.63 [5.52, 5.74] | 7.61 |
| Rastgele arama | 1000 | 5.73 [5.61, 5.84] | 7.77 |
| Rastgele arama | 2000 | 5.79 [5.68, 5.89] | 7.92 |
| MCTS (UCT) | 500 | 5.92 [5.76, 6.06] | 8.12 |
| MCTS (UCT) | 1000 | 6.08 [5.96, 6.20] | 8.39 |
| MCTS (UCT) | 2000 | 6.29 [6.20, 6.38] | 8.76 |

Wilcoxon (eşleştirilmiş) - en iyi RL ajanı (DDQL, 500 değerlendirme) vs. arama yöntemleri:
  - DDQL @500 vs Rastgele arama @500: ortalama fark +0.66 puan, p = 7.03e-07
  - DDQL @500 vs Rastgele arama @1000: ortalama fark +0.49 puan, p = 7.81e-06
  - DDQL @500 vs Rastgele arama @2000: ortalama fark +0.34 puan, p = 0.000621
  - DDQL @500 vs MCTS (UCT) @500: ortalama fark +0.14 puan, p = 0.154
  - DDQL @500 vs MCTS (UCT) @1000: ortalama fark -0.13 puan, p = 0.448
  - DDQL @500 vs MCTS (UCT) @2000: ortalama fark -0.49 puan, p = 0.000777

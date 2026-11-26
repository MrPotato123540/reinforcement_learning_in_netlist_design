# LSRL deney özeti

Skor: resyn2'ye göre AND düğümü iyileşmesi (%) = 100·(A_resyn2 − A)/A_resyn2, yüksek daha iyi. IQM ve %95 güven aralıkları (GA): Agarwal ve ark. (2021), tabakalı bootstrap.


## E1 — Permütasyon testi

**E1: resyn2'nin 10 komutunun 50 rastgele permütasyonu (AND düğüm sayısı)**

| Devre | Küme | Başlangıç | resyn2 | Min | Medyan | Maks | Fark | resyn2'den iyi |
|---|---|---|---|---|---|---|---|---|
| blogic_gpio | BLogic MCU | 584 | 517 | 515 | 517 | 534 | 3.7% | 40% |
| cv32e40p_compressed_decoder | BLogic MCU | 916 | 481 | 459 | 481 | 509 | 10.9% | 48% |
| cv32e40p_alu_div | BLogic MCU | 2220 | 2012 | 1997 | 2035 | 2084 | 4.4% | 32% |
| blogic_i2c_master | BLogic MCU | 2232 | 1877 | 1838 | 1887 | 1946 | 5.9% | 34% |
| blogic_uart | BLogic MCU | 2524 | 1911 | 1900 | 1948 | 1999 | 5.2% | 6% |
| cv32e40p_decoder | BLogic MCU | 2579 | 1435 | 1355 | 1434 | 1520 | 12.2% | 50% |
| blogic_timer | BLogic MCU | 3100 | 2751 | 2745 | 2794 | 2865 | 4.4% | 12% |
| cv32e40p_alu | BLogic MCU | 10411 | 9170 | 8842 | 9172 | 9394 | 6.2% | 48% |
| cv32e40p_mult | BLogic MCU | 19964 | 19678 | 19577 | 19656 | 19722 | 0.7% | 74% |
| blogic_ai_accelerator | BLogic MCU | 30611 | 24064 | 23912 | 24354 | 24942 | 4.3% | 12% |
| epfl_i2c | EPFL ayrılmış | 1342 | 1162 | 1147 | 1175 | 1198 | 4.4% | 10% |
| epfl_max | EPFL ayrılmış | 2865 | 2834 | 2824 | 2835 | 2864 | 1.4% | 6% |
| epfl_sin | EPFL ayrılmış | 5416 | 5039 | 5038 | 5056 | 5100 | 1.2% | 2% |
| epfl_arbiter | EPFL ayrılmış | 11839 | 11839 | 11839 | 11839 | 11839 | 0.0% | 0% |
| epfl_ctrl | EPFL eğitim | 174 | 108 | 106 | 110 | 119 | 12.3% | 8% |
| epfl_router | EPFL eğitim | 257 | 177 | 160 | 183 | 214 | 33.8% | 30% |
| epfl_int2float | EPFL eğitim | 260 | 214 | 208 | 214 | 218 | 4.8% | 46% |
| epfl_dec | EPFL eğitim | 304 | 304 | 304 | 304 | 304 | 0.0% | 0% |
| epfl_cavlc | EPFL eğitim | 693 | 662 | 656 | 660 | 670 | 2.1% | 64% |
| epfl_priority | EPFL eğitim | 978 | 676 | 618 | 675 | 708 | 14.6% | 54% |
| epfl_adder | EPFL eğitim | 1020 | 1019 | 1019 | 1019 | 1019 | 0.0% | 0% |
| epfl_bar | EPFL eğitim | 3336 | 3141 | 3141 | 3141 | 3141 | 0.0% | 0% |

Permütasyon farkı: medyan %4.4, en büyük %33.8 (epfl_router). 8/22 devrede fark ≥ %5.


## E2/E4 — Devreler arası politika ve durum ablasyonu

**E2/E4 (Double DQN): tek politika, EPFL eğitim (8 devre x 3 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | 4.25 [3.00, 5.78] | 6.34 | 8.0/8 |
| time (sabit dizi) | 2.76 [2.21, 3.36] | 4.06 | 1.0/8 |
| random (gürültü) | 1.29 [0.10, 2.39] | 0.59 | 1.0/8 |
| drills (DRiLLS) | -3.96 [-6.62, -3.03] | -9.41 | 5.0/8 |

Wilcoxon (eşleştirilmiş):
  - full vs time: ortalama fark +2.28 puan, p = 0.381
  - full vs random: ortalama fark +5.75 puan, p = 0.00928
  - full vs drills: ortalama fark +15.76 puan, p = 9.74e-05

**E2/E4 (Double DQN): tek politika, EPFL ayrılmış (4 devre x 3 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -0.02 [-0.23, 0.15] | 0.11 | 4.0/4 |
| time (sabit dizi) | -0.01 [-0.09, 0.06] | 0.68 | 1.0/4 |
| random (gürültü) | -0.29 [-0.51, 0.05] | -0.39 | 1.0/4 |
| drills (DRiLLS) | -1.09 [-2.11, -0.55] | -2.22 | 2.3/4 |

Wilcoxon (eşleştirilmiş):
  - full vs time: ortalama fark -0.57 puan, p = 0.375
  - full vs random: ortalama fark +0.50 puan, p = 0.312
  - full vs drills: ortalama fark +2.33 puan, p = 0.0156

**E2/E4 (Double DQN): tek politika, BLogic MCU (10 devre x 3 tohum), resyn2'ye göre iyileşme**

| Durum temsili | IQM iyileşme % [%95 GA] | Ortalama % | Farklı reçete |
|---|---|---|---|
| full (bu çalışma) | -0.27 [-0.84, 0.22] | -0.29 | 9.7/10 |
| time (sabit dizi) | 1.95 [1.65, 2.42] | 3.59 | 1.0/10 |
| random (gürültü) | -0.27 [-1.49, 0.40] | -0.47 | 1.0/10 |
| drills (DRiLLS) | -8.00 [-9.43, -6.54] | -7.85 | 6.7/10 |

Wilcoxon (eşleştirilmiş):
  - full vs time: ortalama fark -3.88 puan, p = 3.4e-05
  - full vs random: ortalama fark +0.18 puan, p = 0.984
  - full vs drills: ortalama fark +7.56 puan, p = 1.86e-09



## E3 — Devre başına arama

**E3: Devre başına arama, eşit bütçe (200 reçete değerlendirmesi), resyn2'ye göre iyileşme (7 BLogic devresi x 3 tohum)**

| Yöntem | IQM iyileşme % [%95 GA] | Ortalama % |
|---|---|---|
| DQN | 6.36 [6.21, 6.51] | 8.18 |
| Double DQN | 6.31 [6.11, 6.44] | 8.16 |
| Dueling DDQN | 6.43 [6.33, 6.66] | 8.35 |
| DDQL | 6.30 [6.19, 6.58] | 8.36 |
| PPO | 6.10 [5.95, 6.31] | 8.13 |
| Rastgele arama | 5.91 [5.65, 6.10] | 7.45 |
| MCTS (UCT) | 5.70 [5.52, 5.91] | 7.76 |
| Açgözlü | 4.96 [4.96, 4.96] | 6.59 |
| resyn2 | 0.00 [0.00, 0.00] | 0.00 |

**E3: Eğitim sonundaki açgözlü politikanın tek seferlik sonucu**

| Yöntem | IQM iyileşme % [%95 GA] | Ortalama % |
|---|---|---|
| DQN | 3.68 [2.82, 4.42] | 5.44 |
| Double DQN | 4.47 [4.16, 4.87] | 6.24 |
| Dueling DDQN | 3.45 [2.76, 4.20] | 5.31 |
| DDQL | 4.54 [3.96, 5.13] | 5.95 |
| PPO | 3.43 [2.93, 3.91] | 4.70 |
| Açgözlü | 4.96 [4.96, 4.96] | 6.59 |
| resyn2 | 0.00 [0.00, 0.00] | 0.00 |

**E3: Devre başına bulunan en iyi AND sayısı (tohum ortalaması)**

| Devre | Başlangıç | resyn2 | DQN | Double DQN | Dueling DDQN | DDQL | PPO | Rastgele arama | MCTS (UCT) | Açgözlü |
|---|---|---|---|---|---|---|---|---|---|---|
| blogic_gpio | 584 | 517 | 482 | 482 | 482 | 482 | 482 | 482 | 483 | 483 |
| cv32e40p_compressed_decoder | 916 | 481 | 418 | 417 | 412 | 414 | 415 | 421 | 420 | 439 |
| cv32e40p_alu_div | 2220 | 2012 | 1967 | 1964 | 1968 | 1968 | 1973 | 1977 | 1970 | 1980 |
| blogic_i2c_master | 2232 | 1877 | 1770 | 1774 | 1768 | 1772 | 1775 | 1775 | 1775 | 1796 |
| blogic_uart | 2524 | 1911 | 1805 | 1808 | 1806 | 1803 | 1822 | 1830 | 1833 | 1843 |
| cv32e40p_decoder | 2579 | 1435 | 1133 | 1135 | 1138 | 1126 | 1132 | 1168 | 1133 | 1163 |
| blogic_timer | 3100 | 2751 | 2672 | 2670 | 2664 | 2673 | 2658 | 2672 | 2683 | 2684 |

Wilcoxon (eşleştirilmiş, tohum x devre) - yöntem vs. rastgele arama, en iyi bulunan:
  - DQN: ortalama fark +0.73 puan, p = 0.00782
  - Double DQN: ortalama fark +0.71 puan, p = 0.000793
  - Dueling DDQN: ortalama fark +0.91 puan, p = 0.000695
  - DDQL: ortalama fark +0.91 puan, p = 0.0013
  - PPO: ortalama fark +0.68 puan, p = 0.00572
  - MCTS (UCT): ortalama fark +0.32 puan, p = 0.375
Wilcoxon - yöntem vs. MCTS (UCT), en iyi bulunan:
  - DQN: ortalama fark +0.42 puan, p = 0.00487
  - Double DQN: ortalama fark +0.39 puan, p = 0.0208
  - Dueling DDQN: ortalama fark +0.59 puan, p = 0.00176
  - DDQL: ortalama fark +0.59 puan, p = 0.000793
  - PPO: ortalama fark +0.36 puan, p = 0.114
  - Rastgele arama: ortalama fark -0.32 puan, p = 0.375


## E5 — Açık döngü farkı

**E5: Açık döngü farkı - duruma bakan bir politikanın sabit bir diziye karşı kazanabileceğinin üst sınır tahmini (7 devre x 3 tohum)**

| Devre | Başlangıç | resyn2 | Devreye özel en iyi % | Ortak dizi % | Ortak dizi (LOO) % | Açık döngü farkı |
|---|---|---|---|---|---|---|
| blogic_gpio | 584 | 517 | 6.64 | 6.51 | 3.48 | 0.13 |
| cv32e40p_compressed_decoder | 916 | 481 | 14.14 | 8.87 | 6.86 | 5.27 |
| cv32e40p_alu_div | 2220 | 2012 | 2.29 | 0.96 | 1.24 | 1.33 |
| blogic_i2c_master | 2232 | 1877 | 5.63 | 4.99 | 0.69 | 0.64 |
| blogic_uart | 2524 | 1911 | 5.22 | 2.98 | 3.45 | 2.23 |
| cv32e40p_decoder | 2579 | 1435 | 22.90 | 15.45 | 11.08 | 7.46 |
| blogic_timer | 3100 | 2751 | 3.64 | 1.04 | -0.40 | 2.59 |
| Ortalama |  |  | 8.64 | 5.83 | 3.77 | 2.81 |

Açık döngü farkı (IQM, devre x tohum): 2.19 [1.78, 2.61] puan; ortalama 2.81.
Ortak dizinin görmediği devreye aktarım kaybı (ortak - LOO): ortalama 2.06 puan.
En iyi ortak dizi: rfz rwz rs rwz rfz rsz rwz rwz rs b

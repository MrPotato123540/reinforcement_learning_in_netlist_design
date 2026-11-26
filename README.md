# lsrl — Mantık Sentezi Komut Sıralaması için DQN Ailesi Pekiştirmeli Öğrenme

**Soru:** ABC mantık sentezi komutlarının (balance, rewrite, refactor, resub …) *sırası* bir devrenin
AND kapısı sayısını ne kadar değiştirir, ve DQN ailesi ajanlar bu sırayı devreye göre öğrenebilir mi?
Değerlendirme, ekibimizin RISC-V tabanlı **BLogic MCU** SoC'sinden çıkarılan gerçek modüller ve EPFL
kıyaslama devreleri üzerinde yapılır.

**Karşı tez:** *Rethinking Reinforcement Learning based Logic Synthesis* (2022) çalışması, RL
politikalarının durumdan bağımsız (state-agnostic) olduğunu ve komut sırasının önemsiz olduğunu
(permutation invariance) öne sürer. Biz bu sonuçların onların deney düzeneğinin (devre başına eğitim,
REINFORCE, zayıf DRiLLS durumu) yan ürünü olduğunu sınıyoruz:

| Deney | Hipotez | Betik |
|---|---|---|
| **E1** Permütasyon | resyn2 komutlarının yalnızca sırası değişince AND sayısı anlamlı ölçüde değişir. | `experiments/e1_permutation.py` |
| **E2** Durum ablasyonu | Devreler arası eğitimde zengin durum (`full`) yalnızca zamana bağlı açık döngü politikayı (`time`) ve rastgele durumu (`random`) geçer. | `experiments/e2e4_crosscircuit.py` |
| **E3** Devre başına | DQN, Double DQN, Dueling DDQN, DDQL ve PPO, eşit değerlendirme bütçesinde rastgele aramaya ve MCTS'ye (UCT) karşı karşılaştırılır: öğrenme mi, arama mı? | `experiments/e3_percircuit.py` |
| **E4** Aktarım | EPFL'de eğitilen politika, hiç görmediği BLogic MCU modüllerinde tek atışta resyn2'yi geçer mi? | `experiments/e2e4_crosscircuit.py` |
| **E5** Açık döngü farkı | Duruma bakan herhangi bir politikanın, tek bir ortak sabit diziye karşı kazanabileceği en fazla ne kadar? (devreye özel en iyi dizi − en iyi ortak dizi) | `experiments/e5_openloop.py` |

Önemli gözlem: başlangıç durumu sabit ve geçişleri deterministik bir MDP'de, her devre için en iyi bir
*açık döngü* (durumdan bağımsız) komut dizisi zaten vardır. E5 bu gözlemi ölçülebilir bir sayıya çevirir:
devre kümesi üzerinde durumun değeri, devreye özel en iyi diziler ile tek ortak en iyi dizi arasındaki farkla sınırlıdır. Yani devre başına eğitimde "durum işe
yaramıyor" bulgusu beklenen bir sonuçtur; durumun değeri ancak **devreler arası** eğitimde ölçülebilir.
E2 bu yüzden devreler arası tasarlanmıştır.

## Dizin yapısı

```
configs/        blogic_modules.yaml, epfl_split.yaml, experiments.yaml (quick/full profilleri)
scripts/        build_abc_py.sh (abc_py derleme), prepare_data.py (RTL/EPFL -> AIG)
lsrl/           abc_backend.py, features.py (durum modları), env.py (Gymnasium ortamı), search.py (UCT/MCTS),
                agents/ (DQN, Double, Dueling, DDQL), baselines.py, train.py, utils.py
experiments/    e1_permutation.py, e2e4_crosscircuit.py, e3_percircuit.py, e5_openloop.py, run_all.sh
analysis/       analyze.py -> results/report/ (Markdown + LaTeX tablolar, PNG şekiller)
tests/          pytest birim testleri
```

## Kurulum (WSL / Ubuntu)

```bash
conda create -n lsrl python=3.11 -y          # -n: ortam adı; -y: onay sormadan kur
conda activate lsrl                          # ortamı etkinleştir
pip install -r requirements.txt              # -r: paket listesini dosyadan oku
bash scripts/build_abc_py.sh                 # ABC'yi statik kütüphane olarak, abc_py'yi Python modülü olarak derler
export LSRL_ABC_PY=$HOME/tools/abc_py/build  # derlenen abc_py .so dosyasının bulunduğu klasör
sudo apt install -y yosys                    # RTL -> AIG için (alternatif: pip install yowasp-yosys)
# sv2v: https://github.com/zachjs/sv2v/releases adresinden ikili dosyayı PATH'e koyun
# abc ikilisi: ~/tools/abc içinde `make -j$(nproc) abc` ile derlenir veya yosys-abc kullanılır
```

## Veriyi hazırlama

```bash
git clone https://github.com/BLogic-Microelectronic/BLogic-MCU.git ~/BLogic-MCU   # kendi checkout'unuz
python scripts/prepare_data.py --blogic ~/BLogic-MCU
#   --blogic: BLogic MCU kaynak kökü; verilmezse yalnızca EPFL hazırlanır
#   --epfl:   lsils/benchmarks checkout yolu; verilmezse data/raw/epfl altına klonlanır
#   --only:   yalnızca adı verilen BLogic modüllerini üret (ör. --only blogic_gpio blogic_uart)
```

Akış: SystemVerilog → `sv2v` → Yosys (`synth -flatten -noabc`, bellekler SRAM makrosu gibi kesilir,
`aigmap`) → sıralı AIG → ABC `strash; comb` (flip-flop'lar birincil giriş/çıkış olarak kesilir) →
kombinasyonel AIG. Sonuç `data/aig/manifest.json` dosyasına kaynak, lisans ve SHA-256 ile yazılır.

## Deneyler

```bash
python -m pytest -q                                  # -q: sessiz çıktı; birim testleri
bash experiments/run_all.sh quick                    # hızlı profil (ön sonuçlar)
bash experiments/run_all.sh full                     # makale profili (5 tohum, daha uzun eğitim)
python analysis/analyze.py --results results --out results/report
```

Tüm yöntemler **aynı reçete değerlendirme bütçesi** ile karşılaştırılır. İstatistikler: resyn2'ye
göre AND iyileşmesi (%), IQM (çeyrekler arası ortalama) ve tabakalı bootstrap %95 güven aralıkları
(rliable), eşleştirilmiş Wilcoxon işaretli sıralar testi.

## Lisans

Kod: MIT (`LICENSE`). BLogic MCU RTL'si GPL-3.0-only olduğundan ondan türeyen AIG dosyaları bu depoya
konmaz; betikle yerel olarak üretilir. Ayrıntılar: `THIRD_PARTY_NOTICES.md`.

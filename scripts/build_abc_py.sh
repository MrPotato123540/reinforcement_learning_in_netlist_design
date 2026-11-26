#!/usr/bin/env bash
# abc_py derleme betigi (WSL / Ubuntu 24.04 icin)
# abc_py: ABC'yi Python icinden, ayri surec acmadan cagirmayi saglayan baglanti (github.com/krzhu/abc_py)
# Kullanim:  conda activate lsrl   (projenin guncel Python ortami; once onu etkinlestirin)
#            bash build_abc_py.sh
set -euo pipefail          # -e: bir komut hata verirse dur; -u: tanimsiz degisken kullanilirsa dur;
                           # -o pipefail: boru hattindaki (|) herhangi bir komut hata verirse tum hat hatali sayilsin

T=$HOME/tools              # tum kaynak kodlarin indirilecegi klasor
mkdir -p "$T"              # -p: klasor zaten varsa hata verme, ara klasorleri de olustur

# 1) Sistem paketleri
sudo apt install -y cmake build-essential libboost-system-dev libboost-graph-dev libboost-iostreams-dev
#   -y: onay sorusunu otomatik evet ile gec
#   cmake: abc_py'nin derleme sistemi
#   libboost-*: abc_py'nin CMakeLists.txt dosyasinin aradigi Boost kutuphaneleri

# 2) ABC'yi statik kutuphane olarak derle (yaklasik 10 dakika surer)
cd "$T"
ABC_COMMIT=${ABC_COMMIT:-bd23a971519f70b1a8dbb8d0a2c0574eeb69af69}
#   Deneylerde kullanilan ABC surumu (2026-11-22, PR #615). Sabitlenmezse her kurulum o gunun en son
#   surumunu indirir ve BLogic AIG'lerinin AND sayilari surumden surume biraz degisebilir.
#   Baska bir surum denemek icin:  ABC_COMMIT=<hash> bash build_abc_py.sh
if [ ! -d abc ]; then
    git init -q abc                                                   # bos bir depo olustur
    git -C abc remote add origin https://github.com/berkeley-abc/abc.git
    git -C abc fetch -q --depth 1 origin "$ABC_COMMIT"                # yalnizca o commit'i indir (--depth 1: gecmisi alma)
    git -C abc checkout -q FETCH_HEAD                                 # indirilen commit'e gec
fi
HAVE=$(git -C abc rev-parse HEAD)
[ "$HAVE" = "$ABC_COMMIT" ] || echo "UYARI: $T/abc su an $HAVE commit'inde, beklenen $ABC_COMMIT"
cd abc
make -j"$(nproc)" ABC_USE_NO_READLINE=1 ABC_USE_NO_PTHREADS=1 ABC_USE_PIC=1 libabc.a
#   -j$(nproc): islemci cekirdegi sayisi kadar paralel derle
#   ABC_USE_NO_READLINE=1: readline kutuphanesine bagimliligi kapat
#   ABC_USE_NO_PTHREADS=1: thread kutuphanesine bagimliligi kapat (abc_py'de gerekmiyor)
#   ABC_USE_PIC=1: konumdan bagimsiz kod (-fPIC) uret; Python modulune (.so) gomulebilmesi icin SART
#   libabc.a: calistirilabilir abc yerine statik kutuphaneyi hedefle
ln -sfn "$T/abc/src" "$T/abc/abc_src"
#   abc_py kaynaklari basliklari "abc_src/..." yoluyla ariyor; bu sembolik baglanti o yolu saglar
#   -s: sembolik baglanti; -f: varsa ustune yaz; -n: hedef klasorse icine degil kendisine baglanti kur

# 3) pybind11 ve abc_py kaynaklari
cd "$T"
[ -d pybind11 ] || git clone --depth 1 --branch v3.2.0 https://github.com/pybind/pybind11.git   # C++ -> Python baglanti kutuphanesi; --branch v3.2.0: test edilen surum
[ -d abc_py ]   || git clone --depth 1 https://github.com/krzhu/abc_py.git

# 4) abc_py'nin 2020'den kalma CMakeLists.txt dosyasini guncel araclara uyarla
cd abc_py
sed -i 's/cmake_minimum_required(VERSION 2.8)/cmake_minimum_required(VERSION 3.5)/' CMakeLists.txt
#   yeni CMake surumleri 3.5 altini artik kabul etmiyor
sed -i 's/set(CMAKE_CXX_FLAGS "-std=c++14 -Wall -march=native -fopenmp -fPIC")/set(CMAKE_CXX_FLAGS "-DLIN64 -DSIZEOF_VOID_P=8 -DSIZEOF_LONG=8 -DSIZEOF_INT=4 -DABC_USE_NO_READLINE -std=c++17 -Wall -fopenmp -fPIC")/' CMakeLists.txt
#   -DLIN64 ... -DSIZEOF_INT=4: ABC'nin 64 bit Linux veri tipi tanimlari (ABC'nin arch_flags araci bunlari verir);
#                               eksik olursa "unknown platform" hatasi alinir
#   -std=c++17: guncel pybind11 en az C++17 istiyor
sed -i 's/-Ofast -frename-registers -fprofile-use -fprofile-correction/-O2/' CMakeLists.txt
#   orijinal ayar profil dosyasi (-fprofile-use) bekliyor; elimizde olmadigi icin standart -O2 optimizasyonu
F=src/interface/AbcInterface.cpp
grep -q "pObj == nullptr" "$F" || sed -i 's|^\(\s*\)auto pObj = (Abc_Obj_t\*)_pAbc->pNtkCur->vObjs->pArray\[idx\];|&\n\1if (pObj == nullptr) { _aigNodes[idx].setNodeType(AIG_NODE_CONST1); continue; }  // silinmis dugum|' "$F"
#   abc_py, ABC'nin dugum dizisini dolasirken silinmis dugumlerin biraktigi NULL girisleri atlamiyor
#   (ABC'nin kendi Abc_NtkForEachObj makrosu atlar). NULL'a rastlarsa "segfault at 14" ile coker.
#   grep -q: yama zaten uygulandiysa tekrar uygulama

# 5) Derle
PYINC=$(python3 -c "import sysconfig; print(sysconfig.get_paths()['include'])")     # etkin ortamin Python.h klasoru
PYLIB=$(python3 -c "import sysconfig as s, glob; d = s.get_config_var('LIBDIR'); so = sorted(glob.glob(d + '/libpython3*.so')); print(so[0] if so else d + '/' + s.get_config_var('LDLIBRARY'))")
#   paylasimli libpython (.so); conda'da sysconfig var olmayan statik .a dosyasini gosterebiliyor
rm -rf build && mkdir build && cd build
PYBIND11_DIR="$T/pybind11" ABC_DIR="$T/abc" cmake .. -DCMAKE_BUILD_TYPE=Release \
      -DPYTHON_INCLUDE_DIR="$PYINC" -DPYTHON_LIBRARIES="$PYLIB" -DPYTHON_EXECUTABLE="$(which python3)" -DPython_EXECUTABLE="$(which python3)"
#   PYBIND11_DIR, ABC_DIR: CMakeLists.txt bu yollari ortam degiskeninden okuyor
#   -DCMAKE_BUILD_TYPE=Release: optimizasyonlu derleme
#   -DPYTHON_INCLUDE_DIR / -DPYTHON_LIBRARIES / -DPYTHON_EXECUTABLE: sistem Python'u yerine etkin conda ortaminin Python'unu kullan
make -j"$(nproc)"

# 6) Test
python3 -c "import sys; sys.path.insert(0, '.'); import abc_py; a = abc_py.AbcInterface(); a.start(); print('abc_py hazir:', [m for m in dir(a) if not m.startswith('_')])"
echo "Modul: $(ls "$PWD"/abc_py*.so)"
echo "Projede kullanmak icin bu .so dosyasini proje klasorune kopyalayin."
echo "NOT: abc_py yalnizca kombinasyonel AIG okuyabiliyor. Flip-flop iceren modulleri once ABC ile donusturun:"
echo "     abc -c \"read modul.aig; strash; comb; write_aiger modul_comb.aig\""
